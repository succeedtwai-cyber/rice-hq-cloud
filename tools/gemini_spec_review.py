#!/usr/bin/env python3
"""Send the Rice HQ Cloud spec to Gemini for independent tech/security review.
Uses the registered custom.gemini credential via dynamic_credentials helper.
Usage: gemini_spec_review.py <model> <spec.md> <out.md>
"""
import json, pathlib, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "generativelanguage.googleapis.com"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

PROMPT = """你是資深系統架構與資安審查員。審查以下「三方 AI 協作會議室」規格文件（v1.1）。
背景：使用者 Rice 的約法三章——安全優先於效率、隱私優先於便利、授權優先於自主判斷、最小權限；
AI 不得自動執行外部動作（部署/寄信/改資料庫/GitHub 合併皆禁止）；資料送第三方 API 前須遮密並經人工核准；
密碼/權杖/金鑰不得進聊天、版控或 log。
只回報：1) 架構與協定設計缺陷 2) 資安與資料外洩風險 3) 成本控制漏洞 4) 失敗處理與狀態一致性 5) 測試計畫缺口。
每項給嚴重度（P0-P2）、規格章節、證據、具體修法。最後給總評：approve / revise / reject 與一句理由。
不要臆測未寫明的實作；文件沒寫到的標「未規範」並指出風險。全文如下：\n\n"""

def main():
    model, spec_path, out_path = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    body = {"contents": [{"parts": [{"text": PROMPT + spec_path.read_text()}]}]}
    req = urllib.request.Request(
        f"https://{HOST}/v1beta/models/{model}:generateContent",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    add_surrogate_to_request(req, "custom.gemini", allowed_hosts=[HOST])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=300) as r:
            d = read_json_response(r)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode(errors="ignore")[:2000]); raise SystemExit(1)
    text = d["candidates"][0]["content"]["parts"][0]["text"]
    out_path.write_text(text)
    print(text[:8000])

if __name__ == "__main__":
    main()
