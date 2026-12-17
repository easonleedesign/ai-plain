"""不花錢的離線測試：用假的模型照劇本回應，檢查 Agent 的流程、工具和 MCP 服務。

用法（在 server 資料夾）：python test_agent.py
"""
from __future__ import annotations

import json
from types import SimpleNamespace as NS

import agent
import tools as T


def call(name, args, cid):
    return NS(type="function_call", name=name, arguments=json.dumps(args, ensure_ascii=False), call_id=cid)


def say(text):
    return NS(output=[NS(type="message", content=[NS(text=text)])], output_text=text)


class FakeClient:
    """依序回傳劇本裡的回應，並記下每次收到的 input 和 tool_choice。"""
    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self.responses = self

    def create(self, **kw):
        self.calls.append(kw)
        nxt = self.script.pop(0) if self.script else say("（劇本結束）")
        return nxt(kw) if callable(nxt) else nxt


def test_tools():
    assert T.lookup_glossary("token")["found"]
    assert T.lookup_glossary("檢索增強生成")["results"][0]["term"].startswith("RAG")
    assert not T.lookup_glossary("區塊鏈")["found"]
    q = T.make_quiz("rag", 2)
    assert q["found"] and len(q["questions"]) == 2 and q["questions"][0]["answer"] in q["questions"][0]["options"]
    assert T.make_quiz("幻覺", 9)["found"]          # 中文主題名也可以；題數超過時給全部
    assert not T.make_quiz("不存在", 1)["found"]
    p = T.recommend_path("上班族", "想幫家人防詐騙")
    assert p["found"] and any("詐騙" in s["title"] for s in p["steps"])
    assert not T.recommend_path("外星人", "")["found"]
    specs = T.tool_specs()
    assert {s["name"] for s in specs} == set(T.TOOLS)
    for s in specs:  # strict 模式：每個參數都要列在 required
        assert set(s["parameters"]["required"]) == set(s["parameters"]["properties"])


def test_two_tools_then_answer():
    c = FakeClient([
        NS(output=[call("lookup_glossary", {"reason": "先查幻覺的意思", "term": "幻覺"}, "c1")], output_text=""),
        NS(output=[call("make_quiz", {"reason": "再出題", "topic": "hallucination", "count": 2}, "c2")], output_text=""),
        say("幻覺是……題目如下"),
    ])
    r = agent.run_agent("幻覺是什麼？出兩題", c, "fake")
    assert r["tools_used"] == ["lookup_glossary", "make_quiz"] and r["steps"] == 2
    kinds = [s["type"] for s in r["trace"]]
    assert kinds == ["thought", "call", "result", "thought", "call", "result", "answer"], kinds
    assert r["trace"][1]["args"] == {"term": "幻覺"}            # reason 不顯示在參數裡
    # 第三次呼叫時，模型要看得到兩次工具的結果
    last = c.calls[-1]["input"]
    assert [i.get("type") for i in last if isinstance(i, dict)].count("function_call_output") == 2


def test_tool_failure_is_graceful():
    def boom(**_):
        raise RuntimeError("network down")
    reg = {**T.TOOLS, "search_news": boom}
    c = FakeClient([
        NS(output=[call("search_news", {"reason": "找新聞", "query": "OpenAI", "days": 7}, "c1")], output_text=""),
        say("新聞暫時查不到，稍後再試。"),
    ])
    r = agent.run_agent("最近 OpenAI 新聞", c, "fake", registry=reg)
    res = [s for s in r["trace"] if s["type"] == "result"][0]
    assert res["ok"] is False and "暫時" in res["summary"]
    assert "network" not in json.dumps(r, ensure_ascii=False)   # 不把內部錯誤細節給讀者
    assert r["answer"].startswith("新聞暫時")


def test_unknown_tool_and_bad_args():
    c = FakeClient([
        NS(output=[NS(type="function_call", name="hack", arguments="{}", call_id="c1")], output_text=""),
        NS(output=[NS(type="function_call", name="lookup_glossary", arguments="not json", call_id="c2")], output_text=""),
        say("好"),
    ])
    r = agent.run_agent("x", c, "fake")
    oks = [s["ok"] for s in r["trace"] if s["type"] == "result"]
    assert oks == [False, False]


def test_step_limit():
    loop = NS(output=[call("lookup_glossary", {"reason": "再查一次", "term": "AI"}, "c")], output_text="")
    c = FakeClient([loop] * 5 + [say("最後回答")])
    r = agent.run_agent("一直查", c, "fake")
    assert r["steps"] == agent.MAX_STEPS
    assert c.calls[-1]["tool_choice"] == "none"   # 第 6 次要求直接回答
    assert r["answer"] == "最後回答"


def test_no_tool_needed():
    r = agent.run_agent("明天會下雨嗎", FakeClient([say("我只能幫你查 AI 名詞、新聞……")]), "fake")
    assert r["steps"] == 0 and r["tools_used"] == []


def test_scenarios_file():
    sc = json.load(open("agent_scenarios.json", encoding="utf-8"))
    assert len(sc) == 10
    for s in sc:
        assert set(s["must"]) <= set(T.TOOLS) and set(s["must_not"]) <= set(T.TOOLS)
        assert not set(s["must"]) & set(s["must_not"])


def test_mcp():
    try:
        import mcp_server
    except ImportError:
        print("（沒裝 mcp 套件，略過 MCP 測試）")
        return
    import asyncio
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert names == {"lookup_glossary", "search_news"}, names


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", name)
    print(f"全部 {n} 個測試通過")
