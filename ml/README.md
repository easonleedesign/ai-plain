# 白話改寫模型（開發提示詞手冊第 9 項）

把專業說明改寫成一般人看得懂的白話。流程：產生資料 → 檢查 → Colab 訓練 LoRA → 評估 → 投票收集偏好資料。

| 檔案 | 做什麼 | 在哪裡跑 |
|---|---|---|
| `make_dataset.py` | 用 OpenAI 產生 600 組「原文 → 白話」，去重後切成 train 480／valid 60／test 60 | GitHub Actions「白話改寫模型」選 dataset |
| `check_dataset.py` | 檢查欄位、完全重複、近似重複、長度分布、簡體字和大陸用語，抽 50 筆人工審查 | 同上，會自動接著跑 |
| `train_lora.ipynb` | 4-bit 載入小模型，用 LoRA 微調，畫 loss，最後比較三種做法並產生 `predictions.jsonl` | Google Colab（免費 T4 GPU） |
| `evaluate.py` | LLM 評審打「白話程度」「正確性」1–5 分，算長度和可讀性，列出最差 10 題 | GitHub Actions 選 evaluate 或 judge-check |
| `data/` | 資料集、`check_report.md`、`audit_50.md`（人工審查清單）、`preference_pairs.json`（投票用） | |
| `results/` | `predictions.jsonl`（從 Colab 下載後放這裡）、評估結果 | |

## 底模型候選（在筆記本第一格的 `MODEL_ID` 選）

條件：1B–3B、支援繁體中文、授權允許研究和商用、免費 T4 跑得動。

| 模型 | 大小 | 授權 | 優點 | 要注意 |
|---|---|---|---|---|
| [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | 1.7B | Apache-2.0 | 最小最快，中文能力強，生態系完整 | 偏簡體中文，可能冒出簡體字或大陸用語；預設會先「思考」，筆記本已關掉 |
| [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it) | 有效參數約 2B（含 embedding 約 5B） | Apache 2.0 | 多國語言好、繁中自然 | 多模態模型，需要最新版 transformers；T4 不支援 bf16，fp16 訓練偶爾不穩 |
| [lianghsun/Llama-3.2-Taiwan-3B-Instruct](https://huggingface.co/lianghsun/Llama-3.2-Taiwan-3B-Instruct) | 3B | Llama 3.2 Community License | 用台灣資料訓練，台灣用語最自然 | 最大最慢；授權要求標示「Built with Llama」，月活超過 7 億要另外申請；偏法律領域資料 |

沒選的：MediaTek Llama-Breeze2-3B（多模態、需要 `trust_remote_code`，LoRA 不好處理）、8B 以上的模型（T4 放不下）。

## 怎麼跑

1. GitHub Actions → 白話改寫模型 → Run workflow → `dataset`。約 140 次 API 呼叫，不到 1 美元。
2. 打開 `ml/data/audit_50.md`，人工看過 50 筆，有問題的打 x。
3. 在 Colab 開啟 `ml/train_lora.ipynb`（GitHub 上的檔案頁面可以直接用「Open in Colab」或在 Colab 選「GitHub」分頁貼網址），執行階段選 T4 GPU，從上到下執行。
4. 下載 `predictions.jsonl`，放到 `ml/results/`，推上 GitHub。
5. GitHub Actions → 白話改寫模型 → `evaluate`。結果會出現在網站「我怎麼微調一個白話模型」頁。

`HF_REPO` 留 `None` 時，LoRA 只存在 Colab，關掉就不見了；要保留就自己登入 Hugging Face，設成私人 repo。

## 要不要放上網站讓大家用？（費用估算，2026 年 12 月查的價格）

| 做法 | 每月大約 | 速度 | 說明 |
|---|---|---|---|
| 不放線上模型，只放實驗紀錄 | 0 | — | 網站已經有實驗結果和投票示範 |
| Hugging Face Spaces 免費 CPU | 0，但新建需要 PRO 方案 9 美元／月 | 一次改寫約 20–60 秒 | 2 vCPU、16 GB；48 小時沒人用會睡著，下一位訪客要等它醒 |
| Hugging Face Inference Endpoints（T4） | 每小時 0.5 美元；開著不關約 360 美元，設成沒人用就關可以壓到幾美元 | 幾秒 | 依分鐘計費；從關閉狀態醒來要幾分鐘 |
| Render 1 CPU / 2 GB 方案，用 llama.cpp 跑量化後的模型 | 25 美元 | 一次改寫約 30–90 秒 | 和現在的問問小老師放在同一個平台 |
| 在訪客的瀏覽器裡跑（WebGPU） | 0 | 看訪客的電腦 | 每位訪客要先下載約 1 GB；手機和舊電腦跑不動 |

價格來源：[Inference Endpoints pricing](https://huggingface.co/docs/inference-endpoints/pricing)、[Spaces hardware](https://huggingface.co/docs/hub/main/spaces-gpus)、[Hugging Face pricing](https://huggingface.co/pricing)、[Render pricing](https://render.com/pricing)。
