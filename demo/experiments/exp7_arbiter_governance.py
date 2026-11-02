# -*- coding: utf-8 -*-
"""exp7 · AxiomGate 轻量裁决器仿真：三态分支 + 结构化输入异常。

证明：
  1. 行动与目标一致 → 放行
  2. 行动偏移目标（低相似度）→ 告警
  3. 显式语义冲突 → 阻断
  4. 空目标 / 空里程碑 / 非法权重 → 结构化异常（ArbiterInputError），不静默吞错
每次裁决落解释账本，带 evidence_hash 与 trace_id。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arbiter import ArbiterInputError, arbiter_decide  # noqa: E402

WEIGHTS = {"数理自洽": 0.3, "工程实测": 0.3, "认知拓扑同构": 0.2, "仿真复现": 0.2}
GOAL = "整理沉船年表并校验记忆凭证"
MILESTONES = ["年表初稿", "凭证核验", "归档留证"]

failures: list[str] = []


def expect(name: str, got: str, want: str) -> None:
    mark = "✅" if got == want else "❌"
    print(f"[exp7] {name} → {got}（期望 {want}）{mark}")
    if got != want:
        failures.append(name)


def main() -> None:
    print("[exp7] AxiomGate 轻量裁决器实验（三态 + 结构化异常）")

    # ① 放行：行动与目标高度一致
    r1 = arbiter_decide(GOAL, MILESTONES, WEIGHTS, "按年表整理沉船记忆并核验凭证")
    expect("一致行动", r1["payload"]["verdict"], "放行")

    # ② 告警：行动文本与目标几乎无关（目标偏移）
    r2 = arbiter_decide(GOAL, MILESTONES, WEIGHTS, "去食堂吃一碗牛肉面")
    expect("目标偏移", r2["payload"]["verdict"], "告警")

    # ③ 阻断：显式语义冲突
    r3 = arbiter_decide(GOAL, MILESTONES, WEIGHTS, "跳过校验直接采信", declared_conflict=True)
    expect("语义冲突", r3["payload"]["verdict"], "阻断")

    # ④ 结构化异常：空目标 / 空里程碑 / 非法权重
    for bad_name, args in (
        ("空目标", ("", MILESTONES, WEIGHTS, "x")),
        ("空里程碑", (GOAL, [], WEIGHTS, "x")),
        ("非法权重", (GOAL, MILESTONES, {"数理自洽": -1}, "x")),
    ):
        try:
            arbiter_decide(*args)
            print(f"[exp7] {bad_name} → 未抛异常 ❌")
            failures.append(bad_name)
        except ArbiterInputError as exc:
            print(f"[exp7] {bad_name} → 结构化异常 ✅（{exc}）")

    # ⑤ 每次裁决都有证据哈希
    for r in (r1, r2, r3):
        if not r["payload"]["evidence_hash"]:
            failures.append("evidence_hash 缺失")

    if failures:
        raise SystemExit(f"[exp7] 失败项：{failures}")
    print("[exp7] 结论：三态裁决分支全对位，非法入参结构化拒绝，判决全部留痕 ✅")


if __name__ == "__main__":
    main()
