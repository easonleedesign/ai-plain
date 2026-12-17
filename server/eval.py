"""檢索評估：20 題，看「最相關的段落」是不是來自正確的那一課。

用法（在 repo 根目錄）：python server/eval.py
expect 是 null 的題目是網站沒寫到的問題，正確結果是「找不到」。
這裡只測檢索，不呼叫 OpenAI；有設定 OPENAI_API_KEY 時會一起用向量檢索。
"""
import json
from pathlib import Path

from app import retrieve  # noqa: E402  （從 server 資料夾執行）

questions = json.loads((Path(__file__).parent / "eval_questions.json").read_text(encoding="utf-8"))
ok = 0
for item in questions:
    hits = retrieve(item["q"])
    got = hits[0][0]["slug"] if hits else None
    passed = got == item["expect"]
    ok += passed
    print(("✓" if passed else "✗"), item["q"], "→", got or "找不到", "" if passed else f"（應該是 {item['expect'] or '找不到'}）")
print(f"\n命中 {ok} / {len(questions)} 題")
