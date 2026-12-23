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
prompt = f"""你是 Rice HQ Cloud 專案的 Gemini 架構審查者，這是第六輪複驗（v1.6）。

先前你對 v1.5 判定 Pass。其後 ChatGPT 複驗 HQ-REV-007 判定 REVISE，兩點：(1) 真矛盾——v1.5 §15 要複核者寫入 conclusion.md，與 §11.2「md 不得手改」衝突；(2) 審查基準落差——總管稱 HQ-REV-006 的 E01–E03 原始要求（逐次授權範圍、Schema 必填完整性、缺席/表決/降格一致性）與 Muse 交接轉述不同。v1.6 處置：§15 改為複核記錄寫入 meeting.json 的 manual_review 物件再 render 至 conclusion.md；§9.4 增逐次授權範圍檢查；§11.1 增第 11 條必填完整性；§7.4 增測試對應澄清；並建立勘誤總表 ERRATA.md 作為唯一驗收清單（隨附）。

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
