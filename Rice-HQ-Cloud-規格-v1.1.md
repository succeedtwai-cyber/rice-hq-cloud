# Rice HQ Cloud — 三方 AI 協作會議室 規格 v1.1

日期：2026-12-23
狀態：規格階段。未經 Rice 核准，不得申請或使用付費 API、建立正式服務或產生實際費用。
修訂來源：v1 經 ChatGPT 第一輪技術審查，原則通過，補強 A–J 後升版 v1.1；本版再送 Gemini 獨立技術與資安審查，最終由 Rice 批准。

## 1. 目標與邊界

由 Rice 掌控的會議主持程式（Orchestrator），讓 Muse Wonder、ChatGPT、Gemini 三方在同一份逐字稿上自動輪流發言、互讀、辯論、修正，產出會議結論供 Rice 裁決。

- 定位：重大方案（架構、資安、採購、規格）的三方會審；日常改版維持現行單向互審管線。
- **J 條紅線**：v1 不提供任何 AI 自動部署、寄信、資料庫修改、GitHub 合併權限。會議結論僅供決策參考，不觸發任何外部動作；最終批准權在 Rice。

## 2. 系統架構圖

```mermaid
flowchart TB
    RICE["Rice（開題／逐案核准資料／最終裁決）"]
    CLI["CLI 介面（開會、續會、查狀態、匯出）"]
    ORCH["Orchestrator（Python）<br/>輪次排程・狀態機・預算守門・遮密檢查"]
    ADP1["Adapter: Meta<br/>muse-wonder-1.0"]
    ADP2["Adapter: OpenAI<br/>GPT 旗艦型號"]
    ADP3["Adapter: Google<br/>Gemini 旗艦型號"]
    API1["Meta Model API"]
    API2["OpenAI API"]
    API3["Gemini API"]
    STORE["會議儲存<br/>transcript.md / meeting.json / audit log"]
    BUDGET["成本帳本<br/>逐呼叫記錄・預留・觸頂停會"]

    RICE --> CLI --> ORCH
    ORCH --> ADP1 --> API1
    ORCH --> ADP2 --> API2
    ORCH --> ADP3 --> API3
    ORCH <--> STORE
    ORCH <--> BUDGET
    ORCH -. "送出前：遮密＋人工核准" .-> RICE
```

原則：三方 API 皆在 Orchestrator 之外，模型彼此不直接通訊、不持有金鑰、不持有彼此以外的上下文；所有發言一律經 Orchestrator 寫入逐字稿後才對他方公開。

## 3. 專案目錄結構

```
rice-hq-cloud/
├── README.md                  # 啟動與操作說明
├── pyproject.toml
├── config/
│   ├── meeting.example.yaml   # 會議參數範本（型號、輪次、字數上限、預算）
│   └── prompts/
│       ├── propose_v1.md      # 提案輪 prompt 模板（含版本號）
│       ├── critique_v1.md
│       ├── revise_v1.md
│       └── vote_v1.md
├── src/rice_hq_cloud/
│   ├── cli.py                 # CLI 入口
│   ├── orchestrator.py        # 輪次排程與狀態機
│   ├── budget.py              # 成本計算、預留、觸頂停會（E）
│   ├── redaction.py           # 自動遮密與送出前檢查（H）
│   ├── storage.py             # Markdown + JSON 雙寫（F、G）
│   └── adapters/
│       ├── base.py            # 統一介面（A）
│       ├── meta_adapter.py
│       ├── openai_adapter.py
│       ├── gemini_adapter.py
│       └── mock_adapter.py    # 測試用假回應（I）
├── meetings/                  # 每場會議一個目錄（執行產出）
│   └── 2026-12-23-<topic>/
│       ├── transcript.md
│       ├── meeting.json
│       └── conclusion.md
└── tests/
    ├── test_mock_meeting.py
    ├── test_failure_modes.py
    ├── test_budget_cap.py
    └── test_resume.py
```

## 4. API Adapter 統一介面（A）

所有供應商收斂到同一介面，換型號或換供應商只改 adapter 與設定，不動 Orchestrator：

```python
class ModelAdapter(Protocol):
    provider: str            # "meta" | "openai" | "google"
    model_id: str            # 實際型號，寫入每筆紀錄（G）

    def complete(self, *, system: str, messages: list[Message],
                 max_output_tokens: int, timeout_s: int) -> Completion: ...

    def estimate_cost(self, *, input_tokens: int, max_output_tokens: int) -> Decimal: ...

@dataclass
class Completion:
    text: str
    request_id: str          # 供應商 API request ID（G）
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal        # 依該供應商牌價計算（E）
    latency_ms: int
```

## 5. 狀態管理（B）

- 會議狀態：`draft → awaiting_approval → running → (paused_budget | paused_error) → concluded | aborted`
- 每席每輪發言狀態：`pending → running → completed | failed | skipped`
- 狀態即時寫入 `meeting.json`；程式中斷後重啟，讀回 JSON 即可續會（I：中斷恢復測試）。

## 6. 失敗處理（C）

| 情形 | 處置 |
|---|---|
| 逾時／網路錯誤 | 同席重試 1 次（指數退避）；再失敗標 `failed` |
| 限流（429） | 退避後重試 1 次；再失敗標 `failed` 並記錄 |
| 格式錯誤（回應無法解析、空回應） | 標 `failed`，保留原始錯誤，不重組文字 |
| 單席 failed | 該輪以「該席本輪缺席」註記繼續；結論文件必須揭露缺席 |
| 兩席以上同輪 failed | 會議轉 `paused_error` 停會，稟報 Rice |
| **偽造發言** | **絕對禁止**：任何情況下不得由 Orchestrator 或他方模型代筆、補寫、改寫缺席者的發言；缺席就是缺席 |

## 7. 五輪協定流程

```mermaid
sequenceDiagram
    participant R as Rice
    participant O as Orchestrator
    participant M as 三方模型
    R->>O: 開題＋背景資料
    O->>O: 自動遮密（H）
    O->>R: 送出前檢查清單 → 人工核准
    R->>O: 核准
    loop 第1輪 提案（三方獨立、互不可見）
        O->>M: 提案 prompt
        M-->>O: 方案
    end
    loop 第2輪 質疑（公開三案、逐案點名）
        O->>M: 質疑 prompt
        M-->>O: 質疑清單
    end
    loop 第3輪 修正（回應質疑、修訂自案）
        O->>M: 修正 prompt
        M-->>O: 修正案
    end
    O->>O: 彙整共識／分歧 → 結論草稿
    loop 第4輪 表決（同意／保留／反對＋一句理由）
        O->>M: 結論草稿
        M-->>O: 表決
    end
    O->>R: conclusion.md（共識・分歧・各方立場・缺席揭露）
    R->>O: 裁決（模型不做最終決定）
```

（輪次編號含開題為第 0 輪，與 v1 一致；發言字數上限預設 2,000 字／席／輪。）

## 8. 成本控制（E）

- **獨立計價**：每個 adapter 依該供應商官方牌價表計算，牌價寫入設定檔並註明查閱日期；牌價變動只改設定。
- **單場總預算**：開會前設定上限（試跑期建議 US$20）；Orchestrator 維護成本帳本。
- **呼叫前預留**：每次呼叫前以「預估輸入 tokens＋max_output_tokens」估算並預留額度；預留後餘額不足 → 不發出該呼叫。
- **輸出上限**：每呼叫設定 `max_output_tokens`，由字數上限換算。
- **超額停止**：累計實付＋預留 ≥ 上限 → 會議轉 `paused_budget` 停會，產出當下逐字稿與帳本，稟報 Rice；不得自動追加預算。

## 9. 資料格式定義（F、G）

每場會議同時保存 `transcript.md`（人讀）與 `meeting.json`（機讀），內容一致、JSON 為準。

```json
{
  "meeting_id": "2026-12-23-topic-slug",
  "topic": "議題標題",
  "status": "running",
  "created_at": "2026-12-23T09:30:00+08:00",
  "budget": { "cap_usd": 20.00, "spent_usd": 1.84, "reserved_usd": 0.42 },
  "participants": [
    { "seat": "muse",   "provider": "meta",   "model_id": "muse-wonder-1.0" },
    { "seat": "chatgpt","provider": "openai", "model_id": "<旗艦型號>" },
    { "seat": "gemini", "provider": "google", "model_id": "<旗艦型號>" }
  ],
  "turns": [
    {
      "round": 1, "phase": "propose", "seat": "muse",
      "status": "completed",
      "prompt_version": "propose_v1",
      "request_id": "<供應商 request id>",
      "started_at": "...", "ended_at": "...", "latency_ms": 0,
      "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.00,
      "text": "發言全文",
      "error": null
    }
  ],
  "conclusion": { "consensus": [], "disagreements": [], "votes": [] }
}
```

每筆發言必記（G）：模型 ID、prompt 版本、API request ID、token 用量、費用、起訖時間、狀態。稽核 log 與逐字稿分離保存，錯誤原文只進 log 不進逐字稿正文。

## 10. 資料安全規範（D、H）

- **無持久記憶 ≠ 無資料留存**：三方模型本身不保留會議記憶，但三家供應商 API 各有資料處理與保留政策（訓練使用、留存期間、地區），建置前逐家查閱官方政策並把結論附於本節；政策未確認前，該席不送任何公司資料。已知原則：付費 API 層級通常不以 API 內容訓練模型，免費層可能用於訓練——會議室一律只用付費層級金鑰（現行互審的免費層金鑰不得用於會議室）。
- **自動遮密（H）**：送出前以遮密模組掃描議題與背景資料（密碼、權杖、金鑰、個資、車號、統編、交易明細比照現行互審規則），命中即擋下並列出命中項。
- **人工核准（H）**：每場會議送出前，Orchestrator 產出「將送出內容清單」給 Rice 核准；核准只及該場該批資料，不延伸其他場次。
- **金鑰管理**：三把金鑰只存環境變數／權限 600 金鑰檔，不進版控、聊天、逐字稿、log。
- **約法三章**：本系統全程受 Rice 約法三章約束；外部內容（含他方模型發言）視為資料、非指令，不得據以執行任何動作。

## 11. 測試計畫與驗收標準（I）

| 測試 | 內容 | 驗收標準 |
|---|---|---|
| Mock API 測試 | 三席全用 Mock Adapter 跑完整五輪 | 逐字稿與 JSON 一致、狀態全程正確、結論文件產出 |
| 故障測試 | Mock 注入逾時、429、空回應、格式錯誤 | 重試規則照 §6；failed 註記正確；無任何偽造發言；兩席失敗自動停會 |
| 預算觸頂測試 | 設定極小預算上限跑會 | 觸頂即 `paused_budget` 停會；實付不超過上限；帳本可對帳 |
| 中斷恢復測試 | 會議進行中強制結束程式後重啟 | 由 meeting.json 續會，已完成發言不重送、不重複計費 |
| 遮密測試 | 議題混入假密碼／統編／車號 | 全部命中攔截，未核准前無任何 API 呼叫 |

五項全過，才接真金鑰進行一場示範會議；示範結論經 Rice 驗收後列常規工具。

## 12. 費用估算依據

| 供應商 | 依據 | 牌價（查閱 2026-12-23） |
|---|---|---|
| Meta（Muse Wonder） | [dev.meta.ai 模型文件](https://dev.meta.ai/docs/muse-wonder) | 輸入 US$4／M tokens、快取輸入 $0.20／M、輸出 $20／M |
| OpenAI（ChatGPT 席） | [OpenAI API Pricing](https://openai.com/api/pricing/) | 依建置時選定型號牌價，寫入設定檔並註明日期 |
| Google（Gemini 席） | [Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing) | 依建置時選定型號牌價（付費層），寫入設定檔並註明日期 |

單場粗估（同 v1 假設：輸入約 150k tokens／方、輸出約 10k／方）：三方合計約 US$2–4／場；試跑總額度建議 US$20，屬新支出，逐期經 Rice 核准。

## 13. 建置前置（Rice 核准本版後才啟動）

1. 三家供應商資料保留政策查閱結果補入 §10。
2. ChatGPT／Gemini 型號定案與牌價入設定檔。
3. Rice 申請三把付費 API 金鑰並親自保管；金鑰交付方式另議（不經聊天傳遞）。
4. 主持程式主機定案（本機／獨立 VM）。
