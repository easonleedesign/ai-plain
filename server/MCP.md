# 「AI 說人話」MCP 服務

MCP（Model Context Protocol）是讓 AI 助理接上外部工具的共同規格，像是 AI 世界的 USB 插頭。
這個服務把網站的兩個工具開放出來，任何支援 MCP 的 App（Claude Desktop、Claude Code、Cursor……）都能用：

| 工具 | 做什麼 | 參數 |
| --- | --- | --- |
| `lookup_glossary` | 查 AI 名詞的白話解釋，附延伸閱讀網址 | `term`：名詞，例如 Token、RAG |
| `search_news` | 搜尋新聞雷達最近的 AI 新聞 | `query`：關鍵字；`days`：往回找幾天（1–30，預設 7） |

兩個工具都只讀網站公開的資料，不呼叫 OpenAI，不需要金鑰，也不花錢。

## 用法一：連到網路上的服務（最簡單）

網址：`https://ai-plain.onrender.com/mcp`（Streamable HTTP，不需要登入）

- **Claude Desktop／claude.ai**：設定 → 連接器（Connectors）→ 新增自訂連接器 → 貼上網址。
- **Claude Code**：`claude mcp add --transport http ai-plain https://ai-plain.onrender.com/mcp`

Render 免費方案閒置 15 分鐘會休眠，第一次呼叫要等 30 到 60 秒喚醒，之後就快了。

## 用法二：在自己電腦上跑（stdio）

需要 Python 3.10 以上。

```bash
git clone https://github.com/easonleedesign/ai-plain.git
cd ai-plain
pip install "mcp>=2.3,<3"
python server/build_index.py        # 產生工具要用的 server/data/site_data.json
python server/mcp_server.py         # 能跑起來、沒有錯誤就可以按 Ctrl+C 關掉
```

接著打開 Claude Desktop 的設定檔：

- macOS：`~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows：`%APPDATA%\Claude\claude_desktop_config.json`

加上這段（路徑換成你電腦上的完整路徑；Windows 的反斜線要寫兩次，例如 `C:\\code\\ai-plain\\server\\mcp_server.py`）：

```json
{
  "mcpServers": {
    "ai-plain": {
      "command": "python",
      "args": ["/完整路徑/ai-plain/server/mcp_server.py"]
    }
  }
}
```

完全關掉 Claude Desktop 再打開，對話框的工具清單會出現 `ai-plain`。試著問：「用 ai-plain 查一下 RAG 是什麼」。

新聞在本機版也會從 GitHub 讀最新的 `news.json`，讀不到就用 repo 裡的檔案。

## 自己測試

```bash
cd server
python test_agent.py                       # 離線測試，包含 MCP 工具清單
npx @modelcontextprotocol/inspector python mcp_server.py   # 官方的圖形化測試工具（需要 Node.js）
```

## 程式在哪裡

- `server/tools.py`：四個工具的實作，Agent 體驗館和 MCP 共用
- `server/mcp_server.py`：MCP 服務，只開放其中兩個
- `server/app.py`：把 MCP 服務掛在 `/mcp`，和問問小老師、Agent 體驗館共用同一台 Render
