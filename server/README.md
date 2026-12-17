# 問問小老師（後端）

只根據「AI 說人話」網站文章回答問題的 RAG 服務，用 FastAPI 寫成。

## 怎麼運作

1. `build_index.py` 把 8 篇主題文章和名詞辭典切成 73 段，存在 `data/chunks.json`。每段都記得來自哪一課、哪個區塊。
2. 有人發問時，`app.py` 用兩種方法找最相關的 4 段：
   - 關鍵字（BM25，中文用兩字詞切）
   - 向量相似度（OpenAI `text-embedding-3-small`，有金鑰才會用）
3. 兩種分數各占一半（混合檢索）。分數太低就直接回答「網站還沒寫到」，不呼叫模型。
4. 找到的段落編上 [1]、[2]，連同問題交給 OpenAI 模型，要求只根據段落回答並標出處。
5. 前端（`src/pages/ask.astro`）把 [1]、[2] 變成連回原文的連結。

沒有設定 `OPENAI_API_KEY` 時是「示範模式」：只回傳最相關的段落，不花錢，方便本機測試。

## 保護帳單的設定

- 每個 IP 每分鐘 5 題、每天 30 題；全站每天 300 題（環境變數可調）。
- 問題限 200 字，回答最多 1,200 個輸出 token。
- 只允許 `https://easonleedesign.github.io` 呼叫（CORS）。
- 送給 OpenAI 時設定 `store=False`，不保存對話。
- 建議也在 OpenAI 後台的專案設定裡設每月預算上限，這是最後一道保險。

## 本機執行

在 repo 根目錄：

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r server/requirements.txt
python server/build_index.py        # 文章改過就重跑
uvicorn server.app:app --reload     # http://127.0.0.1:8000/health
```

前端要連到本機後端：

```bash
PUBLIC_ASK_API=http://127.0.0.1:8000 npm run dev
```

檢索評估（20 題，不花錢）：

```bash
cd server && python eval.py
```

目前只用關鍵字時命中 18 / 20 題。

## 部署到 Render（免費方案）

`render.yaml` 已經寫好。免費方案閒置 15 分鐘會睡著，下一個問題要等大約一分鐘叫醒，問答頁會提示使用者。

1. 在 OpenAI 後台建立一個專案和 API 金鑰，並設好每月預算上限。
2. 用 GitHub 帳號登入 Render，選 New > Web Service，挑 `easonleedesign/ai-plain`。Build Command、Start Command 和環境變數照 `render.yaml` 填（Region 選 Singapore，Instance Type 選 Free）。
3. `OPENAI_API_KEY` 只填在 Render，不要放進 repo 或傳給別人。
4. 部署完成後，Render 會給一個網址。目前是 `https://ai-plain.onrender.com`，打開 `/health` 應該看到 `"ai": true`。
5. 這個網址寫在 `src/data/site.ts` 的 `ASK_API`。換網址時改那裡，推上 main 就會重新部署網站。

之後改了文章，推到 main 時 Render 會自動重建索引並重新部署。

目前 Render 服務是手動用 Web Service 建的（不是 Blueprint），設定和 `render.yaml` 相同，但 `render.yaml` 的 buildFilter 不會生效，所以每次推到 main 都會重建。
