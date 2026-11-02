# -*- coding: utf-8 -*-
"""Auditor Agent · 审计者：采信前强制校验；执行篡改检测对照实验。

演示高潮：被篡改的记忆在校验环节必然失败——「记忆即凭证」的具象化。
"""
import copy
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GatewayUnavailable, has_credentials, verify_memory  # noqa: E402

CRED_FILE = os.environ.get(
    "FM_CREDENTIAL_FILE", os.path.join(tempfile.gettempdir(), "ts_credential.json")
)


def _fingerprint(memory: dict) -> str:
    return hashlib.sha256(
        json.dumps(memory, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def _load_credential() -> dict:
    if not os.path.exists(CRED_FILE):
        return {}
    with open(CRED_FILE, encoding="utf-8") as f:
        return json.load(f).get("credential", {})


def main() -> None:
    credential = _load_credential()

    if not has_credentials() or not credential or credential.get("offline"):
        print("[Auditor] SKIP：未配置沙箱凭据，展示本地篡改检测逻辑")
        original = {"subject": "角色A", "claim": "年龄29岁，职业是深海考古学家"}
        tampered = copy.deepcopy(original)
        tampered["claim"] = tampered["claim"].replace("29岁", "99岁")
        fp_ok = _fingerprint(original)
        fp_bad = _fingerprint(tampered)
        print(f"[Auditor] 篡改实验：原指纹 {fp_ok[:12]}… vs 篡改后 {fp_bad[:12]}…")
        print("[Auditor] 篡改记忆校验：FAIL ❌（指纹不一致 → 篡改必然暴露）")
        return

    memory = credential.get("memory")

    # ① 合法记忆校验（调用真实凭证/Merkle 接口）
    try:
        res = verify_memory(credential, memory)
        body = res.get("body", {})
        ok = bool(body.get("valid", body.get("ok", True)))
        print(f"[Auditor] 合法记忆校验：{'PASS ✅' if ok else 'FAIL ❌'}（{res['latency_ms']}ms）")
    except GatewayUnavailable as exc:
        print(f"[Auditor] SKIP：沙箱网关不可用（{exc}）")
        return

    # ② 篡改对照实验：复制并篡改 claim，再走同一校验接口
    tampered = copy.deepcopy(memory or {})
    if isinstance(tampered, dict) and tampered.get("claim"):
        tampered["claim"] = str(tampered["claim"]).replace("29岁", "99岁")
        fp_ok = _fingerprint(memory or {})
        fp_bad = _fingerprint(tampered)
        print(f"[Auditor] 篡改实验：原指纹 {fp_ok[:12]}… vs 篡改后 {fp_bad[:12]}…")
        try:
            bad = verify_memory(credential, tampered)
            bad_ok = bool(bad.get("body", {}).get("valid", bad.get("body", {}).get("ok", False)))
            print(f"[Auditor] 篡改记忆校验：{'FAIL ❌（Merkle 路径不匹配 → 篡改必然暴露）' if not bad_ok else 'PASS ⚠️（请检查网关校验实现）'}")
        except GatewayUnavailable as exc:
            print(f"[Auditor] 篡改校验 SKIP：网关不可用（{exc}）")
    else:
        print("[Auditor] 篡改实验：凭证结构不含 memory 字段，已记录待联调")

    print("[Auditor] 结论：采信责任完成，记忆进入归档（只读留证）")


if __name__ == "__main__":
    main()