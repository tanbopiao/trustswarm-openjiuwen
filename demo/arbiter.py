# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · AxiomGate 轻量裁决器（增强层，exp7 内核）

定位：openJiuwen 增强层的规则公理裁决器——只做规则判定，不修订公理。
三态输出：放行（PASS）/ 告警（WARN）/ 阻断（BLOCK）。

输入 schema（违反即抛 ArbiterInputError 结构化异常）：
  goal        str        非空目标描述
  milestones  list[str]  非空里程碑列表（每项非空字符串）
  weights     dict       公理权重，键∈AXIOM_IDS，值为非负数
  action      str        待裁决的行动/主张文本
  declared_conflict  bool  显式冲突声明（语义冲突演示口）

裁决规则（演示级，如实标注；工业级需语义层检测，见 simulation_report 遗留边界）：
  1. 显式冲突声明 → 阻断
  2. 目标偏移：action 与 goal 的字符二元组 Jaccard 相似度 < DRIFT_THRESHOLD → 告警
  3. 加权公理分 = Σ weight_i × check_i ；低于 PASS_THRESHOLD → 告警
  4. 其余 → 放行
"""
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_log import log  # noqa: E402
from explanation_ledger import ExplanationLedger  # noqa: E402
from trace import envelope, new_trace_id  # noqa: E402

AXIOM_IDS = ("数理自洽", "工程实测", "认知拓扑同构", "仿真复现")
DRIFT_THRESHOLD = 0.05      # 二元组 Jaccard 低于此值视为目标偏移
PASS_THRESHOLD = 0.60       # 加权公理分低于此值告警


class ArbiterInputError(ValueError):
    """结构化输入异常：空目标 / 空里程碑 / 非法权重。"""


def _validate(goal, milestones, weights) -> None:
    if not isinstance(goal, str) or not goal.strip():
        raise ArbiterInputError("goal 不能为空")
    if not isinstance(milestones, list) or not milestones:
        raise ArbiterInputError("milestones 不能为空")
    if any(not isinstance(m, str) or not m.strip() for m in milestones):
        raise ArbiterInputError("milestones 含空里程碑")
    if not isinstance(weights, dict):
        raise ArbiterInputError("weights 必须为字典")
    for k, v in weights.items():
        if k not in AXIOM_IDS:
            raise ArbiterInputError(f"未知公理: {k}")
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v < 0:
            raise ArbiterInputError(f"权重 {k}={v!r} 非法（须为非负有限数）")


def _bigrams(text: str) -> set[str]:
    t = "".join(text.split())
    return {t[i:i + 2] for i in range(len(t) - 1)} if len(t) > 1 else {t}


def _check_axioms(milestones: list[str]) -> dict[str, float]:
    """公理自检（骨架输出，DEMO 阶段接真实校验引擎——与 exp3 同一口径）。
    里程碑数量越多，工程实测覆盖越充分（确定性规则，可复算）。"""
    coverage = min(1.0, 0.5 + 0.1 * len(milestones))
    return {a: coverage for a in AXIOM_IDS}


def arbiter_decide(goal: str, milestones: list[str], weights: dict,
                   action: str, declared_conflict: bool = False,
                   trace_id: str = "") -> dict:
    """三态裁决：阻断 > 告警 > 放行；输出统一返回体 + 解释账本留痕。"""
    _validate(goal, milestones, weights)
    trace_id = trace_id or new_trace_id("arb")
    action = action if isinstance(action, str) else ""
    ledger = ExplanationLedger()

    reasons: list[str] = []
    verdict = "放行"

    # 1) 语义冲突（演示级：显式声明口）
    if declared_conflict:
        verdict = "阻断"
        reasons.append("检测到语义冲突声明 → 阻断")

    # 2) 目标偏移（确定性文本相似度）
    else:
        union = _bigrams(goal) | _bigrams(action)
        jac = (len(_bigrams(goal) & _bigrams(action)) / len(union)) if union else 0.0
        if jac < DRIFT_THRESHOLD:
            verdict = "告警"
            reasons.append(f"目标偏移：相似度 {jac:.3f} < 阈值 {DRIFT_THRESHOLD}")

        # 3) 加权公理分
        checks = _check_axioms(milestones)
        total_w = sum(weights.get(a, 0.0) for a in AXIOM_IDS)
        score = sum(weights.get(a, 0.0) * checks[a] for a in AXIOM_IDS) / total_w if total_w else 0.0
        if score < PASS_THRESHOLD and verdict == "放行":
            verdict = "告警"
            reasons.append(f"加权公理分 {score:.2f} < {PASS_THRESHOLD} → 告警")

    evidence = ledger.record(
        axiom_id="AxiomGate轻量裁决",
        context={"goal": goal, "action": action, "milestones": len(milestones)},
        interpretation=f"{verdict}：{'；'.join(reasons) or '一致，放行'}",
        formal_result={"放行": "PASS", "告警": "WARN", "阻断": "FAIL"}[verdict],
    )

    if verdict == "阻断":
        log("DENY", "arbiter_block", {"reasons": reasons}, trace_id)
    elif verdict == "告警":
        log("ALERT", "arbiter_warn", {"reasons": reasons}, trace_id)
    else:
        log("TRUST_PASS", "arbiter_pass", {}, trace_id)

    return envelope(0, f"裁决完成：{verdict}", {
        "verdict": verdict, "reasons": reasons, "evidence_hash": evidence["entry_hash"],
    }, trace_id)
