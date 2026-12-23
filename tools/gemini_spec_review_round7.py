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
prompt = f"""你是 Rice HQ Cloud 專案的 Gemini 架構審查者，這是第七輪複驗（v1.7）。

先前你對 v1.6 判定 Pass。其後 ChatGPT 複驗 HQ-REV-008：E04 結案；E01–E03 條文校正——E01 原 §9.4 拿整份 payload 雜湊比核准雜湊會誤擋第 2–4 輪（改三段驗證：來源雜湊／新增內容溯源／出站雜湊僅稽核，§9.3 併同釐清）；E02 §11.1.11 新欄位名與 §8.2 既有四欄不一致且費用必填與未知費用衝突（改回既有欄位名＋unknown_billing 時 null 合法條件）；E03 測試 #9/#17/#23 驗收文字改寫分工。v1.7 已校正（僅條文，不改架構），ERRATA 總表已更新（隨附）。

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
