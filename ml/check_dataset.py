"""9-1 資料集檢查：重複、長度分布、繁簡混用，並抽 50 筆給人工審查。

用法（在 repo 根目錄）：python ml/check_dataset.py [ml/data/plain_rewrite.jsonl]
輸出：
  ml/data/check_report.md   檢查結果（數字和有問題的筆數）
  ml/data/audit_50.md       隨機 50 筆審查清單，每筆有勾選框，請人工看過
回傳碼：發現必須修的問題（完全重複、簡體字）時回傳 1，方便在 GitHub Actions 擋下來。

繁簡檢查用 OpenCC 的 s2tw（逐字簡轉繁）：轉換前後不一樣的字就是簡體字。
另外用一小份清單提醒大陸用語（軟件、數據、視頻…），只提醒不擋。沒裝 opencc 時改用內建的常見簡體字表。
"""
from __future__ import annotations

import json
import random
import re
import statistics
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "ml" / "data"
FIELDS = ("instruction", "input", "output")

# 沒有 opencc 時的備用：常見簡體字（台灣不用的寫法）
SIMPLIFIED = set("们这个说为时来对会过发经后动关种开现长还进实点学数据库网络软件机器术语义计练习观视频应该让给虽然准确问题处理条件变认识简单编码设备则题请输")
# 大陸用語（字是繁體但台灣不這樣說），只提醒、不擋
MAINLAND_TERMS = ["軟件", "數據", "網絡", "視頻", "信息", "默認", "程序員", "內存", "硬盤", "鼠標", "博客", "質量", "優化器", "服務器", "數據庫", "U盤", "打印", "屏幕", "芯片", "激活"]
IGNORE = {("台", "臺")}  # 台／臺 兩種寫法台灣都用


def converter():
    """OpenCC s2tw 只做「字」的簡轉繁，不改用語，所以不會把台灣說法誤判成簡體。"""
    try:
        import opencc
        return opencc.OpenCC("s2tw").convert
    except Exception:
        return None


def simplified_chars(text: str, conv) -> list[str]:
    if conv:
        out = conv(text)
        if len(out) == len(text):
            return sorted({a for a, b in zip(text, out) if a != b and (a, b) not in IGNORE})
    return sorted({c for c in text if c in SIMPLIFIED})


def mainland_terms(text: str) -> list[str]:
    return [t for t in MAINLAND_TERMS if t in text]


def grams(s: str, n: int = 3) -> set[str]:
    s = re.sub(r"\s", "", s)
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


def near_duplicates(texts: list[str], threshold: float = 0.8) -> list[tuple[int, int, float]]:
    """字元 3-gram 的 Jaccard 相似度超過門檻就算近似重複。回傳 (i, j, 相似度)，j 是後出現的那筆。"""
    gs = [grams(t) for t in texts]
    out = []
    for i, j in combinations(range(len(texts)), 2):
        a, b = gs[i], gs[j]
        if not a or not b:
            continue
        sim = len(a & b) / len(a | b)
        if sim >= threshold:
            out.append((i, j, round(sim, 2)))
    return out


def dist(xs: list[int]) -> str:
    xs = sorted(xs)
    q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]
    return f"最短 {xs[0]}、中位數 {int(statistics.median(xs))}、90% 在 {q(0.9)} 以內、最長 {xs[-1]}"


def main(path: Path) -> int:
    rows = [json.loads(l) for l in path.open(encoding="utf-8") if l.strip()]
    conv = converter()
    problems: list[str] = []
    must_fix = 0

    bad_format = [i for i, r in enumerate(rows, 1) if any(not str(r.get(k, "")).strip() for k in FIELDS)]
    exact = {}
    for i, r in enumerate(rows, 1):
        exact.setdefault((r.get("input", "").strip(), r.get("output", "").strip()), []).append(i)
    exact_dups = [ids for ids in exact.values() if len(ids) > 1]
    near = near_duplicates([r.get("input", "") for r in rows])
    lin = [len(r.get("input", "")) for r in rows]
    lout = [len(r.get("output", "")) for r in rows]
    ratio = [o / i for i, o in zip(lin, lout) if i]
    longer = [n for n, (i, o) in enumerate(zip(lin, lout), 1) if i and o / i > 1.3]
    mixed, terms = [], []
    for n, r in enumerate(rows, 1):
        text = r.get("input", "") + "\n" + r.get("output", "")
        hits = simplified_chars(text, conv)
        if hits:
            mixed.append((n, hits[:5]))
        t = mainland_terms(text)
        if t:
            terms.append((n, t))

    must_fix = len(bad_format) + len(exact_dups) + len(mixed)
    lines = [
        f"# 資料集檢查：{path.name}", "",
        f"- 筆數：{len(rows)}",
        f"- 欄位不完整：{len(bad_format)} 筆" + (f"（第 {bad_format[:10]} 筆）" if bad_format else ""),
        f"- 完全重複：{len(exact_dups)} 組" + (f"（{exact_dups[:5]}）" if exact_dups else ""),
        f"- 近似重複（input 相似度 ≥ 0.8）：{len(near)} 組" + (f"（例如第 {near[0][0] + 1} 和 {near[0][1] + 1} 筆）" if near else ""),
        f"- input 長度：{dist(lin)}",
        f"- output 長度：{dist(lout)}",
        f"- output ÷ input：中位數 {statistics.median(ratio):.2f}；output 比 input 長 30% 以上：{len(longer)} 筆",
        f"- 繁簡混用（{'OpenCC s2tw' if conv else '內建字表'}找到簡體字）：{len(mixed)} 筆",
    ]
    for n, hits in mixed[:15]:
        lines.append(f"  - 第 {n} 筆：{'、'.join(hits)}")
    lines.append(f"- 大陸用語（提醒）：{len(terms)} 筆")
    for n, t in terms[:15]:
        lines.append(f"  - 第 {n} 筆：{'、'.join(t)}")
    lines += ["", "必須修：欄位不完整、完全重複、繁簡混用。近似重複、長度和大陸用語只供參考。"]
    (DATA / "check_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

    # 人工審查清單：固定亂數種子，每次抽到同樣的 50 筆
    rng = random.Random(50)
    pick = sorted(rng.sample(range(len(rows)), min(50, len(rows))))
    audit = ["# 人工審查：隨機 50 筆", "",
             "每筆看三件事：白話版意思有沒有跑掉、有沒有加入原文沒有的事實、一般人看不看得懂。有問題就在方框打 x 並寫原因。", ""]
    for k in pick:
        r = rows[k]
        audit += [f"## 第 {k + 1} 筆", "", f"**原文**：{r['input']}", "", f"**白話**：{r['output']}", "",
                  "- [ ] 意思跑掉　- [ ] 加了原文沒有的事", "- [ ] 還是看不懂　- [ ] 其他：", ""]
    (DATA / "audit_50.md").write_text("\n".join(audit), encoding="utf-8")
    return 1 if must_fix else 0


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / "plain_rewrite.jsonl"
    sys.exit(main(p))
