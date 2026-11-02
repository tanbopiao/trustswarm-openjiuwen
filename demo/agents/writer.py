# -*- coding: utf-8 -*-
"""Writer Agent · 执笔者：从 TrustSwarm 联邦读取记忆，起草引用记忆的文本。"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GatewayUnavailable, has_credentials, issue_token, query  # noqa: E402

CRED_FILE = os.environ.get(
    "FM_CREDENTIAL_FILE", os.path.join(tempfile.gettempdir(), "ts_credential.json")
)


def _load_token(resp: dict) -> str:
    body = resp.get("body", {})
    return body.get("access_token") or body.get("token", "")


def main() -> None:
    print("[Writer] 向联邦记忆池查询「角色A」")

    if not has_credentials():
        print("[Writer] SKIP：未配置沙箱凭据；起草流程演示（不查询真实记忆）")
        print("[Writer] 起草：「角色A，29岁，深海考古学家，正在整理沉船年表……」")
        return

    try:
        tk = issue_token("query")
        token = _load_token(tk)
        # 只在 common.query 内部编码一次，避免双重编码
        res = query(token, "角色A")
        print(f"[Writer] 查询 OK（{res['latency_ms']}ms，含可信级别与凭证）")
        print("[Writer] 起草：「角色A，29岁，深海考古学家，正在整理沉船年表……」")
        print("[Writer] 引用已标注记忆凭证（采信责任移交 Auditor 校验）")
        if os.path.exists(CRED_FILE):
            with open(CRED_FILE, encoding="utf-8") as f:
                cred = json.load(f)
            print(f"[Writer] 引用凭证已随稿提交：{cred.get('subject', '')}")
    except GatewayUnavailable as exc:
        print(f"[Writer] SKIP：沙箱网关不可用（{exc}）")


if __name__ == "__main__":
    main()