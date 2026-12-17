"""Agent 體驗館的 10 個測試情境：檢查 Agent 有沒有選對工具。

每個情境寫了「一定要用」(must) 和「不該用」(must_not) 的工具，另外檢查步數沒有超過 5 步、
最後有回答。不檢查回答的文字，因為那是問問小老師評估在做的事；這裡只看「規劃和選工具」。

用法（在 server 資料夾執行，需要 OPENAI_API_KEY，每題 2 到 4 次 API 呼叫）：
  python agent_eval.py
結果存成 src/data/agent_eval.json，Agent 體驗館頁面會顯示通過幾題。
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openai import OpenAI

import agent

HERE = Path(__file__).parent
SCENARIOS = json.loads((HERE / "agent_scenarios.json").read_text(encoding="utf-8"))
OUT = HERE.parent / "src" / "data" / "agent_eval.json"
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")


def check(s: dict, result: dict) -> tuple[bool, str]:
    used = set(result["tools_used"])
    missing = [t for t in s["must"] if t not in used]
    wrong = [t for t in s["must_not"] if t in used]
    problems = []
    if missing:
        problems.append("沒用到 " + "、".join(missing))
    if wrong:
        problems.append("不該用 " + "、".join(wrong))
    if result["steps"] > agent.MAX_STEPS:
        problems.append(f"超過 {agent.MAX_STEPS} 步")
    if not result["answer"] or result["answer"] == agent.FALLBACK_ANSWER:
        problems.append("沒有最終回答")
    return not problems, "；".join(problems)


def main() -> int:
    if not os.getenv("OPENAI_API_KEY"):
        print("需要 OPENAI_API_KEY")
        return 1
    client = OpenAI()
    rows = []
    for s in SCENARIOS:
        try:
            r = agent.run_agent(s["question"], client, MODEL)
        except Exception as e:
            r = {"answer": "", "trace": [], "steps": 0, "tools_used": [], "seconds": 0, "error": type(e).__name__}
        ok, why = check(s, r)
        rows.append({"id": s["id"], "question": s["question"], "pass": ok, "problem": why,
                     "tools_used": r["tools_used"], "steps": r["steps"], "seconds": r["seconds"]})
        print(("PASS" if ok else "FAIL"), s["id"], s["question"], r["tools_used"], why)
        time.sleep(0.5)
    passed = sum(r["pass"] for r in rows)
    out = {"date": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d"), "model": MODEL,
           "total": len(rows), "passed": passed,
           "avg_steps": round(sum(r["steps"] for r in rows) / len(rows), 1),
           "avg_seconds": round(sum(r["seconds"] for r in rows) / len(rows), 1), "rows": rows}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"通過 {passed} / {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
