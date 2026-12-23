#!/usr/bin/env python3
"""Round-2 Gemini review of spec v1.2: verify the 5 prior findings are fixed,
check for new issues, and demand an explicit Pass/Revise/Reject verdict.
Usage: gemini_spec_review_round3.py <model> <spec.md> <out.md>
"""
import json, pathlib, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "generativelanguage.googleapis.com"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

PROMPT = """你是資深系統架構與資安審查員，這是第四輪互審。先前你對 v1.3 判定 Pass，其後 ChatGPT 提出 S01–S05 並經你專項複審 HQ-REV-005 確認 REVISE（預算帳本不變量矛盾、逐次遮密與核准身分、Schema 驗證缺口、降格結案矛盾、狀態機核准失效邊，及 §12/§15 數量一致性）。v1.4 已整合修訂，規格全文隨附，請以原文為準複驗。
(1) P1 上下文膨脹未規範；(2) P0 資料政策查核前置矛盾（Blocking Gate）；(3) P2 重試預算重複計算；
(4) P1 缺席狀態傳遞缺口；(5) P2 缺提示詞注入測試。
v1.2 已整合修訂（另含 ChatGPT 補充：輪次定義、JSON Schema、多層硬預算、金鑰抽象）。

請逐項明確判定：
A. S01–S05 各自：已修復 / 部分修復 / 未修復，附規格章節證據。
B. v1.2 是否產生新的安全或架構問題（有的話給嚴重度 P0-P2、章節、證據、修法）。
C. 是否仍有未解決的 P0、P1 問題。
D. 最終結果只能三選一：Pass / Revise / Reject，並給一句理由。
不要臆測未寫明的實作；文件沒寫到的標「未規範」。規格全文如下：\n\n"""

def main():
    model, spec_path, out_path = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    body = {"contents": [{"parts": [{"text": PROMPT + spec_path.read_text()}]}],
            "generationConfig": {"maxOutputTokens": 8192}}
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
