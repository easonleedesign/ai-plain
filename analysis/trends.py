"""AI 趨勢分析：用 pandas 算關鍵字走勢，用 python-igraph 找關鍵字之間的關係。

輸入：src/data/news_archive.json（新聞雷達每天存下的 AI 新聞標題）
輸出：src/data/trends.json（前端直接讀，用 Plotly 畫）

用法（在 repo 根目錄）：
  pip install -r analysis/requirements.txt
  python analysis/trends.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path

import igraph as ig
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keywords import CATEGORY, find_keywords  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "src" / "data" / "news_archive.json"
OUT = ROOT / "src" / "data" / "trends.json"
TW = timezone(timedelta(hours=8))

WINDOW_DAYS = 30   # 走勢圖看最近幾天
TOP_LINES = 6      # 走勢圖畫幾個關鍵字
MIN_NODE = 2       # 出現幾次以上的關鍵字才放進網絡圖
MAX_NODES = 28
MIN_EDGE = 2       # 一起出現幾次以上才連線（只出現一次的太雜）


def load_news() -> pd.DataFrame:
    items = json.loads(ARCHIVE.read_text(encoding="utf-8"))["items"]
    df = pd.DataFrame(items)
    # 中文標題、英文原標題、短簡介都拿來比對關鍵字
    text = (df.get("title_zh", pd.Series([""] * len(df))).fillna("") + " " + df["title"].fillna("")
            + " " + df["desc"].fillna(""))
    df["keywords"] = text.map(find_keywords)
    df["date"] = pd.to_datetime(df["date"])
    return df


def keyword_trend(df: pd.DataFrame, today: pd.Timestamp) -> dict:
    """最近 30 天，每天每個關鍵字出現在幾則新聞裡。"""
    start = today - pd.Timedelta(days=WINDOW_DAYS - 1)
    recent = df[df["date"] >= start].explode("keywords").dropna(subset=["keywords"])
    days = pd.date_range(start, today, freq="D")
    table = (recent.groupby(["date", "keywords"]).size().unstack(fill_value=0)
             .reindex(days, fill_value=0))
    top = table.sum().sort_values(ascending=False).head(TOP_LINES).index.tolist()
    first = df["date"].min()
    return {
        "dates": [d.strftime("%Y-%m-%d") for d in days],
        "data_since": first.strftime("%Y-%m-%d") if not pd.isna(first) else None,
        "series": [{"keyword": k, "category": CATEGORY[k], "counts": table[k].astype(int).tolist(),
                    "total": int(table[k].sum())} for k in top],
        "ranking": [{"keyword": k, "category": CATEGORY[k], "total": int(n)}
                    for k, n in table.sum().sort_values(ascending=False).head(15).items() if n > 0],
    }


def spread(coords: list[list[float]], gap: float = 0.2, rounds: int = 300) -> list[list[float]]:
    """把座標縮放到 -1 到 1，再把靠太近的點推開，標籤才不會疊在一起。"""
    xs, ys = [c[0] for c in coords], [c[1] for c in coords]
    def scale(v, lo, hi):
        return 0.0 if hi == lo else 2 * (v - lo) / (hi - lo) - 1
    pts = [[scale(x, min(xs), max(xs)), scale(y, min(ys), max(ys))] for x, y in coords]
    for _ in range(rounds):
        moved = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
                d = (dx * dx + dy * dy) ** 0.5
                if d < gap:
                    if d == 0:
                        dx, dy, d = 0.01 * (j - i), 0.01, 0.014
                    push = (gap - d) / 2 / d
                    pts[i][0] -= dx * push; pts[i][1] -= dy * push
                    pts[j][0] += dx * push; pts[j][1] += dy * push
                    moved = True
        if not moved:
            break
    return pts


def cooccurrence(df: pd.DataFrame) -> dict:
    """同一則新聞提到的關鍵字兩兩連線，再用社群偵測把常一起出現的分成一群。"""
    counts = df.explode("keywords")["keywords"].value_counts()
    nodes = [k for k, n in counts.items() if n >= MIN_NODE][:MAX_NODES]  # 太多點會擠成一團，只畫最常出現的
    index = {k: i for i, k in enumerate(nodes)}
    weights: dict[tuple[int, int], int] = {}
    for kws in df["keywords"]:
        ids = sorted(index[k] for k in set(kws) if k in index)
        for a, b in combinations(ids, 2):
            weights[(a, b)] = weights.get((a, b), 0) + 1
    edges = [(e, w) for e, w in weights.items() if w >= MIN_EDGE]

    g = ig.Graph(n=len(nodes), edges=[e for e, _ in edges])
    g.vs["name"] = nodes
    g.es["weight"] = [w for _, w in edges]
    # Louvain（多層級）社群偵測：連得緊的關鍵字分成同一群
    groups = g.community_multilevel(weights="weight") if g.ecount() else [[i] for i in range(len(nodes))]
    membership = [0] * len(nodes)
    for c, members in enumerate(groups):
        for m in members:
            membership[m] = c
    # 力導向排版：固定亂數種子，每天的圖位置才不會亂跳
    import random
    random.seed(7)
    layout = spread(g.layout_kamada_kawai().coords) if len(nodes) > 1 else [[0, 0]] * len(nodes)
    degree = g.strength(weights="weight") if g.ecount() else [0] * len(nodes)
    return {
        "nodes": [{"id": k, "category": CATEGORY[k], "count": int(counts[k]), "community": membership[i],
                   "degree": int(degree[i]), "x": round(layout[i][0], 3), "y": round(layout[i][1], 3)}
                  for i, k in enumerate(nodes)],
        "edges": [{"source": nodes[a], "target": nodes[b], "weight": w} for (a, b), w in edges],
        "communities": len(set(membership)),
    }


def main() -> int:
    df = load_news()
    today = pd.Timestamp(datetime.now(TW).date())
    tagged = df[df["keywords"].map(len) > 0]
    out = {
        "updated": datetime.now(TW).isoformat(timespec="minutes"),
        "news_total": int(len(df)),
        "news_tagged": int(len(tagged)),
        "trend": keyword_trend(df, today),
        "network": cooccurrence(tagged),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    n = out["network"]
    print(f"{len(df)} 則新聞，{len(tagged)} 則有關鍵字；網絡圖 {len(n['nodes'])} 個點、{len(n['edges'])} 條線、"
          f"{n['communities']} 群 → {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
