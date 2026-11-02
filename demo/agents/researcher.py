# -*- coding: utf-8 -*-
"""Researcher Agent · 检索者：产出事实主张，向 FedMemory 上报真值。"""
import json
import sys
import urllib.parse

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import issue_token, report  # noqa: E402


def main() -> None:
    print("[Researcher] 检索完成，产出事实主张")
    claim = {
        "subject": "角色A",
        "claim": "年龄29岁，职业是深海考古学家",
        "source": "researcher-01",
        "confidence": 0.95,
    }
    tk = issue_token("report")
    token = tk["body"].get("access_token") or tk["body"].get("token", "")
    print(f"[Researcher] Token 签发 OK（scope=report, {tk['latency_ms']}ms）")
    res = report(token, claim)
    print(f"[Researcher] 真值上报 OK（{res['latency_ms']}ms）")
    print("[Researcher] 记忆凭证：" + json.dumps(res["body"], ensure_ascii=False)[:160] + "…")
    # 凭证传递给下游（实际系统中经 FedMemory 联邦分发）
    with open("/tmp/fm_credential.json", "w") as f:
        json.dump({"subject": claim["subject"], "credential": res["body"]}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
