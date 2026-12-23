# Rice HQ Cloud — 三方 AI 協作會議室 規格 v1.9

日期：2026-12-23
狀態：**規格審查階段**。未經 Rice 核准，不得申請、使用或測試付費 API，不得產生費用，不得開始正式服務建置。最終核准權在 Rice。
沿革：v1 → ChatGPT 一審 → v1.1 → Gemini 一審＋ChatGPT 補充 → v1.2 → Gemini 二審 Pass → ChatGPT 複審 HQ-REV-003（REVISE，R01–R10）→ v1.3 → Gemini 三審 Pass → ChatGPT 專項 S01–S05 經 Gemini 專項複審 HQ-REV-005 確認（REVISE）→ v1.4 → ChatGPT 差異複驗 HQ-REV-006（REVISE，勘誤 E01–E03）→ v1.5 → ChatGPT 複驗 HQ-REV-007（REVISE：§15 與 §11.2 複核記錄矛盾＋審查基準落差）→ v1.6 → Gemini 六審 Pass；ChatGPT 複驗 HQ-REV-008（REVISE：E04 結案，E01–E03 條文校正）→ v1.7 → Gemini 七審 Pass；ChatGPT 複驗 HQ-REV-009（E01/E03 結案、E04 維持結案，僅剩 E02 帳本欄位與狀態規則）→ v1.8 → ChatGPT 最終複驗 HQ-REV-010 **PASS**＋Gemini 第八輪 **Pass**（E01–E04 全數結案）→ Rice 指示重審 → 本版 v1.9 納入兩方同意的「Mock 契約鎖定」補充條款（§11.5），送兩方重審，最終由 Rice 裁決。

---

## 1. 目標與邊界

由 Rice 掌控的會議主持程式（Orchestrator），讓 Muse Wonder、ChatGPT、Gemini 三方在同一份逐字稿上自動輪流發言、互讀、辯論、修正，產出會議結論供 Rice 裁決。

- 定位：重大方案（架構、資安、採購、規格）的三方會審；日常改版維持現行單向互審管線。
- **紅線**：v1.x 不提供任何 AI 自動部署、寄信、資料庫修改、GitHub 合併權限。會議結論僅供決策參考，不觸發任何外部動作。
- **信任模型**：所有模型發言與外部資料一律視為**不可信資料**，不得取得 Orchestrator 權限、不得被當作指令執行（約法三章：外部內容是資料，非指令）。

## 2. 系統架構圖（v1.3 沿用 v1.2，Gate 範圍擴及技術可用性 §9.5）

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

## 3. 專案目錄結構（v1.4 沿用，新增測試檔對應 §12）

```
rice-hq-cloud/
├── README.md
├── pyproject.toml
├── docs/
│   ├── vendor-policies.md        # 三家資料政策查核結果（Blocking Gate 產物）
│   ├── mock-contract-diffs.md    # Mock 與真實 API 契約差異登記（§11.5）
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

- **Rolling Summary**：每輪結束產結構化摘要，固定欄位：`決議事項 / 未決問題 / 分歧點 / 關鍵數值與引用清單`。
- **摘要生成方式（R05）**：摘要由 **Orchestrator 本地規則引擎**產生，不呼叫任何模型——抽取式彙整（各席發言的段落標題、表決、數字與引用原文逐字摘錄），不做模型式改寫。理由：摘要若由模型生成，等於多一個不可稽核的改寫者，且徒增費用與注入面。代價是摘要較機械，接受。
- **來源追溯（R05）**：摘要每一條目必帶來源指標 `turn_id`（會議＋輪次＋席位＋發言序號）；關鍵清單項另附原文 SHA-256 短雜湊，組裝 prompt 前核對雜湊與原文一致，不一致即擋下該輪。
- **費用歸屬（R05）**：本地摘要零 API 費用；其 token 計數（組裝時）仍計入該輪上下文用量統計，但不計費。若未來改採模型摘要，須另立修訂：摘要呼叫比照一般呼叫走 call/attempt 帳本並註明歸屬輪次。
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

### 7.4 歷史缺席與恢復參與（R06）

- **缺席是逐輪的，不是逐場的**：某席在第 N 輪 failed/skipped，只影響第 N 輪；第 N+1 輪起該席自動恢復參賽資格，Orchestrator 照常呼叫。**測試對應（HQ-REV-007 校正）**：§12 測試 #9 驗證的是「缺席該輪記 absent」；#17 驗證的是「後續輪次恢復參與並就後續輪次（含第 4 輪若出席）保有表決權」——兩者以輪為單位適用，情境不同、不矛盾。恢復後的 prompt 除常規內容外，附「你缺席的輪次摘要」（取自 Rolling Summary），並標籤註明其缺席過，不假裝它全程在場。
- **最終表決資格**：第 4 輪表決時，出席（completed）的席位才有表決權；第 4 輪本身缺席者列 absent。曾在第 1–3 輪缺席不剝奪表決權，但 conclusion.md 須揭露其缺席輪次，讓 Rice 評估其表決的資訊完整性。
- **整場缺席門檻**：某席第 1–3 輪全數 failed/skipped → 會議轉 `paused_error`，不得以「兩席會議」名義產出結論（結論的正當性建立在三方參與；兩席結論另經 Rice 核准才得降格進行，並於結論文件標明降格）。
- **兩種合法結案型態（S04 對齊）**：結論產出型態分兩種，記錄於 conclusion 的 `outcome` 欄位——
  - `completed`：三方全員完成規定輪次與表決。
  - `completed_degraded`：至少一席缺席，但已獲 Rice 明確核准降格、存活席位 ≥ 2；合法產出結論，且 conclusion.md 首段強制標註「降格決議」＋缺席席位與原因，votes 中缺席者列 absent。
  兩種型態皆為合法結案；未獲降格核准而有缺席者，不得產出任一型態結論（停在 paused_error）。測試 #9、#17、#23 的斷言與本條一致。

### 7.5 中斷恢復與防重複送出（R03）

- **寫入順序（write-ahead）**：任何 API 呼叫送出**之前**，先把該 attempt 以 `reserved` 狀態落盤（meeting.json 原子寫入）；回應收到後再更新為終態。程式在「已送出、未落盤結果」的窗口崩潰時，恢復後該 attempt 呈 `reserved` 未結狀態。
- **未結 attempt 處置**：恢復時發現未結 attempt → 一律視為 `unknown_billing`（可能已計費、結果未知），轉凍結區（§8.3），**絕不自動重送同一呼叫**；該 turn 標 `failed` 並啟動缺席傳遞。若供應商支援以 request_id／冪等鍵查詢，查證後才結算。
- **冪等鍵**：供應商支援 idempotency key 時，Adapter 以 `call_id` 為冪等鍵送出，重試沿用同一鍵，供應商端去重；不支援的供應商以本節 write-ahead＋不自動重送為唯一防線，並在 §9.5 可用性查核中記錄各家支援情形。
- **恢復一致性**：恢復流程依 §11 末段對帳；turns 狀態與帳本不一致 → `paused_error`，不自動修帳、不續會。

### 7.6 完整狀態轉換與續會矩陣（R09）

會議狀態轉換（僅列允許；未列出者一律禁止並記錄）：

| 現態＼事件 | 核准送出 | 呼叫開始 | 單席失敗 | 兩席失敗 | 預算觸頂 | Gate 未過 | 全輪完成 | Rice 中止 | 恢復續會 | 核准失效（S05） |
|---|---|---|---|---|---|---|---|---|---|---|
| draft | →awaiting_approval | ✗ | ✗ | ✗ | ✗ | →paused_gate | ✗ | →aborted | ✗ | ✗ |
| awaiting_approval | — | →running | ✗ | ✗ | ✗ | ✗ | ✗ | →aborted | ✗ | —（尚未核准，無失效） |
| running | — | — | 保持 running（缺席傳遞） | →paused_error | →paused_budget | ✗ | →concluded | →aborted | ✗ | **→awaiting_approval** |
| paused_budget | Rice 追加預算→running | ✗ | ✗ | ✗ | — | ✗ | ✗ | →aborted | →running（僅 Rice 核准追加後） | **→awaiting_approval** |
| paused_error | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | →aborted | →running（僅一致性檢查通過＋Rice 核准） | **→awaiting_approval** |
| paused_gate | ✗ | ✗ | ✗ | ✗ | ✗ | — | ✗ | →aborted | →draft（Gate 通過後重新核准） | ✗ |
| concluded / aborted | 終態，無轉換 | | | | | | | | | |

核准失效邊（S05）：running／paused_budget／paused_error 因資料、模型、prompt 或預算變更導致核准雜湊不符時，合法退回 awaiting_approval；退回時原 approval 依 §9.3 標記 invalidated 並封存稽核，不得覆寫。本版用詞統一：中止終態為 `aborted`（不另設 cancelled）。

turn 狀態轉換：`pending → running → completed | failed | skipped`；終態不可逆；恢復時 `running` 的 turn 一律先結算為 failed（依 §7.5）才得續會。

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

### 8.4 實際費用超出預留的處置（R01）

預留是「估算」，實付可能超出（供應商計價含 reasoning tokens、快取折扣差異、token 計數落差）。規格不假裝預留等於實付：

- **超支認列**：回應回來後以供應商回傳用量計實際費用；實付 > 預留時，差額直接認列入帳（已發生的費用不能拒付），同時觸發：(a) 該呼叫標 `over_reserved` 旗標；(b) 立即重算四層餘額；(c) 若任一層已被突破，會議在**該輪結束後**轉 `paused_budget`（不腰斬進行中的輪次，但不再發出任何新呼叫），稟報 Rice 附超支明細。
- **估算緩衝**：預留估算預設加 20% 緩衝（設定檔 `budget.reserve_buffer_ratio`），吸收計數落差；緩衝只影響預留占用，不影響實付認列。
- **供應商端硬限制優先**：能用供應商原生機制封頂的，一律併用——見 §8.5。

### 8.5 SDK 自動重試關閉與外部帳單限制（R01）

- **SDK 重試歸 Orchestrator 管**：三家 Adapter 一律關閉 SDK／HTTP 客戶端內建自動重試（max_retries=0 或等效設定），所有重試只走 §7.2＋§8.3 的帳本流程。理由：SDK 內部重試對帳本不可見，是重複計費與預留失準的最大來源。Adapter 驗收測試須證明單次 complete() 最多送出一個 HTTP 請求（重試參數注入測試，§12 #11）。
- **外部帳單監控（belt and suspenders，S01 釐清）**：在三家供應商後台各設預算警報（若該家提供）。**明文定位：供應商預算警報是非同步通知（延遲數分鐘至數小時），僅作外部二級監控與事後對帳提醒，不具即時截斷能力，不得視為硬性上限、不得作為 Orchestrator 放行呼叫的依據。** 硬性上限只有 Orchestrator 帳本一道（§8.2–§8.4）。各家是否提供硬性消費封頂（hard cap）功能，於 §9.5 查核時逐家確認；有 hard cap 者併用並記錄，無者註明僅靠帳本並加嚴緩衝至 30%。

### 8.6 逐模型、逐輪費用估算（R10）

開會前（第 0 輪）Orchestrator 產「費用預估表」給 Rice 隨核准清單一併核准，格式：

| 席位（模型） | 輪次 | 預估輸入 tokens | 預估輸出 tokens | 單價（入／出） | 預估費用 |
|---|---|---|---|---|---|
| muse（muse-wonder-1.0） | 1 提案 | … | … | $4／$20 per M | … |
| …（三席 × 第 1–4 輪共 12 列） | | | | | |
| **合計與上限對照** | | | | | 預估總額 vs cap_total |

估算依據：輸入以開題書＋逐輪上下文成長模型（第 N 輪 ≈ 開題書＋摘要＋前輪全文）試算；輸出以字數上限換算。會議結束後產「預估 vs 實際」對照表入 conclusion.md 附錄，作為下次估算校準依據。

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

### 9.3 遮密與人工核准（R02：核准綁定）

- 送出前遮密模組掃描（密碼、權杖、金鑰、個資、車號、統編、交易明細，比照現行互審規則），命中即擋並列項。
- **核准綁定**：每場會議的核准不是口頭一句「准」，而是對一份**核准清單**的綁定確認，清單內容寫入 meeting.json 的 `approval` 區塊並計算 SHA-256：
  - 將送出資料本體的 SHA-256（開題書＋背景資料，遮密後版本）
  - 三席的供應商與確切 model_id
  - prompt 模板版本（五輪各一）
  - 四層預算上限與 §8.6 費用預估表雜湊
- **失效條件**：上述任一項在核准後變更（資料增刪、換模型、改 prompt、調預算），核准自動失效，會議退回 `awaiting_approval`，須重新核准。Orchestrator 在每次呼叫前比對的是**核准綁定四項各自的雜湊**（資料來源雜湊、模型清單、prompt 版本、預算）與現行設定，不符即拒絕送出；整份 outbound payload 的雜湊不參與此比對（理由與三段驗證見 §9.4）。
- 核准紀錄含核准人（Rice）與時間；核准只及該場該批，不延伸其他場次。
- 未經 Rice 核准，不得進行任何真實 API 呼叫或傳送公司資料。
- **雜湊的定位（S02 釐清）**：上述 SHA-256 是**內容完整性雜湊**（保證被核准的內容未被竄改），**不是核准者身分簽章**（不能證明按下核准的是 Rice 本人）。v1.x 的信任邊界＝本機 OS 帳號權限＋CLI 互動確認（單人本機情境）；任何能存取本機檔案的行程都在信任邊界之內，此限制明文記錄、不假裝已解決。多人／遠端操作的身分簽章（Ed25519／WebAuthn）列 v2.0 範圍，本版不做。
- **核准失效的稽核（S05 連動）**：核准失效時，原 approval 區塊標記 `invalidated_at` 與失效原因後封存於 meeting.json 的 `approval_history`，不得直接覆寫抹除；新核准另建新區塊。

### 9.4 出站閘門：逐次遮密（S02 修復，P0）

第 0 輪的開題遮密只是第一道。**第 1–4 輪每一次 API 呼叫送出前**，Orchestrator 必須對該次完整 outbound payload（系統標籤＋摘要＋他方發言＋本席上下文）重新執行 mask_secrets 掃描：

- 理由：模型發言可能回推、還原或意外夾帶敏感資訊（第 0 輪遮住的內容可能被模型以變形方式吐回），只遮第一次等於後四輪裸奔。
- 命中處置：命中即遮罩該段並記錄（輪次、席位、命中類別、命中數），並把該次 `outbound_sha256`（遮罩後）寫入對應 attempt 紀錄；命中「金鑰／密碼」等級者，該次呼叫直接阻擋並稟報 Rice，不只遮罩放行。
- 此閘門對三席一視同仁，與該席是否曾核准無關；核准（§9.3）管的是「資料可否離開本機」，出站閘門管的是「每一份實際離開的內容」。
- **逐次授權範圍檢查（HQ-REV-007 提出、HQ-REV-008 校正）**：遮密之外，每次呼叫還須驗證「本次 payload 在已核准範圍內」。**不得**拿整份 payload 雜湊與核准雜湊相比——第 2–4 輪 payload 必然包含他席發言與摘要，雜湊必然不同，比對整份會誤擋正常會議。改採三段驗證：
  1. **核准來源未變**：payload 中源自核准資料的部分（開題書＋背景資料，遮密後版本），其雜湊須與 §9.3 核准綁定的資料雜湊一致；不一致＝來源被變更，阻擋並退回 awaiting_approval。
  2. **新增內容可溯源**：payload 中其餘內容只允許兩種來源——(a) 已核准的資料來源、(b) 本場會議的衍生內容（逐字稿既有 turn 與由其產生的 Rolling Summary，每段須可溯源至 turn_id，§5）。出現第三種來源（外部新資料、未核准文件）即阻擋。
  3. **出站雜湊只供稽核**：整份 outbound payload 的 SHA-256 照舊逐次記錄（outbound_sha256），供事後稽核比對，**不**作為核准比對之用。
  **未經核准的資料，即使不含密碼或個資、即使遮密後無敏感字串，一律不得送出**——遮密不是授權的替代品。
- **執行者明定（E01 修復）**：遮密的執行者是 **Orchestrator 本機的 redaction 模組**（§3 目錄 `redaction.py`），在本機、送出前、網路呼叫之前執行；**不依賴、也不委託任何供應商端功能**。三家一致：Meta／OpenAI／Google 三席的 outbound payload 都先經同一 redaction 模組、同套規則（現行互審 mask_secrets 規則集）處理後才送出，無一例外、不因供應商而異。供應商端若另有內容過濾屬其自身機制，與本閘門無關、不計入本規格的遮密保證。redaction 模組無法載入規則集或執行失敗時，該次呼叫直接阻擋（fail-closed），不得略過。

### 9.5 供應商 API 技術可用性查核（R07，併入 Blocking Gate）

Blocking Gate 除資料政策外，另須逐家驗證技術可用性並記錄於 vendor-policies.md，未驗證完不得開發：

- 目標型號在 Rice 所在地區可申請、可呼叫（地區限制、預覽狀態）。
- 支援的冪等鍵機制（§7.5）、request_id 查詢與用量查詢方式。
- 帳戶層級消費上限／預算警報功能是否存在（§8.5）。
- 限流額度是否足供五輪會議節奏。
- 付費層級的資料政策文件連結（與 §9.1 同步完成）。

### 9.6 供應商政策原則

三方模型無持久個人記憶，但供應商 API 有各自資料處理與保留政策（以 9.1 查核結果為準）。會議室一律只用付費層級金鑰；免費層金鑰（可能用於訓練）禁止用於本系統任何層級。

## 9.7 例外處置權責表（E02 修復）

降格結案與核准失效兩種例外，判斷標準、負責者與留存方式明定如下，不留裁量空間：

| 例外 | 觸發／判斷標準（自動判定，不靠人工感覺） | 決定者 | 留存方式 |
|---|---|---|---|
| 降格結案（completed_degraded） | 任一席任一輪 failed/skipped，且 Rice 於會議結束前明確核准降格、存活席位 ≥ 2 | **Rice**（Orchestrator 只提出、不得自行降格） | meeting.json conclusion.outcome=completed_degraded＋degraded_reason（缺席席位與原因）；conclusion.md 首段標註「降格決議」 |
| 核准失效 | 每次呼叫前雜湊比對：資料／模型／prompt／預算任一與 approval 雜湊不符（§9.3），由 Orchestrator 自動判定 | 無裁量：Orchestrator 自動執行退回 awaiting_approval；重新核准由 **Rice** | 原 approval 標 invalidated_at＋失效原因，封存於 approval_history（§9.3）；狀態轉換依 §7.6 |
| 兩席以上同輪失敗 | 同輪 failed/skipped 席位 ≥ 2（自動計數） | 無裁量：自動 paused_error；是否續辦由 **Rice** | meeting.json 狀態與各 turn error 欄位；稟報紀錄 |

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
    "approval": {
      "type": ["object", "null"],
      "description": "R02 核准綁定：核准後不得為 null（業務規則 §11.1.5）",
      "properties": {
        "approved_by": { "type": "string" },
        "approved_at": { "type": "string", "format": "date-time" },
        "payload_sha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" },
        "models": { "type": "object" },
        "prompt_versions": { "type": "object" },
        "budget_sha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" }
      }
    },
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
        "frozen_unknown_usd": { "type": "number", "minimum": 0 },
        "over_budget": { "type": "boolean", "default": false }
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
                      "input_tokens": { "type": ["integer", "null"], "minimum": 0 },
                      "output_tokens": { "type": ["integer", "null"], "minimum": 0 },
                      "reserved_usd": { "type": "number", "minimum": 0 },
                      "actual_usd": { "type": ["number", "null"], "minimum": 0 },
                      "unknown_usd": { "type": ["number", "null"], "minimum": 0 },
                      "outbound_sha256": { "type": ["string", "null"], "pattern": "^[a-f0-9]{64}$" }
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
        "outcome": { "enum": ["completed", "completed_degraded"] },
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
- **狀態轉換驗證**：只允許 §7.6 矩陣的轉換路徑；非法轉換（如 concluded → running）直接拒絕並記錄。
- **中斷恢復一致性檢查**：重啟時驗證——turns 與 budget 帳本對帳（spent = Σ succeeded/settled actual；reserved = Σ 未結 attempt 預留；frozen = Σ unknown_billing），不一致即停在 `paused_error` 稟報，不自動修帳。

### 11.1 跨欄位業務規則驗證（R04）

JSON Schema 只能驗單欄位形狀；跨欄位規則由 storage.py 的業務驗證層在每次寫入與每次恢復時執行，任一不過即拒絕寫入／停在 paused_error：

1. 帳本守恆：`spent = Σ actual（succeeded/settled）`；`reserved = Σ reserved（未結 attempt）`；`frozen = Σ unknown（unknown_billing）`。
2. 預算不變量分工（S01 修復）：本條只管**呼叫前閘門**——新呼叫送出前 spent＋reserved＋frozen＋預估 ≤ 各層 cap，不足即不發出。**事後入帳不受本條阻擋**：已實際產生的費用依 §8.4 無條件認列，認列後若 spent 超出 cap，帳本標 `over_budget=true`（§11 Schema budget 區塊）並鎖死後續所有未執行呼叫，會議於該輪結束後轉 paused_budget。兩者不矛盾：閘門管「能不能再花」，入帳管「已花的必須記」。
3. turn 完整性：completed 的 turn 必有 text 且至少一個 succeeded attempt；failed/skipped 的 turn text 必為 null。
4. 輪次順序：turns 的 round 必須非遞減；第 N 輪任何 turn 存在前，第 N−1 輪三席 turn 必須全為終態。
5. 核准綁定（R02）：status 為 running 後，approval 區塊的雜湊必須與現行資料／模型／prompt／預算重算雜湊一致。
6. 表決一致性：conclusion.votes 中 vote=absent 的席位，其第 4 輪 turn 必須為 failed/skipped；反之 completed 者不得列 absent。
7. 缺席門檻：任一席第 1–3 輪全 failed/skipped 而 status=concluded 者，非法（違反 §7.4）；但經 Rice 核准降格者，結論須以 §7.4 的 completed_degraded 型態產出，不受本條阻擋（S04 對齊）。
8. 唯一性（S03）：participants 三席 seat 不得重複；turns 內（round, seat）組合不得重複；全域 call_id、attempt_id、request_id（非 null 時）不得重複——JSON Schema 管不到唯一性，由本層強制，違反即拒絕寫入（防 resume 覆蓋已完成發言）。
9. 非負性（S03）：所有 tokens 與金額欄位（含 actual/unknown）必須 ≥ 0（Schema 已設 minimum，本層復核，防負數墊高剩餘預算）。
10. 表決嚴格性（S03）：conclusion.votes 的 vote 僅允許 Schema enum（agree/reserve/disagree/absent），空字串、null、自由文字一律拒絕。
11. 必填完整性（HQ-REV-007 提出、HQ-REV-008 校正）：寫入或狀態轉換時強制檢查——budget 物件沿用 §8.2 既有四層欄位（cap_per_call_usd、cap_per_round_usd、cap_total_usd、cap_per_provider_usd），四欄缺一即拒絕寫入（不另設日/月上限欄位，日/月僅為報表彙總口徑）；conclusion 產生時 votes 必須恰含三席各一筆（缺席席位以 absent 記，不得省略）；稽核欄位（call_id、attempt_id、model_id、時間戳）於每次呼叫紀錄皆必填。**費用欄位依 attempt 狀態分級（HQ-REV-009 校正）**：未知費用欄位全規格統一為 §8.3／§11 既有的 `unknown_usd`。tokens／actual_usd 何時必填、何時可為 null，依 attempt 狀態按下表驗證，不得一概而論：
  | attempt 狀態 | 用量與費用規則 |
  |---|---|
  | reserved | 實際 tokens、actual_usd 可為 null；預留金額（reserved_usd）必填 |
  | succeeded | 實際用量與費用必填 |
  | failed_unbilled | 實際費用為 0；未知用量允許 null |
  | unknown_billing | 實際用量與費用可為 null；unknown_usd 必填並凍結 |
  | settled | 已確認費用必填；未取得的用量不得捏造（留 null 並註記來源缺失） |
  不符上表者視為寫入失敗並阻擋後續流程，不得以空值矇混。

### 11.2 JSON 唯一真實來源與 Markdown 重建（R08）

- **meeting.json 是唯一真實來源（single source of truth）**；transcript.md 與 conclusion.md 都是由 JSON 產生的**衍生视图**，不得反向編輯、不得作為恢復依據。
- **重建機制**：storage.py 提供 `render` 功能，任一 md 遺失、損毀或與 JSON 不符時，可由 JSON 全量重建；每次會議結束自動重建一次並比對雜湊，差異以 JSON 為準覆寫並記錄。
- 人工註記若需保留，只能寫入 JSON 的專屬欄位（如 conclusion 的 Rice 裁決欄），不得手改 md。

## 11.5 Mock 契約鎖定（封版補充條款，v1.9）

源起：Gemini 封版結語提出 Contract Drift 風險，ChatGPT 總管同意增補並限定四項範圍。本節為 L1 純 Mock 開發的契約紀律，不改動既有架構與已結案條文：

1. **資料格式**：Mock Adapter 必須實作與正式 Adapter 相同的介面與 §11 Schema（含必填、唯一性、非負與五態費用規則）；回傳結構不得增刪欄位。
2. **異常處理**：Mock 必須能重現規格明定的錯誤情境（逾時、限流、供應商錯誤、帳款未知）；不得為了讓測試通過而忽略錯誤、吞掉例外或回傳假成功。
3. **重試機制**：Mock 模式下同樣遵守 §7.5／§8 的重試、預算預留與帳本規則（SDK 自動重試關閉、預留先行、未知凍結）；不得在 Mock 層另設寬鬆路徑。
4. **契約差異登記**：Mock 行為與真實 API 的每一處已知差異（錯誤碼、逾時秒數、限流語意、回應欄位等），逐項登記於 `docs/mock-contract-diffs.md`；**未登記不得視為已確認零差異**；尚未查證的項目須標記為待確認，已知差異須於切換真實介面（L2）前逐項核銷。（HQ-REV-011 文字校正）

## 12. 測試計畫與驗收標準（v1.4：共 25 項）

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
| 9 | 缺席傳遞 | 第 2 輪注入單席 failed | 只驗證缺席標籤與禁止代言：後續 prompt 含缺席標籤；該席該輪記 absent；他方未推測缺席者立場（不驗證後續輪次的表決權，見 #17） |
| 10 | Schema 與狀態機 | 非法欄位、非法狀態轉換 | 寫入被拒並記錄；恢復檢查攔截帳目不一致 |
| 11 | SDK 重試隔離（R01） | Adapter 指向本機假端點，注入逾時 | 單次 complete() 恰送出 1 個 HTTP 請求；重試只走帳本流程 |
| 12 | 實付超預留（R01） | Mock 回傳用量大於預估 | 差額認列、over_reserved 旗標、該輪後 paused_budget、不再發新呼叫 |
| 13 | 核准綁定（R02） | 核准後偷改資料／模型／預算任一項 | 雜湊不符，呼叫被拒，退回 awaiting_approval |
| 14 | 未知呼叫恢復（R03） | 送出後、落盤前強制崩潰 | attempt 轉 unknown_billing 凍結；不自動重送；turn 走缺席傳遞 |
| 15 | 業務規則驗證（R04） | 逐條破壞 §11.1 七條規則 | 每條都被攔截並記錄，無一漏過 |
| 16 | 摘要追溯（R05） | 竄改關鍵清單原文一字 | 雜湊核對擋下該輪；摘要每條可回溯 turn_id |
| 17 | 缺席與表決資格（R06） | 第 2 輪單席 failed、第 4 輪恢復 | 只驗證恢復參與：後續輪附缺席摘要；第 4 輪出席即表決權保留、其票計入表決；缺席輪次於結論揭露；三輪全缺席觸發 paused_error（缺席標籤本身見 #9） |
| 18 | Markdown 重建（R08） | 刪除／竄改 transcript.md | 由 JSON 重建且雜湊一致；JSON 永遠為準 |
| 19 | 狀態矩陣（R09） | 逐格嘗試非法轉換 | 全部被拒；合法轉換全通 |
| 20 | 估算對照（R10） | 跑完一場 Mock 會議 | 產出逐席逐輪預估表與預估 vs 實際對照表 |
| 21 | 超支入帳（S01） | Mock 實付大於預留且突破總上限 | 費用如實入帳、over_budget=true、後續呼叫全鎖、該輪後 paused_budget；入帳不被驗證層擋下 |
| 22 | 逐次出站遮密（S02） | 第 2 輪 Mock 發言夾帶變形密碼與統編 | 出站閘門命中並遮罩、金鑰級命中直接阻擋稟報；attempt 記 outbound_sha256 |
| 23 | 降格結案（S04） | 降格情境明定：單席第 1–3 輪全缺席（或任一席缺席且 Rice 於結束前核准降格）、存活席位 ≥ 2 | 產出 completed_degraded 結論並標註降格與缺席席位；未獲 Rice 核准時停在 paused_error 不產結論；兩席同輪失敗不適用降格（自動 paused_error，§9.7） |
| 24 | 核准失效轉換（S05） | running 中變更 prompt 版本 | 合法退回 awaiting_approval；原 approval 封存於 approval_history；狀態機不報錯 |
| 25 | 唯一與非負（S03） | 注入重複 seat、重複 request_id、負數 tokens、空白 vote | 全部被 Schema／業務層拒絕，無一寫入 |

二十五項全過，才進入 L2 供應商 API 測試（另需 Rice 逐次核准）；L2 通過且 Rice 驗收，才開放 L3。

## 13. 費用估算依據

| 供應商 | 依據 | 牌價（查閱 2026-12-23） |
|---|---|---|
| Meta（Muse Wonder） | [dev.meta.ai 模型文件](https://dev.meta.ai/docs/muse-wonder) | 輸入 US$4／M tokens、快取輸入 $0.20／M、輸出 $20／M |
| OpenAI | [OpenAI API Pricing](https://openai.com/api/pricing/) | 建置選型時入設定檔並註日期 |
| Google | [Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing) | 建置選型時入設定檔並註日期（付費層） |

單場粗估：輸入約 150k tokens／方、輸出約 10k／方，三方合計約 US$2–4／場（Rolling Summary 上線後可望低於此估算）。試跑總額度建議 US$20，逐期經 Rice 核准。

## 13.2 v1.8 → v1.9 修改紀錄（Rice 指示重審＋封版補充）

v1.8 已雙 Pass（ChatGPT HQ-REV-010＋Gemini 第八輪）。Rice 指示重審，本版僅新增一節：§11.5「Mock 契約鎖定」補充條款（Gemini 提出 Contract Drift、ChatGPT 同意並限定四項：資料格式、異常處理、重試機制、契約差異登記）。其餘條文與 v1.8 完全相同；E01–E04 維持結案、不重審。

## 13.3 v1.7 → v1.8 修改紀錄（HQ-REV-009，僅 E02）

E01、E03 經 HQ-REV-009 確認結案、E04 維持結案，本版僅校正 E02 兩處：
1. 未知費用欄位名統一為既有的 `unknown_usd`（原 §11.1 第 11 條誤寫 unknown_cost_usd）。
2. 費用欄位必填規則改依 attempt 五態分級表（reserved 時實際值可為 null、預留必填；succeeded 必填；failed_unbilled 費用為 0；unknown_billing 可為 null 但 unknown_usd 必填並凍結；settled 費用必填、用量不得捏造）——原規則只允許 unknown_billing 為 null，會誤拒 §7.5 的合法預留落盤。

## 13.4 v1.6 → v1.7 修改紀錄（HQ-REV-008，條文校正）

僅條文校正，不改架構、不增功能（依總管建議）：
| 編號 | 校正 |
|---|---|
| E01 | §9.4 逐次授權改三段驗證：核准來源雜湊比對／新增內容溯源（turn_id）／出站雜湊僅稽核；§9.3 明定呼叫前比對的是核准綁定四項各自雜湊，非整份 payload（原寫法會誤擋第 2–4 輪正常會議，總管指出正確） |
| E02 | §11.1 第 11 條改回 §8.2 既有四層欄位名（cap_per_call_usd 等），不新設日/月欄位；費用欄位明定 unknown_billing 時 null 合法且須記 unknown_cost_usd 並凍結 |
| E03 | §12 測試文字改寫：#9 只驗缺席標籤與禁止代言、#17 只驗恢復參與與表決權、#23 明定降格情境（單席 1–3 輪全缺席或缺席經 Rice 核准、存活 ≥ 2） |
| E04 | HQ-REV-008 已確認結案，本版未動 |

## 13.5 v1.5 → v1.6 修改紀錄（HQ-REV-007）

HQ-REV-007 指出兩類問題，皆已處理：
1. **真矛盾（採納）**：v1.5 §15 要複核者「寫入 conclusion.md」與 §11.2「md 不得手改」衝突 → 改為記錄寫入 meeting.json 的 manual_review 物件、由 render 輸出至 conclusion.md（§15 第 5 步）。
2. **審查基準落差（校正）**：總管稱 HQ-REV-006 的 E01–E03 原始要求與微臣交接轉述不同（其版本：逐次授權範圍、Schema 必填完整性、缺席/表決/降格一致性）。處置：三項實質要求**全數在 v1.6 明文化**——§9.4 逐次授權範圍檢查（未核准資料即使無敏感字串亦阻擋）、§11.1 第 11 條必填完整性、§7.4 測試對應澄清；同時建立**勘誤總表 ERRATA.md** 作為唯一驗收清單，後續複驗一律以總表逐項對照，避免轉述落差再發生。

## 14. v1.4 → v1.5 修改紀錄（HQ-REV-006，E01–E03）

| 編號 | 項目 | 修訂章節 |
|---|---|---|
| E01（P0） | 遮密執行者明定：Orchestrator 本機 redaction 模組、送出前執行、不依賴供應商端、三家同一規則、fail-closed | §9.4 |
| E02（P1） | 新增例外處置權責表：降格結案、核准失效、兩席失敗三種例外的判斷標準、決定者、留存方式 | §9.7（新） |
| E03（P1） | 人工複核記錄：L1 驗收以 conclusion.md 結尾複核欄位為準，無記錄不算驗收完成 | §15 第 5 步 |

註：HQ-REV-006 引用的行號與章節編號（§4.3 等）與 v1.4 原文結構不完全對應（該複驗似以另一編排比對）；微臣以其實質意見為準逐項修訂，章節對照以本表為據。

## 14C. v1.3 → v1.4 修改紀錄（HQ-REV-005，S01–S05）

| 編號 | 項目 | 修訂章節 |
|---|---|---|
| S01（P0） | 預算不變量拆分：呼叫前閘門 vs 事後入帳；over_budget 旗標與鎖死；供應商警報明文定位為非同步二級監控、非硬上限 | §11.1.2、§8.5、Schema budget.over_budget |
| S02（P0） | 新增出站閘門：每輪每次呼叫前逐次遮密＋outbound_sha256＋金鑰級命中阻擋；SHA-256 定位釐清為完整性雜湊非身分簽章（v1.x 信任邊界明文，簽章列 v2.0） | §9.4（新）、§9.3 |
| S03（P1） | Schema 補 tokens/金額 minimum 0；業務層補唯一性、非負性、表決嚴格性三條 | §11 Schema、§11.1.8–10 |
| S04（P1） | 結案型態分 completed／completed_degraded，降格規則與 §11.1.7、測試 #9/#17/#23 對齊 | §7.4、§11.1.7、Schema conclusion.outcome |
| S05（P1） | 狀態矩陣補核准失效邊（running/paused_* → awaiting_approval）＋approval 稽核封存；用詞統一 aborted | §7.6、§9.3 |
| 一致性 | §12 測試擴至 25 項（#21–#25 對應 S01–S05），§15 數量同步對齊 | §12、§15 |

## 14B. v1.2 → v1.3 修改紀錄（HQ-REV-003）

| 編號 | 項目 | 修訂章節 |
|---|---|---|
| R01（P0） | 實付超預留認列＋over_reserved 旗標＋輪後停會；SDK 內建重試全面關閉；供應商後台帳單上限第二道防線 | §8.4、§8.5 |
| R02（P0） | 核准清單綁定資料雜湊、模型、prompt 版本、預算雜湊；任一變更核准自動失效；呼叫前雜湊比對 | §9.3、§11 Schema approval 區塊、§11.1.5 |
| R03（P1） | write-ahead 落盤、未結 attempt 轉 unknown 不重送、冪等鍵以 call_id | §7.5 |
| R04（P1） | 跨欄位業務規則七條（帳本守恆、四層上限、turn 完整性、輪次順序、核准綁定、表決一致性、缺席門檻） | §11.1 |
| R05（P1） | 摘要改本地規則引擎抽取式生成、turn_id 來源追溯＋原文雜湊核對、費用歸屬定義 | §6 |
| R06（P1） | 缺席逐輪制、恢復附缺席摘要、表決資格與揭露、三輪全缺席停會門檻 | §7.4 |
| R07（P1） | 技術可用性（地區/型號、冪等、帳單上限、限流）併入 Blocking Gate | §9.5 |
| R08（P2） | JSON 唯一真實來源、Markdown 衍生视图與重建機制 | §11.2 |
| R09（P2） | 會議狀態轉換與續會完整矩陣、turn 轉換規則 | §7.6 |
| R10（P2） | 逐席逐輪（12 列）費用預估表＋會後預估 vs 實際對照 | §8.6 |
| — | 測試由 10 項擴至 20 項（#11–#20 對應 R01–R10） | §12 |

## 14A. v1.1 → v1.2 修改紀錄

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

1. 本版（v1.9）送 ChatGPT 與 Gemini 重審 → 各自判定 Pass／Revise／Reject。
2. Rice 最終核准 v1.9（或其修訂版）。
3. 執行 Blocking Gate 政策查核（§9.1）。
4. Gate 通過後才得開發；開發完成跑 §12 二十五項測試（L1）。（§12 與本節數量已對齊：共 25 項。）
5. **人工複核記錄（E03 修復，v1.6 依 HQ-REV-007 校正）**：L1 驗收以 **conclusion.md 結尾的複核欄位為驗收錨點**，但記錄本身**寫入 meeting.json 的 `manual_review` 物件**（reviewer、reviewed_at、scope 測試編號陣列、result、notes），再由 render 程式輸出至 conclusion.md 末尾——符合 §11.2「md 一律由 JSON 生成、不得手改」。嚴禁用手改 md 填寫。每場 Mock 驗收會議結束由複核者（Rice 或其指定者）透過 CLI 指令寫入 manual_review；meeting.json 無 manual_review 或 result 非 pass，該場不算驗收完成。記錄隨會議目錄保存並同步進 GitHub repo。
5. L2、L3 各自另經 Rice 核准。
