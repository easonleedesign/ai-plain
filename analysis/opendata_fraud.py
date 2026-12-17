"""用資料說故事：警政署「165 反詐騙諮詢專線_遭停止解析涉詐網站」開放資料。

資料集頁面：https://data.gov.tw/dataset/176455 （政府資料開放授權條款第 1 版）
每月更新，欄位：民國年月、網域、網站性質、法律依據、聲請單位。

清理和分析的每一步在 analysis/opendata_fraud.ipynb 有逐格說明；
這支程式把同樣的步驟包成函式，讓 GitHub Actions 每月自動更新。

用法（在 repo 根目錄）：
  python analysis/opendata_fraud.py                 # 從政府網站下載最新 CSV
  python analysis/opendata_fraud.py path/to/file.csv  # 用本機檔案
輸出：src/data/opendata_fraud.json（只有統計數字，不放任何網址）
"""
from __future__ import annotations

import io
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "data" / "opendata_fraud.json"
TW = timezone(timedelta(hours=8))
DATASET_PAGE = "https://data.gov.tw/dataset/176455"
CSV_URL = ("https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/"
           "29E8E643-88ED-4952-B21E-BD42A3B7108C/resource/9822C69D-E35E-45AF-9405-4D8E49096D24/download")

# 這些網域後綴是兩層的（例如 shop.com.tw 的主網域是 shop.com.tw，不是 com.tw）
TWO_LEVEL = {"com.tw", "net.tw", "org.tw", "gov.tw", "edu.tw", "idv.tw", "co.uk", "com.hk", "com.cn",
             "co.jp", "com.sg", "com.my", "co.kr", "com.au", "com.vn", "com.ph"}


def download(url: str = CSV_URL) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ai-plain-opendata/1.0 (+https://github.com/easonleedesign/ai-plain)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def load(raw: bytes) -> pd.DataFrame:
    """讀 CSV：政府資料常見 UTF-8 帶 BOM 或 Big5，兩種都試。"""
    for enc in ("utf-8-sig", "cp950"):
        try:
            return pd.read_csv(io.BytesIO(raw), encoding=enc, dtype=str)
        except UnicodeDecodeError:
            continue
    raise ValueError("看不懂這個 CSV 的編碼")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """清理步驟：
    1. 欄位名稱去空白
    2. 網域轉小寫、去掉前後空白和開頭的 www.，空白的列拿掉
    3. 同一個月同一個網域重複出現的只算一次
    4. 民國年月（例如 11412）轉成西元月份（2025-12）
    5. 算出頂級網域（.com、.top……）和主網域（去掉子網域）
    """
    df = df.rename(columns=lambda c: c.strip())
    df = df.dropna(subset=["網域"]).copy()
    df["網域"] = df["網域"].str.strip().str.lower().str.removeprefix("www.")
    df = df[df["網域"].str.contains(r"\.", regex=True)]
    df["網站性質"] = df["網站性質"].fillna("未分類").str.strip()
    df = df.drop_duplicates(subset=["民國年月", "網域"])
    ym = df["民國年月"].astype(str).str.strip().str.zfill(5)
    df["月份"] = (ym.str[:-2].astype(int) + 1911).astype(str) + "-" + ym.str[-2:]
    parts = df["網域"].str.split(".")
    df["頂級網域"] = "." + parts.str[-1]

    def registered(labels: list[str]) -> str:
        n = 3 if ".".join(labels[-2:]) in TWO_LEVEL else 2
        return ".".join(labels[-n:])

    df["主網域"] = parts.map(registered)
    return df


def story(df: pd.DataFrame) -> dict:
    total = len(df)
    months = sorted(df["月份"].unique())

    # 圖 1：網站性質
    kinds = df["網站性質"].value_counts()
    top_kind, top_share = kinds.index[0], kinds.iloc[0] / total

    # 圖 2：頂級網域，前 8 名，其他合併
    tld = df["頂級網域"].value_counts()
    tld_top = tld.head(8)
    tld_rows = [{"label": k, "count": int(v)} for k, v in tld_top.items()]
    if len(tld) > 8:
        tld_rows.append({"label": "其他", "count": int(tld.iloc[8:].sum())})
    com_share = tld.get(".com", 0) / total

    # 圖 3：同一個主網域開出幾個分身網址
    per_reg = df.groupby("主網域")["網域"].nunique()
    bins = [("1 個", per_reg.eq(1)), ("2–5 個", per_reg.between(2, 5)),
            ("6–20 個", per_reg.between(6, 20)), ("超過 20 個", per_reg.gt(20))]
    clone_rows = [{"label": lab, "domains": int(mask.sum()), "sites": int(per_reg[mask].sum())} for lab, mask in bins]
    multi_sites = int(per_reg[per_reg.gt(1)].sum())

    monthly = df["月份"].value_counts().sort_index()
    period = months[0] if len(months) == 1 else f"{months[0]} 到 {months[-1]}"

    return {
        "updated": datetime.now(TW).isoformat(timespec="minutes"),
        "source": {"name": "警政署 165 反詐騙諮詢專線_遭停止解析涉詐網站", "page": DATASET_PAGE,
                   "license": "政府資料開放授權條款第 1 版"},
        "period": period,
        "total": total,
        "registered_domains": int(len(per_reg)),
        "monthly": [{"month": m, "count": int(c)} for m, c in monthly.items()],
        "charts": [
            {"id": "kind", "title": "被停掉的詐騙網站，假裝成什麼？",
             "rows": [{"label": k, "count": int(v)} for k, v in kinds.items()],
             "conclusion": f"{round(top_share * 100)}% 是「{top_kind}」類，"
                           + ("也就是假投資、假理財最多。" if top_kind == "金融保險" else "是最多的一類。")},
            {"id": "tld", "title": "網址最後面是什麼？",
             "rows": tld_rows,
             "conclusion": f"只有 {round(com_share * 100)}% 是 .com，"
                           f"其他多是 {', '.join(k for k in tld.index[:4] if k != '.com')} 這類少見的結尾，看到要多留意。"},
            {"id": "clone", "title": "同一個詐騙網站，開了幾個分身？",
             "rows": clone_rows,
             "conclusion": f"有 {round(multi_sites / total * 100)}% 的網址是同一個網站的分身，"
                           "關掉一個還有下一個，所以不能只記網址，要記住手法。"},
        ],
    }


def main(argv: list[str]) -> int:
    raw = Path(argv[1]).read_bytes() if len(argv) > 1 else download()
    df = clean(load(raw))
    out = story(df)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{out['period']}：{out['total']} 個網址、{out['registered_domains']} 個主網域 → {OUT.name}")
    for c in out["charts"]:
        print("-", c["conclusion"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
