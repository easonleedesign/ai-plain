"""9-1 白話改寫資料集：用 OpenAI 產生 600 組「專業說明 → 白話改寫」的配對。

每次請模型針對一個 AI 主題、一種文件類型，寫 5 組配對。每組有：
  input   一段專業、術語多的說明（像新聞稿、論文摘要、產品規格、法規公告）
  output  好的白話改寫：意思不變、一般人看得懂
  alt     比較差的改寫（還留著術語、太長或漏掉重點），給「哪個比較好懂」投票實驗用
  alt_issue  alt 差在哪裡

輸出（都在 ml/data/）：
  plain_rewrite_raw.jsonl   模型產生的原始資料（含 alt），方便重做
  plain_rewrite.jsonl       訓練格式 {"instruction","input","output"}，去掉重複
  train.jsonl / valid.jsonl / test.jsonl   8:1:1 切分（固定亂數種子）
  alt.jsonl                 每組的差版本和它差在哪裡
  preference_pairs.json     投票實驗用的配對（從 test 選 30 組）

用法（在 repo 根目錄，需要 OPENAI_API_KEY；GitHub Actions 的「Build ML dataset」會自動跑）：
  python ml/make_dataset.py            產生 600 組
  python ml/make_dataset.py --split    不呼叫 API，只用現有 raw 檔重新去重和切分
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "ml" / "data"
RAW = DATA / "plain_rewrite_raw.jsonl"
INSTRUCTION = "把這段改寫成一般人看得懂的白話"
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
PER_CALL = 5
TARGET = int(os.getenv("TARGET", "600"))
SEED = 20261217

# 主題：網站的 8 課加上常在新聞看到的 AI 名詞，盡量涵蓋技術、產品、產業和社會議題
TOPICS = """
人工智慧 機器學習 深度學習 神經網路 大型語言模型 Token 上下文長度 Temperature 參數量 預訓練
微調 LoRA 量化 蒸餾 推論成本 幻覺 提示詞工程 少樣本提示 思維鏈 系統提示
RAG 向量資料庫 Embedding 語意搜尋 重新排序 知識圖譜 AI Agent Function Calling MCP 多代理協作
多模態模型 圖像生成 擴散模型 語音辨識 文字轉語音 影片生成 電腦視覺 OCR 推薦系統 強化學習
RLHF DPO 對齊 紅隊測試 提示詞注入 越獄攻擊 資料外洩 深偽 Deepfake AI 詐騙 浮水印
著作權與訓練資料 個人資料保護 AI 法規 模型評估 基準測試 開源模型 模型授權 邊緣 AI 端側模型 GPU
資料中心 AI 晶片 雲端算力 API 計費 自動駕駛 醫療 AI 金融風控 客服機器人 程式碼助理 教育應用
""".split()
GENRES = ["新聞稿", "論文摘要", "產品規格說明", "政府或公司公告", "技術部落格", "使用條款或說明文件"]

PROMPT = """你在幫「AI 說人話」網站做訓練資料，教一個小模型把專業說明改寫成白話。
主題：{topic}
文件類型：{genre}

請寫 {n} 組資料，每組情境不同（不同公司、產業、用途），全部用台灣繁體中文和台灣用語。
每組包含：
- input：一段 {genre} 風格的專業說明，80 到 220 字，有 2 到 5 個專業術語或英文縮寫，內容要合理、不要誇大。不要用真實存在的公司或產品的具體數字。
- output：好的白話改寫。規則：意思和 input 一樣、不能加入 input 沒有的事實；把術語換成日常說法，必要時用一個生活比喻；句子短；長度大約是 input 的 0.6 到 1.1 倍；對象是沒有技術背景的大人，不要用「小朋友」語氣。
- alt：另一個「比較差」的改寫，用來做偏好比較。從這幾種毛病挑一種：還留著術語沒解釋、太囉嗦、漏掉重點、比喻不貼切。不要寫出明顯荒謬的句子。
- alt_issue：alt 差在哪裡，10 個字以內。

只輸出 JSON，格式：{{"items":[{{"input":"...","output":"...","alt":"...","alt_issue":"..."}}]}}"""


def ask(client, topic: str, genre: str) -> tuple[list[dict], int]:
    resp = client.responses.create(model=MODEL, input=PROMPT.format(topic=topic, genre=genre, n=PER_CALL),
                                   max_output_tokens=6000, store=False)
    raw = (resp.output_text or "").strip()
    m = re.search(r"\{.*\}", raw, re.S)
    items = json.loads(m.group(0)).get("items", []) if m else []
    usage = getattr(resp, "usage", None)
    tokens = (getattr(usage, "input_tokens", 0) or 0) + (getattr(usage, "output_tokens", 0) or 0)
    good = [{"topic": topic, "genre": genre, **{k: str(it.get(k, "")).strip() for k in ("input", "output", "alt", "alt_issue")}}
            for it in items if isinstance(it, dict)]
    return [g for g in good if g["input"] and g["output"]], tokens


def generate() -> None:
    from openai import OpenAI
    client = OpenAI()
    rng = random.Random(SEED)
    jobs = [(t, GENRES[i % len(GENRES)]) for i, t in enumerate(TOPICS)]
    while len(jobs) * PER_CALL < TARGET * 1.1:  # 多做 10%，去重後還有 600 組
        jobs.append((rng.choice(TOPICS), rng.choice(GENRES)))
    done = sum(1 for _ in RAW.open(encoding="utf-8")) if RAW.exists() else 0
    total_tokens = 0
    with RAW.open("a", encoding="utf-8") as f:
        for i, (topic, genre) in enumerate(jobs):
            if done >= TARGET * 1.1:
                break
            for attempt in range(3):
                try:
                    rows, tokens = ask(client, topic, genre)
                    break
                except Exception as e:
                    print("retry", topic, type(e).__name__)
                    time.sleep(3 * (attempt + 1))
            else:
                continue
            total_tokens += tokens
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            done += len(rows)
            print(f"[{i + 1}/{len(jobs)}] {topic}／{genre}：{len(rows)} 組，累計 {done}")
    print(f"共用 {total_tokens:,} tokens")


def split() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from check_dataset import converter, near_duplicates
    rows = [json.loads(l) for l in RAW.open(encoding="utf-8") if l.strip()]
    conv = converter()  # 模型偶爾會冒出簡體字，逐字轉成繁體（不改用語）
    if conv:
        for r in rows:
            for k in ("input", "output", "alt"):
                r[k] = conv(r.get(k, ""))
    seen, uniq = set(), []
    for r in rows:
        key = re.sub(r"\s", "", r["input"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    drop = {j for _, j, _ in near_duplicates([r["input"] for r in uniq])}
    uniq = [r for i, r in enumerate(uniq) if i not in drop]
    rng = random.Random(SEED)
    rng.shuffle(uniq)
    uniq = uniq[:TARGET]
    for i, r in enumerate(uniq):
        r["id"] = i + 1
    fmt = lambda r: {"id": r["id"], "instruction": INSTRUCTION, "input": r["input"], "output": r["output"]}
    n = len(uniq)
    a, b = int(n * 0.8), int(n * 0.9)
    parts = {"train": uniq[:a], "valid": uniq[a:b], "test": uniq[b:]}
    write = lambda p, rs: p.write_text("".join(json.dumps(fmt(r), ensure_ascii=False) + "\n" for r in rs), encoding="utf-8")
    write(DATA / "plain_rewrite.jsonl", uniq)
    for name, rs in parts.items():
        write(DATA / f"{name}.jsonl", rs)
    # 差版本另外存，評估時用來檢查評審分不分得出好壞
    (DATA / "alt.jsonl").write_text("".join(json.dumps({"id": r["id"], "alt": r.get("alt", ""), "issue": r.get("alt_issue", "")},
                                                       ensure_ascii=False) + "\n" for r in uniq), encoding="utf-8")
    # 投票實驗：從 test 挑 30 組，兩個版本一好一差
    pairs = [{"id": r["id"], "prompt": r["input"], "good": r["output"], "bad": r["alt"], "issue": r["alt_issue"]}
             for r in parts["test"] if r.get("alt")][:30]
    (DATA / "preference_pairs.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"去重後 {n} 組（原始 {len(rows)}，近似重複 {len(drop)}）；train {a}、valid {b - a}、test {n - b}；投票配對 {len(pairs)}")


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    if "--split" not in sys.argv:
        if not os.getenv("OPENAI_API_KEY"):
            sys.exit("需要 OPENAI_API_KEY")
        generate()
    split()
