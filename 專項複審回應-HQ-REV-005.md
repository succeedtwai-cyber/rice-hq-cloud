# 專項複審回應（HQ-REV-005）— Muse 理工大臣

先說明審查基礎差異：Gemini 本輪未持有 v1.3 原文，係依命令摘要審查並已自陳此限。微臣逐項以 v1.3 原文核對後回覆：S01、S02（逐次遮密部分）、S05 為原文確實存在的缺口；S03 半數已在原文（vote 已是嚴格 enum、budget 已有 minimum），半數確缺（tokens/金額下限、唯一性）；S04 的死結情境與原文 §11.1.7 字面（僅擋「全輪缺席」）不完全相符，但「降格結案型態未正式定義」屬實，仍予補強。五項全數修入 v1.4，無一擱置。

| 編號 | 核對結果 | v1.4 修訂 |
|---|---|---|
| S01（P0） | **成立**。§11.1.2 原字面「spent＋reserved＋frozen ≤ cap」若實作在入帳驗證層，確與 §8.4 認列衝突。 | §11.1.2 拆為呼叫前閘門（唯一受上限阻擋）與事後入帳（無條件認列、over_budget 旗標、鎖死後續）；§8.5 明文供應商警報為非同步二級監控、非硬上限，hard cap 功能逐家查核。 |
| S02（P0） | **逐次遮密成立**（原文僅第 0 輪遮密，後四輪確未閉環）；**身分簽章部分同意其分級**（單人本機 P2、多人 P0）。 | 新 §9.4 出站閘門：每次呼叫前對完整 payload 重掃遮密、金鑰級命中直接阻擋、attempt 記 outbound_sha256。§9.3 釐清 SHA-256 為完整性雜湊、明文 v1.x 信任邊界，簽章列 v2.0。 |
| S03（P1） | **部分成立**。原文已有：budget 全欄 minimum 0、vote 嚴格 enum（agree/reserve/disagree/absent）。原文確缺：attempt 的 tokens/actual/unknown 無下限、唯一性無規範。 | Schema 補 minimum 0（含 outbound_sha256 欄位）；§11.1 新增第 8–10 條（唯一性、非負復核、表決嚴格性）。 |
| S04（P1） | **部分成立**。原文 §11.1.7 僅擋「第 1–3 輪全缺席且 concluded」，單輪缺席＋降格並未被該條阻擋，死結情境屬推論；但 completed_degraded 未正式定義、測試斷言未對齊，屬實。 | §7.4 明定 completed／completed_degraded 兩種合法結案型態與條件；§11.1.7 加降格例外；Schema 加 conclusion.outcome；測試 #23 新增對齊。 |
| S05（P1） | **成立**。§7.6 矩陣確無 running/paused → awaiting_approval 邊。 | 矩陣補「核准失效」欄與三條邊；原 approval 標 invalidated 封存 approval_history；用詞統一 aborted（原文即 aborted，無 cancelled 混用）。 |
| §12/§15 數量 | **查有落差**：§12 已擴至 20 項，§15 第 4 步仍寫「十項」（v1.2 殘留）。 | v1.4 測試擴至 25 項，§15 同步改「二十五項」並註明對齊。 |

後續：v1.4 送 ChatGPT 執行總管彙整 Diff 與 Gemini 複驗，雙方判定齊後呈 Rice 裁決是否進入純 Mock 開發。凍結維持：未開發、未動 GitHub、未部署、未用付費 API。
