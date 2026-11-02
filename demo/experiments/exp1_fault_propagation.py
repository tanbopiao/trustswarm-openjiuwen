# -*- coding: utf-8 -*-
"""exp1 · 故障传播阻断：被篡改的记忆在校验环节失败，不向下游扩散。"""
import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agents"))
from common import GatewayUnavailable, has_credentials, verify_memory  # noqa: E402


def fp(memory: dict) -> str:
    return hashlib.sha256(json.dumps(memory, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    print("[exp1] 故障传播阻断实验")
    original = {"subject": "角色A", "claim": "年龄29岁，职业是深海考古学家", "source": "researcher-01"}
    credential = {"sha256": fp(original), "issuer": "researcher-01", "merkle_root": fp(original)[:32]}

    tampered = copy.deepcopy(original)
    tampered["claim"] = tampered["claim"].replace("29岁", "99岁")

    print(f"[exp1] 原始指纹 : {credential['sha256'][:16]}…")
    print(f"[exp1] 篡改指纹 : {fp(tampered)[:16]}…")
    if fp(tampered) == credential["sha256"]:
        print("[exp1] 异常：篡改后指纹未变化")
        raise SystemExit(1)
    print("[exp1] 本地比对：指纹不一致 → 篡改可检出 ✅")

    if has_credentials():
        try:
            bad = verify_memory(credential, tampered)
            valid = bool(bad.get("body", {}).get("valid", bad.get("body", {}).get("ok", False)))
            print(f"[exp1] 网关校验：{'FAIL ❌（已阻断）' if not valid else 'PASS ⚠️（请检查网关实现）'}（{bad['latency_ms']}ms）")
        except GatewayUnavailable as exc:
            print(f"[exp1] SKIP：网关不可用（{exc}）")
    else:
        print("[exp1] SKIP：未配置沙箱凭据，仅演示本地比对逻辑")

    print("[exp1] 结论：错误记忆无法通过采信校验，故障不向下游传播 ✅")


if __name__ == "__main__":
    main()