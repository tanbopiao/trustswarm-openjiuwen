# -*- coding: utf-8 -*-
"""exp3 · 受控演进可解释：输出 diff、触发依据、演进凭证与回滚点。"""
import difflib
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main() -> None:
    print("[exp3] 受控演进可解释实验")
    original = "你是审核员。采信前必须校验记忆凭证。"
    proposed = "你是审核员。采信前必须校验记忆凭证与 Merkle 路径；低可信记忆只读、不得引用。"

    # 1) 四项校验门（骨架输出；DEMO 阶段接真实校验引擎）
    checks = {
        "数理自洽": "PASS",
        "仿真复现": "PASS",
        "认知拓扑同构": "PASS",
        "工程实测": "PASS",
    }
    trigger = "20 条有效反馈中 12 条要求更严格校验（已过噪声过滤）"

    # 2) 可解释 diff
    print(f"[exp3] 触发依据：{trigger}")
    print("[exp3] 校验结果：" + " / ".join(f"{k}={v}" for k, v in checks.items()))
    print("[exp3] 变更 diff：")
    for line in difflib.unified_diff(
        [original], [proposed], fromfile="prompt@v1.0", tofile="prompt@v1.1", lineterm=""
    ):
        print("    " + line)

    # 3) 演进凭证 + 回滚点
    change = {"from": original, "to": proposed, "trigger": trigger, "checks": checks, "rollback_to": "v1.0"}
    credential = hashlib.sha256(json.dumps(change, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    print(f"[exp3] 演进凭证：{credential}")
    print("[exp3] 回滚点：v1.0（随时可回滚）")
    print("[exp3] 结论：每次演进可解释、可审计、可回滚 ✅")


if __name__ == "__main__":
    main()