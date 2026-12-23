import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "generativelanguage.googleapis.com"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

def call_gemini(model, prompt):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 8192}}
    req = urllib.request.Request(
        f"https://{HOST}/v1beta/models/{model}:generateContent",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    add_surrogate_to_request(req, "custom.gemini", allowed_hosts=[HOST])
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=300) as r:
        d = read_json_response(r)
    return d["candidates"][0]["content"]["parts"][0]["text"]
spec = open(sys.argv[2], encoding="utf-8").read()
errata = open("/home/hatch/workspace/rice-hq-cloud/ERRATA.md", encoding="utf-8").read()
prompt = f"""你是 Rice HQ Cloud 專案的 Gemini 架構審查者，這是第八輪確認（v1.8，僅 E02）。

先前你對 v1.7 判定 Pass。其後 ChatGPT 複驗 HQ-REV-009：E01、E03 結案、E04 維持結案，僅剩 E02 兩處——(1) §11.1.11 誤寫 unknown_cost_usd，與 §8.3/§11 既有 unknown_usd 不一致；(2) 費用必填規則只允許 unknown_billing 為 null，會誤拒 §7.5 的 reserved 預留落盤。v1.8 僅校正 E02：欄位名統一 unknown_usd，費用規則改 attempt 五態分級表（reserved/succeeded/failed_unbilled/unknown_billing/settled）。ERRATA 總表已更新（隨附）。本輪只需確認 E02，其餘已結案勿重審。

請以規格原文與 ERRATA 總表為準複驗，輸出繁體中文 Markdown：
1. E01–E04（見總表 E 區）逐項：已修復/未修復，引用原文依據
2. 新發現的安全或架構問題（無則明說無）
3. 最終判定：Pass / Revise / Reject，及未解決的 P0/P1 清單

=== 規格 v1.6 全文 ===
{spec}

=== ERRATA 勘誤總表 ===
{errata}
"""
out = call_gemini(sys.argv[1], prompt)
open(sys.argv[3], "w", encoding="utf-8").write(out)
print(out[:300])
