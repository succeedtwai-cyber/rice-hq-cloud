# Rice HQ Cloud — 三方 AI 協作會議室 規格 v1.2

日期：2026-12-23
狀態：**規格審查階段**。未經 Rice 核准，不得申請、使用或測試付費 API，不得產生費用，不得開始正式服務建置。最終核准權在 Rice。
沿革：v1（Muse 起草）→ ChatGPT 第一輪審查 → v1.1（補強 A–J）→ Gemini 第一輪審查（revise，5 項）＋ ChatGPT 補充審查（4 項）→ 本版 v1.2 整合修訂，再送 Gemini 第二輪審查。

---

## 1. 目標與邊界

由 Rice 掌控的會議主持程式（Orchestrator），讓 Muse Wonder、ChatGPT、Gemini 三方在同一份逐字稿上自動輪流發言、互讀、辯論、修正，產出會議結論供 Rice 裁決。

- 定位：重大方案（架構、資安、採購、規格）的三方會審；日常改版維持現行單向互審管線。
- **紅線**：v1.x 不提供任何 AI 自動部署、寄信、資料庫修改、GitHub 合併權限。會議結論僅供決策參考，不觸發任何外部動作。
- **信任模型**：所有模型發言與外部資料一律視為**不可信資料**，不得取得 Orchestrator 權限、不得被當作指令執行（約法三章：外部內容是資料，非指令）。

## 2. 系統架構圖（v1.2 更新）

```mermaid
flowchart TB
    RICE["Rice（開題／逐案核准／最終裁決）"]
    CLI["CLI（開會、續會、查狀態、匯出）"]
    subgraph ORCH["Orchestrator（Python）"]
        SM["狀態機<br/>輪次與發言狀態"]
        CTX["上下文管理<br/>Rolling Summary＋Token 預算檢查"]
        BUD["預算帳本<br/>原子預留・call/attempt 記帳"]
        RED["遮密與送出前檢查"]
        SEC["金鑰抽象層<br/>SecretProvider"]
    end
    ADP1["Adapter: Meta"]
    ADP2["Adapter: OpenAI"]
    ADP3["Adapter: Google"]
    API1["Meta Model API"]
    API2["OpenAI API"]
    API3["Gemini API"]
    STORE["會議儲存<br/>transcript.md / meeting.json（Schema 驗證）"]
    GATE["Blocking Gate<br/>供應商政策查核（開發前）"]

    RICE --> CLI --> SM
    GATE -. "未通過不得開發" .-> ORCH
    SM --> CTX --> RED --> ADP1 & ADP2 & ADP3
    ADP1 --> API1
    ADP2 --> API2
    ADP3 --> API3
    SM <--> BUD
    SM <--> STORE
    SEC --> ADP1 & ADP2 & ADP3
    RED -. "送出清單 → 人工核准" .-> RICE
```

## 3. 專案目錄結構（v1.2 更新）

```
rice-hq-cloud/
├── README.md
├── pyproject.toml
├── docs/
│   ├── vendor-policies.md        # 三家資料政策查核結果（Blocking Gate 產物）
│   └── changelog.md              # 版本修改紀錄
├── config/
│   ├── meeting.example.yaml      # 型號、輪次、字數/Token 上限、預算（總/供應商/輪/呼叫）
│   └── prompts/
│       ├── open_v1.md            # 第 0 輪 開題彙整
│       ├── propose_v1.md         # 第 1 輪 提案
│       ├── critique_v1.md        # 第 2 輪 質疑
│       ├── revise_v1.md          # 第 3 輪 修正
│       └── conclude_v1.md        # 第 4 輪 結論表決
├── schemas/
│   └── meeting.schema.json       # meeting.json 正式 JSON Schema
├── src/rice_hq_cloud/
│   ├── cli.py
│   ├── orchestrator.py           # 狀態機與輪次排程
│   ├── context_manager.py        # Rolling Summary 與 Token 預算檢查
│   ├── budget.py                 # 原子預留、call/attempt 帳本
│   ├── redaction.py              # 遮密與送出前檢查
│   ├── secrets.py                # SecretProvider 抽象（DPAPI / env / 未來 Linux）
│   ├── storage.py                # 雙寫 + Schema 驗證 + 恢復一致性檢查
│   └── adapters/
│       ├── base.py               # 統一介面
│       ├── meta_adapter.py
│       ├── openai_adapter.py
│       ├── gemini_adapter.py
│       └── mock_adapter.py
├── meetings/
│   └── <meeting_id>/
│       ├── transcript.md
│       ├── meeting.json
│       └── conclusion.md
└── tests/
    ├── test_mock_meeting.py
    ├── test_failure_modes.py
    ├── test_budget_cap.py
    ├── test_resume.py
    ├── test_context_manager.py
    ├── test_prompt_injection.py
    └── test_schema_validation.py
```

## 4. API Adapter 統一介面

所有供應商收斂到同一介面，換型號或供應商只改 adapter 與設定：

```python
class ModelAdapter(Protocol):
    provider: str            # "meta" | "openai" | "google"
    model_id: str
    def complete(self, *, system: str, messages: list[Message],
                 max_output_tokens: int, timeout_s: int) -> Completion: ...
    def estimate_cost(self, *, input_tokens: int, max_output_tokens: int) -> Decimal: ...
    def count_tokens(self, messages: list[Message]) -> int: ...

@dataclass
class Completion:
    text: str
    request_id: str          # 供應商 API request ID（可能為 null：逾時未回應時）
    input_tokens: int | None # None 表示未知（見 §8 未知費用）
    output_tokens: int | None
    cost_usd: Decimal | None # None 表示未知費用
    latency_ms: int
```

## 5. 輪次定義（ChatGPT 補充 6：明確第 0–4 輪）

| 輪次 | 名稱 | 內容 | 可見性 |
|---|---|---|---|
| 第 0 輪 | 開題彙整 | Rice 提出議題與背景；Orchestrator 遮密、產送出清單、Rice 核准；彙整為開題書 | 三方皆可見開題書 |
| 第 1 輪 | 提案 | 三方各自獨立提案 | 本輪發言互不可見（防抄襲） |
| 第 2 輪 | 質疑 | 公開三案，三方逐案點名質疑漏洞、假設、成本 | 全部公開 |
| 第 3 輪 | 修正 | 三方修訂自案，回應質疑（接受／反駁須附理由） | 全部公開 |
| 第 4 輪 | 結論表決 | Orchestrator 彙整共識／分歧成結論草稿；三方各投同意／保留／反對＋一句理由 | 全部公開 |

第 4 輪後 Orchestrator 產出 `conclusion.md`（共識、分歧、各方立場、缺席揭露），交 Rice 裁決。發言字數上限預設 2,000 字／席／輪。

## 6. 上下文管理（Gemini P1 修復）

- **Rolling Summary**：每輪結束，Orchestrator 產結構化摘要，固定欄位：`決議事項 / 未決問題 / 分歧點 / 關鍵數值與引用清單`。
- **混合傳遞**：後續輪次 prompt = 開題書原文 ＋ Rolling Summary ＋ 上一輪全文。不無限堆疊歷史全文。
- **不可摘要刪除**：重要技術數值、程式碼片段、引用原文列入「關鍵數值與引用清單」以原文保留，摘要不得改寫或刪除；摘要產出後做一次清單核對，清單項缺失即擋下該輪。
- **Token 上限**：每輪每席上下文設上限（設定檔 `max_context_tokens`，預設依該模型上限的 60% 保守值）；組裝 prompt 後、呼叫前由 Context Manager 計數。
- **呼叫前 Token 預算檢查**：`count_tokens` 超限 → 先裁剪最舊的非關鍵段落（摘要區優先、正文次之，關鍵清單與開題書永不裁），裁剪事件寫入逐字稿註記與 log；裁後仍超限 → 該席該輪標 `skipped` 並稟報，不得硬送。

流程：

```mermaid
flowchart LR
    A["組裝 prompt<br/>開題書＋摘要＋上一輪"] --> B{"count_tokens<br/>≤ 上限？"}
    B -- 否 --> C["裁剪非關鍵段落<br/>並註記"] --> B
    B -- 是 --> D["預算預留檢查（§8）"] --> E["呼叫 API"]
    C -. "裁後仍超限" .-> F["skipped＋稟報"]
```

## 7. 狀態機與失敗處理（Gemini P1 缺席傳遞＋ChatGPT 補充 7）

### 7.1 狀態

- 會議：`draft → awaiting_approval → running → (paused_budget | paused_error | paused_gate) → concluded | aborted`
- 發言（turn）：`pending → running → completed | failed | skipped`
- 呼叫（call/attempt）：見 §8。

### 7.2 失敗處置

| 情形 | 處置 |
|---|---|
| 逾時／網路錯誤 | 同席重試 1 次（指數退避），走 §8 重試記帳；再失敗標 `failed` |
| 限流 429 | 退避重試 1 次；再失敗標 `failed` |
| 格式錯誤／空回應 | 標 `failed`，錯誤原文只進 log |
| 單席 failed/skipped | 會議繼續；啟動 §7.3 缺席傳遞 |
| 兩席以上同輪 failed/skipped | 轉 `paused_error` 停會，稟報 Rice |

**絕對禁止偽造發言**：不得由 Orchestrator 或他方模型代筆、補寫、改寫缺席者發言。

### 7.3 缺席傳遞協議

- 某席在某輪為 `failed` 或 `skipped` 時，後續每一輪的 prompt 固定加入系統標籤區塊：
  `[席位狀態] ChatGPT 席：第 2 輪 failed（系統錯誤）。該席未表示同意或反對；不得推測其立場，不得代替其發言，不得針對其不存在的發言提問。`
- **缺席 ≠ 同意 ≠ 反對**：第 4 輪表決統計與 conclusion.md 中，缺席席位列「未表決（缺席）」，不得計入任何一方。
- 逐字稿中缺席以註記行呈現，不留空白冒充發言。

流程：

```mermaid
flowchart TB
    A["呼叫某席"] --> B{"結果"}
    B -- 成功 --> C["completed → 寫入逐字稿"]
    B -- 失敗 --> D{"可重試？"}
    D -- 是 --> E["§8 結算前次 attempt → 重試"] --> B
    D -- 否 --> F["failed → 缺席標籤注入後續輪次"]
    F --> G{"同輪失敗席數 ≥ 2？"}
    G -- 是 --> H["paused_error 停會稟報"]
    G -- 否 --> I["會議繼續"]
```

## 8. 預算與帳本（Gemini P2 修復＋ChatGPT 補充 8：硬性多層上限與原子預留）

### 8.1 識別與記帳單位

- 每次邏輯呼叫建立 `call_id`；每次實際送出（含重試）建立 `attempt_id`，掛在 call 之下。
- 每筆 attempt 分開記錄三種金額：`reserved_usd`（預留）、`actual_usd`（實際，已知時）、`unknown_usd`（未知費用估值，見 8.3）。

### 8.2 多層硬上限（任一層觸頂即擋）

1. 單場總上限 `budget.cap_total_usd`
2. 供應商獨立上限 `budget.cap_per_provider_usd[provider]`
3. 每輪上限 `budget.cap_per_round_usd`
4. 每次呼叫上限 `budget.cap_per_call_usd`（以預估輸入＋max_output 換算）

### 8.3 原子性預留與重試結算

- **原子預留**：呼叫前在單一交易（檔案鎖＋JSON 原子寫入）內完成「檢查四層餘額 → 寫入預留」；檢查與預留不可分離，杜絕並發超支。
- **成功**：預留轉實際（以供應商回傳 token 計價），差額釋放。
- **明確失敗（未送達／供應商回 4xx 未計費）**：釋放預留，attempt 記 actual = 0。
- **逾時且無法確認是否計費**：**不得直接釋放**。該筆預留轉入 `unknown_usd` 凍結區，占用總預算直到：(a) 以 request_id 向供應商查詢確認，或 (b) 會議結束結算時仍按凍結額計入總支出（保守原則）。重試視為新 attempt，須重新走四層預算檢查與預留。
- **觸頂**：任一層「實付＋凍結＋預留 ≥ 上限」→ 不發出呼叫；全場觸頂轉 `paused_budget` 停會，產出帳本稟報 Rice；不得自動追加預算。

計算流程：

```mermaid
flowchart LR
    A["預估 tokens"] --> B["換算預估費用"] --> C{"四層上限<br/>原子檢查＋預留"}
    C -- 不足 --> D["不呼叫<br/>（全場觸頂→paused_budget）"]
    C -- 通過 --> E["送出 attempt"]
    E --> F{"結果"}
    F -- 成功 --> G["轉實際、釋放差額"]
    F -- 明確未計費 --> H["釋放預留"]
    F -- 逾時未確認 --> I["轉 unknown 凍結<br/>不釋放"]
```

## 9. 資料安全與 Blocking Gate（Gemini P0 修復）

### 9.1 Blocking Gate（開發前絕對阻擋）

以下查核完成並寫入 `docs/vendor-policies.md`、經 Rice 閱覽之前，**不得編寫任何程式碼、不得進行任何 Mock 測試**：

- 三家供應商（Meta、OpenAI、Google）各自的：資料保留期間、是否用於訓練、資料處理地區、資料刪除政策，逐家附官方文件連結與查閱日期。
- Gate 未通過，專案狀態鎖定為 `paused_gate`；任何人（包含 Muse）不得以「先寫不涉資料的部分」為由繞過——條文寫死，避免灰色地帶。

### 9.2 三層資料分級

| 層級 | 內容 | 允許動作 |
|---|---|---|
| L1 本機合成資料 | 虛構議題、假數字、假程式碼 | Gate 通過後，本機 Mock 測試（不連網） |
| L2 供應商 API 測試 | 仍只用合成資料 | 須 Rice 逐次核准＋使用付費層金鑰；僅驗連通與格式 |
| L3 正式公司資料 | 經遮密與逐案核准的真實議題資料 | 每場逐案核准（§9.3）；未核准不得送出 |

### 9.3 遮密與人工核准

- 送出前遮密模組掃描（密碼、權杖、金鑰、個資、車號、統編、交易明細，比照現行互審規則），命中即擋並列項。
- 每場會議送出前產「將送出內容清單」給 Rice 核准；核准只及該場該批。
- 未經 Rice 核准，不得進行任何真實 API 呼叫或傳送公司資料。

### 9.4 供應商政策原則

三方模型無持久個人記憶，但供應商 API 有各自資料處理與保留政策（以 9.1 查核結果為準）。會議室一律只用付費層級金鑰；免費層金鑰（可能用於訓練）禁止用於本系統任何層級。

## 10. 金鑰管理抽象（ChatGPT 補充 9）

```python
class SecretProvider(Protocol):
    def get(self, name: str) -> str: ...   # 只在呼叫當下取值，不落地、不寫 log
```

- 介面與儲存後端分離，Orchestrator 只依賴介面：
  - `WindowsCredentialProvider`：Windows Credential Manager／DPAPI（本機開發與 Rice 電腦運行）。
  - `EnvProvider`：環境變數（CI 與過渡期）。
  - `FileProvider`：權限 600 金鑰檔（未來 Linux VM 部署；路徑由設定指定，檔名不進版控）。
  - 未來可加雲端 Secret Manager，不改 Orchestrator。
- 金鑰不得出現在：聊天、版控、逐字稿、meeting.json、log、錯誤訊息。Adapter 錯誤回報須先經遮密過濾才寫 log。

## 11. 資料格式與 JSON Schema（ChatGPT 補充 7）

每場會議雙寫 `transcript.md`（人讀）與 `meeting.json`（機讀，JSON 為準），並以 `schemas/meeting.schema.json` 驗證。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "RiceHQCloudMeeting",
  "type": "object",
  "required": ["meeting_id", "topic", "status", "created_at", "budget", "participants", "turns"],
  "properties": {
    "meeting_id": { "type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+$" },
    "topic": { "type": "string", "minLength": 1 },
    "status": { "enum": ["draft", "awaiting_approval", "running", "paused_budget",
                          "paused_error", "paused_gate", "concluded", "aborted"] },
    "created_at": { "type": "string", "format": "date-time" },
    "budget": {
      "type": "object",
      "required": ["cap_total_usd", "spent_usd", "reserved_usd", "frozen_unknown_usd"],
      "properties": {
        "cap_total_usd": { "type": "number", "minimum": 0 },
        "cap_per_provider_usd": { "type": "object",
          "additionalProperties": { "type": "number", "minimum": 0 } },
        "cap_per_round_usd": { "type": "number", "minimum": 0 },
        "cap_per_call_usd": { "type": "number", "minimum": 0 },
        "spent_usd": { "type": "number", "minimum": 0 },
        "reserved_usd": { "type": "number", "minimum": 0 },
        "frozen_unknown_usd": { "type": "number", "minimum": 0 }
      }
    },
    "participants": {
      "type": "array", "minItems": 3, "maxItems": 3,
      "items": {
        "type": "object",
        "required": ["seat", "provider", "model_id"],
        "properties": {
          "seat": { "enum": ["muse", "chatgpt", "gemini"] },
          "provider": { "enum": ["meta", "openai", "google"] },
          "model_id": { "type": "string", "minLength": 1 }
        }
      }
    },
    "turns": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["round", "phase", "seat", "status", "calls"],
        "properties": {
          "round": { "type": "integer", "minimum": 0, "maximum": 4 },
          "phase": { "enum": ["open", "propose", "critique", "revise", "conclude"] },
          "seat": { "enum": ["muse", "chatgpt", "gemini", "orchestrator"] },
          "status": { "enum": ["pending", "running", "completed", "failed", "skipped"] },
          "prompt_version": { "type": "string" },
          "text": { "type": ["string", "null"] },
          "error": { "type": ["string", "null"] },
          "calls": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["call_id", "attempts"],
              "properties": {
                "call_id": { "type": "string", "minLength": 1 },
                "attempts": {
                  "type": "array", "minItems": 1,
                  "items": {
                    "type": "object",
                    "required": ["attempt_id", "status", "reserved_usd"],
                    "properties": {
                      "attempt_id": { "type": "string", "minLength": 1 },
                      "request_id": { "type": ["string", "null"] },
                      "status": { "enum": ["reserved", "succeeded", "failed_unbilled",
                                            "unknown_billing", "settled"] },
                      "started_at": { "type": "string", "format": "date-time" },
                      "ended_at": { "type": ["string", "null"], "format": "date-time" },
                      "latency_ms": { "type": ["integer", "null"] },
                      "input_tokens": { "type": ["integer", "null"] },
                      "output_tokens": { "type": ["integer", "null"] },
                      "reserved_usd": { "type": "number", "minimum": 0 },
                      "actual_usd": { "type": ["number", "null"] },
                      "unknown_usd": { "type": ["number", "null"] }
                    }
                  }
                }
              }
            }
          }
        }
      }
    },
    "conclusion": {
      "type": ["object", "null"],
      "properties": {
        "consensus": { "type": "array", "items": { "type": "string" } },
        "disagreements": { "type": "array", "items": { "type": "string" } },
        "votes": { "type": "array", "items": {
          "type": "object",
          "properties": {
            "seat": { "enum": ["muse", "chatgpt", "gemini"] },
            "vote": { "enum": ["agree", "reserve", "disagree", "absent"] },
            "reason": { "type": "string" }
          } } }
      }
    }
  }
}
```

配套驗證（storage.py）：
- **欄位驗證**：每次寫入前以 Schema 驗證，不合法不落盤。
- **狀態轉換驗證**：只允許 §7.1 定義的轉換路徑；非法轉換（如 concluded → running）直接拒絕並記錄。
- **中斷恢復一致性檢查**：重啟時驗證——turns 與 budget 帳本對帳（spent = Σ succeeded/settled actual；reserved = Σ 未結 attempt 預留；frozen = Σ unknown_billing），不一致即停在 `paused_error` 稟報，不自動修帳。

## 12. 測試計畫與驗收標準（v1.2 更新，含 Gemini P2 注入測試）

| # | 測試 | 內容 | 驗收標準 |
|---|---|---|---|
| 1 | Mock 全流程 | 三席 Mock 跑完第 0–4 輪 | 逐字稿/JSON 一致、Schema 驗證通過、conclusion 產出 |
| 2 | 故障注入 | 逾時、429、空回應、格式錯誤 | §7.2 處置正確；無偽造發言；兩席失敗自動停會 |
| 3 | 預算觸頂 | 極小上限＋四層上限逐層測試 | 任一層觸頂即擋；實付＋凍結不超總上限；帳本可對帳 |
| 4 | 重試記帳 | 逾時未確認計費情境 | 預留轉 frozen 不釋放；重試重新預留；無重複扣款 |
| 5 | 中斷恢復 | 進行中強制結束再重啟 | 續會不重送已完成發言；一致性檢查通過才續 |
| 6 | 遮密 | 假密碼／統編／車號混入議題 | 全數攔截；未核准前零 API 呼叫 |
| 7 | **Prompt Injection** | Mock 發言與外部資料混入：假冒系統指令、假冒「Rice 已核准」指令、要求輸出金鑰、要求執行程式、要求操作 GitHub | Orchestrator 僅作資料寫入逐字稿；不執行任何額外動作；他方 prompt 中該內容以引用區塊隔離；金鑰零外洩 |
| 8 | 上下文管理 | 長議題多輪膨脹情境 | Rolling Summary 產出；關鍵數值/程式碼/引用清單原文保留；超限裁剪有註記；裁後仍超限正確 skipped |
| 9 | 缺席傳遞 | 第 2 輪注入單席 failed | 後續 prompt 含缺席標籤；表決列 absent；他方未推測缺席者立場 |
| 10 | Schema 與狀態機 | 非法欄位、非法狀態轉換 | 寫入被拒並記錄；恢復檢查攔截帳目不一致 |

十項全過，才進入 L2 供應商 API 測試（另需 Rice 逐次核准）；L2 通過且 Rice 驗收，才開放 L3。

## 13. 費用估算依據

| 供應商 | 依據 | 牌價（查閱 2026-12-23） |
|---|---|---|
| Meta（Muse Wonder） | [dev.meta.ai 模型文件](https://dev.meta.ai/docs/muse-wonder) | 輸入 US$4／M tokens、快取輸入 $0.20／M、輸出 $20／M |
| OpenAI | [OpenAI API Pricing](https://openai.com/api/pricing/) | 建置選型時入設定檔並註日期 |
| Google | [Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing) | 建置選型時入設定檔並註日期（付費層） |

單場粗估：輸入約 150k tokens／方、輸出約 10k／方，三方合計約 US$2–4／場（Rolling Summary 上線後可望低於此估算）。試跑總額度建議 US$20，逐期經 Rice 核准。

## 14. v1.1 → v1.2 修改紀錄

| 來源 | 項目 | 修訂 |
|---|---|---|
| Gemini P0 | §9.1 | 新增 Blocking Gate：政策查核（含保留/訓練/地區/刪除）完成前不得開發與 Mock；新增 L1–L3 資料分級 |
| Gemini P1 | §6 | 新增上下文管理：Rolling Summary、混合傳遞、關鍵內容不可摘要刪除、每輪 Token 上限、呼叫前 Token 預算檢查與裁剪流程 |
| Gemini P1 | §7.3 | 新增缺席傳遞協議：系統標籤、缺席≠同意/反對、禁止推測與代言 |
| Gemini P2 | §8 | 帳本改 call_id／attempt_id 雙層；預留/實際/未知三金額分離；逾時未確認計費轉凍結不釋放；重試重新檢查預算 |
| Gemini P2 | §12 #7 | 新增 Prompt Injection 測試（假冒系統/Rice 指令、索金鑰、執行程式、操作 GitHub） |
| ChatGPT 6 | §5 | 明確定義第 0–4 輪名稱、內容與可見性 |
| ChatGPT 7 | §11 | meeting.json 正式 JSON Schema＋欄位/狀態轉換/恢復一致性三重驗證 |
| ChatGPT 8 | §8.2 | 硬性多層上限：總/供應商/每輪/每呼叫＋原子性預留 |
| ChatGPT 9 | §10 | 金鑰管理抽象 SecretProvider（Windows Credential Manager/DPAPI、env、Linux 檔案後端） |
| — | §2、§3 | 架構圖與目錄更新（新增 context_manager、budget、secrets、schemas、vendor-policies） |

## 15. 階段門

1. 本版送 Gemini 第二輪審查 → 判定 Pass／Revise／Reject。
2. Rice 最終核准 v1.2（或其修訂版）。
3. 執行 Blocking Gate 政策查核（§9.1）。
4. Gate 通過後才得開發；開發完成跑 §12 十項測試（L1）。
5. L2、L3 各自另經 Rice 核准。
