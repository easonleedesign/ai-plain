// 全站共用的主題、路線與名詞資料。新增主題時改這裡，首頁、學習地圖、辭典都會跟著更新。

export type Topic = { slug: string; title: string; desc: string; level: '入門' | '核心' | '進階' | '生活'; minutes: number };

export const TOPICS: Topic[] = [
  { slug: 'what-is-ai', title: 'AI 是什麼', desc: '不是給規則，是給很多例子讓電腦自己學。', level: '入門', minutes: 6 },
  { slug: 'llm', title: 'LLM 是什麼', desc: '一個很會猜下一個字的程式。', level: '核心', minutes: 8 },
  { slug: 'token', title: 'Token', desc: 'AI 讀文字的單位，也是計費的單位。', level: '核心', minutes: 6 },
  { slug: 'hallucination', title: '幻覺', desc: 'AI 一本正經講錯話，為什麼會這樣。', level: '核心', minutes: 6 },
  { slug: 'prompt', title: '提示詞', desc: '像交代新同事做事，講越清楚越好。', level: '核心', minutes: 7 },
  { slug: 'rag', title: 'RAG', desc: '讓 AI 先翻資料再回答，像開書考。', level: '進階', minutes: 8 },
  { slug: 'agent', title: 'AI Agent', desc: '會自己規劃、用工具，把事情做完的助理。', level: '進階', minutes: 8 },
  { slug: 'ai-scam', title: '辨識 AI 詐騙', desc: '假聲音、假影片、假客服的六個訊號。', level: '生活', minutes: 6 },
  { slug: 'fine-tune', title: '我怎麼微調一個白話模型', desc: '用 600 組範例給小模型做職前訓練的實作紀錄。', level: '進階', minutes: 9 },
  { slug: 'rlhf', title: 'RLHF', desc: '請人比較兩個回答，用人的喜好教 AI 說話。', level: '進階', minutes: 7 }
];

export const ROUTES = [
  { title: '5 分鐘懂 AI', who: '完全新手、想知道大家在講什麼', items: ['what-is-ai', 'llm', 'hallucination', 'ai-scam'] },
  { title: '想用 AI 幫忙工作', who: '上班族、主管、想提升效率的人', items: ['llm', 'prompt', 'hallucination', 'rag'] },
  { title: '想當 AI 工程師', who: '學生、轉職者', items: ['what-is-ai', 'llm', 'token', 'rag', 'agent', 'fine-tune'] }
];

// 問問小老師的後端網址（Render）。本機測試可以用環境變數 PUBLIC_ASK_API 換成別的網址。
// 設成空字串時，網站不顯示小老師的選單，問答頁只顯示「準備中」。
export const ASK_API: string = (import.meta.env.PUBLIC_ASK_API || 'https://ai-plain.onrender.com').trim();

export const COMING = [
  ...(ASK_API ? [] : [{ title: '問問小老師', desc: '只根據本站文章回答的問答機器人，每個回答都附出處。' }]),
  { title: 'GraphRAG', desc: '把文章裡的概念和關係畫成知識圖譜，回答「A 和 B 有什麼關係」這類問題。' }
];

export const GLOSSARY: { term: string; plain: string; topic?: string }[] = [
  { term: 'AI（人工智慧）', plain: '讓電腦做出看起來需要人類智慧的事，例如認圖、對話。', topic: 'what-is-ai' },
  { term: '機器學習', plain: '不寫規則，給電腦很多例子，讓它自己找出規則。', topic: 'what-is-ai' },
  { term: '深度學習', plain: '用很多層的「神經網路」來學，適合圖片、聲音、文字。', topic: 'what-is-ai' },
  { term: '模型', plain: 'AI 學完之後得到的那個「會做事的程式」。', topic: 'what-is-ai' },
  { term: '訓練', plain: '讓模型看大量資料、慢慢調整，像準備考試。', topic: 'what-is-ai' },
  { term: '推論', plain: '模型學好之後實際回答問題，像上考場作答。', topic: 'what-is-ai' },
  { term: 'LLM（大型語言模型）', plain: '讀過大量文字、很會猜下一個字的模型，ChatGPT、Claude 都是。', topic: 'llm' },
  { term: 'Temperature（創意度）', plain: '控制 AI 回答保守還是大膽的設定。', topic: 'llm' },
  { term: 'Token', plain: 'AI 讀文字的小單位，計算長度和費用都用它。', topic: 'token' },
  { term: '上下文視窗', plain: 'AI 一次能看多少 token，超過的部分它就看不到。', topic: 'token' },
  { term: '幻覺', plain: 'AI 講出不存在或錯誤的內容，而且講得很肯定。', topic: 'hallucination' },
  { term: '提示詞（Prompt）', plain: '你交代 AI 做事的話。', topic: 'prompt' },
  { term: 'RAG（檢索增強生成）', plain: '讓 AI 先找相關資料，再根據資料回答。', topic: 'rag' },
  { term: 'Embedding（向量）', plain: '把文字變成一串數字，意思接近的文字，數字也接近。', topic: 'rag' },
  { term: '向量資料庫', plain: '專門用「意思」來找資料的資料庫。', topic: 'rag' },
  { term: 'AI Agent', plain: '會自己規劃步驟、使用工具完成任務的 AI。', topic: 'agent' },
  { term: 'Function Calling', plain: 'AI 判斷要呼叫哪個工具、要帶什麼資料的能力。', topic: 'agent' },
  { term: 'MCP', plain: '讓 AI 接上各種工具和資料的共通規格，像 USB-C。', topic: 'agent' },
  { term: '微調（Fine-tuning）', plain: '用特定資料再訓練模型，讓它在某件事上更拿手。', topic: 'fine-tune' },
  { term: 'LoRA', plain: '一種省資源的微調方法，不改整個模型，只加一小塊。', topic: 'fine-tune' },
  { term: '量化（Quantization）', plain: '把模型裡的數字存得粗一點，檔案變小、跑得動，品質只掉一點點。', topic: 'fine-tune' },
  { term: 'RLHF', plain: '請人類比較 AI 的兩個回答、選比較好的，再用這些選擇訓練模型。', topic: 'rlhf' },
  { term: 'DPO', plain: '直接用「選了哪個、沒選哪個」訓練模型的方法，比 RLHF 簡單。', topic: 'rlhf' },
  { term: 'Deepfake（深偽）', plain: '用 AI 做出的假影片、假聲音或假照片。', topic: 'ai-scam' }
];

export const bySlug = Object.fromEntries(TOPICS.map(t => [t.slug, t]));
