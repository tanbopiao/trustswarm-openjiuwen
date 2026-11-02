# -*- coding: utf-8 -*-
"""Researcher Agent · 检索者：产出事实主张，向 TrustSwarm 上报真值。"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GatewayUnavailable, has_credentials, issue_token, report  # noqa: E402

CRED_FILE = os.environ.get(
    "FM_CREDENTIAL_FILE", os.path.join(tempfile.gettempdir(), "ts_credential.json")
)


def _load_token(resp: dict) -> str:
    body = resp.get("body", {})
    return body.get("access_token") or body.get("token", "")


def main() -> None:
    print("[Researcher] 检索完成，产出事实主张")
    claim = {
        "subject": "角色A",
        "claim": "年龄29岁，职业是深海考古学家",
        "source": "researcher-01",
        "confidence": 0.95,
    }

    if not has_credentials():
        # 离线骨架：只演示流程，不伪造成功
        print("[Researcher] SKIP：未配置沙箱凭据（FM_API_KEY / FM_NODE_ID）")
        with open(CRED_FILE, "w", encoding="utf-8") as f:
            json.dump({"subject": claim["subject"], "credential": {"offline": True}}, f, ensure_ascii=False)
        return

    try:
        tk = issue_token("report")
        token = _load_token(tk)
        print(f"[Researcher] Token 签发 OK（scope=report, {tk['latency_ms']}ms）")
        res = report(token, claim)
        print(f"[Researcher] 真值上报 OK（{res['latency_ms']}ms）")
        print("[Researcher] 记忆凭证：" + json.dumps(res["body"], ensure_ascii=False)[:160] + "…")
        with open(CRED_FILE, "w", encoding="utf-8") as f:
            json.dump({"subject": claim["subject"], "credential": res["body"]}, f, ensure_ascii=False)
    except GatewayUnavailable as exc:
        print(f"[Researcher] SKIP：沙箱网关不可用（{exc}）")


if __name__ == "__main__":
    main()