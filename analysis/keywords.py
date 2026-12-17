"""AI 新聞關鍵字字典：把新聞標題對應到固定的關鍵字。

為什麼用字典而不用斷詞？新聞量不大（每天幾十則），中英混雜，
用一份看得懂、可以手動調整的字典，結果比斷詞穩定，也好解釋。
每個關鍵字可以有好幾種寫法（中文、英文、簡稱）。
"""
from __future__ import annotations

import re

# 類別 → {關鍵字: 寫法的正規表示式}
KEYWORDS: dict[str, dict[str, str]] = {
    "公司": {
        "OpenAI": r"OpenAI",
        "Google": r"Google|谷歌|Alphabet|DeepMind",
        "Meta": r"(?<![A-Za-z])Meta(?![A-Za-z])|臉書|Facebook",
        "微軟": r"Microsoft|微軟",
        "蘋果": r"(?<![A-Za-z])Apple(?![A-Za-z])|蘋果",
        "亞馬遜": r"Amazon|亞馬遜|AWS",
        "輝達": r"Nvidia|NVIDIA|輝達",
        "台積電": r"TSMC|台積電",
        "Anthropic": r"Anthropic",
        "三星": r"Samsung|三星",
        "xAI": r"(?<![A-Za-z])xAI(?![A-Za-z])|Grok",
    },
    "產品": {
        "ChatGPT": r"ChatGPT",
        "Gemini": r"Gemini",
        "Claude": r"(?<![A-Za-z])Claude(?![A-Za-z])",
        "Copilot": r"Copilot",
        "Llama": r"(?<![A-Za-z])Llama(?![A-Za-z])",
        "DeepSeek": r"DeepSeek|深度求索",
        "Sora": r"(?<![A-Za-z])Sora(?![A-Za-z])",
    },
    "技術": {
        "AI 代理": r"(?<![A-Za-z])agents?(?![A-Za-z])|agentic|代理人|AI ?代理|智慧代理|智能體",
        "語言模型": r"(?<![A-Za-z])LLMs?(?![A-Za-z])|語言模型|language models?",
        "晶片": r"晶片|chips?(?![A-Za-z])|GPU|半導體|semiconductor",
        "資料中心": r"資料中心|data ?cent(er|re)s?|算力|compute",
        "開源": r"開源|open[- ]source|open[- ]weight",
        "機器人": r"機器人|robot",
        "影片生成": r"影片生成|生成影片|video generation|text-to-video|AI ?影片",
        "語音": r"語音|voice|speech",
        "程式開發": r"程式|coding|code(?![A-Za-z])|Codex|開發者|developer",
        "搜尋": r"搜尋|search",
        "智慧眼鏡": r"眼鏡|glasses",
    },
    "議題": {
        "資安": r"資安|security|cyber|駭客|hack|漏洞",
        "監管": r"監管|法規|立法|法案|regulat|FTC|歐盟|EU(?![A-Za-z])|法院|lawsuit|訴訟|和解|settle",
        "隱私": r"隱私|privacy|個資",
        "兒童": r"兒童|孩子|未成年|child|kids?(?![A-Za-z])|teen",
        "版權授權": r"版權|著作權|授權|copyright|licens",
        "詐騙": r"詐騙|scam|fraud|deepfake|深偽",
        "工作": r"就業|裁員|工作|職務|員工|jobs?(?![A-Za-z])|workers?|layoff|employee",
        "能源": r"能源|電力|energy|power grid|核能",
        "投資財報": r"財報|營收|股價|投資|融資|估值|invest|funding|valuation|revenue|IPO",
        "教育": r"教育|學校|學生|education|school|student",
        "醫療": r"醫療|醫院|健康|health|medical|醫師",
    },
}

CATEGORY = {k: cat for cat, d in KEYWORDS.items() for k in d}
_PATTERNS = {k: re.compile(p, re.I) for d in KEYWORDS.values() for k, p in d.items()}


def find_keywords(text: str) -> list[str]:
    """回傳這段文字提到的關鍵字（依字典順序，不重複）。"""
    return [k for k, pat in _PATTERNS.items() if pat.search(text or "")]
