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

PROMPT = """你是資深系統架構與資安審查員，這是第五輪複驗。先前你對 v1.4 判定 Pass，其後 ChatGPT 差異複驗 HQ-REV-006 判定 REVISE，列勘誤 E01（遮密執行者未明定，P0）、E02（降格與核准失效的標準/負責者/留存未集中明定，P1）、E03（人工複核記錄與驗收錨點未定，P1）。v1.5 已修訂：§9.4 明定遮密執行者為 Orchestrator 本機模組、新增 §9.7 例外處置權責表、§15 增人工複核記錄。規格全文隨附，請以原文為準複驗。
(1) P1 上下文膨脹未規範；(2) P0 資料政策查核前置矛盾（Blocking Gate）；(3) P2 重試預算重複計算；
(4) P1 缺席狀態傳遞缺口；(5) P2 缺提示詞注入測試。
v1.2 已整合修訂（另含 ChatGPT 補充：輪次定義、JSON Schema、多層硬預算、金鑰抽象）。

請逐項明確判定：
A. E01–E03 各自：已修復 / 部分修復 / 未修復，附規格章節證據。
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
