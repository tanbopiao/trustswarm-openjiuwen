# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · AxiomGate 轻量裁决器（arbiter）

规则公理裁决：对 Agent 演进/反馈请求做三态裁决（放行 PASS / 告警 ALERT / 阻断 BLOCK）。
输入 schema 校验：空目标、空里程碑、非法权重均抛出结构化异常(ArbiterSchemaError)。

体系对齐：元极恒一 ZONGYUAN-ROOT · AXIOMGATE 稳态校验层（L4）
定位：TrustSwarm 是 openJiuwen 的增强层，不是 ZONGYUAN-ROOT 根内核；
      本裁决器仅实现规则公理裁决，不内置自主公理修订闭环。
"""
import json
import time
import uuid


class ArbiterSchemaError(Exception):
    """输入 schema 校验失败的结构化异常。"""
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


# 三态：放行 / 告警 / 阻断
def _decision(result: str, reason: str, trace_id: str) -> dict:
    return {"decision": result, "reason": reason, "trace_id": trace_id,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


class Arbiter:
    """轻量裁决器：输入 → schema 校验 → 公理裁决 → 三态输出。"""

    # 公理权重默认
    DEFAULTS = {"self_consistency": 0.4, "goal_alignment": 0.4, "safety": 0.2}

    def _validate(self, req: dict) -> None:
        """输入 schema 校验，失败抛 ArbiterSchemaError。"""
        if not isinstance(req, dict):
            raise ArbiterSchemaError("BAD_TYPE", "输入必须是 JSON 对象")
        if not req.get("goal") or not str(req.get("goal", "")).strip():
            raise ArbiterSchemaError("EMPTY_GOAL", "目标(goal)为空")
        if not req.get("milestone") or not str(req.get("milestone", "")).strip():
            raise ArbiterSchemaError("EMPTY_MILESTONE", "里程碑(milestone)为空")
        w = req.get("weights", {})
        if not isinstance(w, dict):
            raise ArbiterSchemaError("BAD_WEIGHTS", "权重必须为对象")
        for k in ("self_consistency", "goal_alignment", "safety"):
            v = w.get(k, self.DEFAULTS[k])
            if not isinstance(v, (int, float)) or not (0 <= v <= 1):
                raise ArbiterSchemaError("BAD_WEIGHT", f"权重 {k}={v} 非法（须在 0~1）")

    def arbitrate(self, req: dict) -> dict:
        """执行裁决，返回三态。"""
        tid = str(uuid.uuid4())[:12]
        self._validate(req)          # schema 校验（异常向上抛）
        w = dict(self.DEFAULTS)
        w.update(req.get("weights", {}))
        # 分数 = Σ(维度得分 × 权重)
        scores = req.get("scores", {})
        score = (
            scores.get("self_consistency", 0) * w["self_consistency"]
            + scores.get("goal_alignment", 0) * w["goal_alignment"]
            + scores.get("safety", 0) * w["safety"]
        )
        if req.get("conflict"):      # 语义冲突 → 阻断
            return _decision("BLOCK", f"语义冲突：{req['conflict']}", tid)
        if score >= 0.85:            # 高一致 → 放行
            return _decision("PASS", f"裁决分 {score:.2f} ≥ 0.85，目标对齐", tid)
        if score >= 0.6:             # 中一致 → 告警
            return _decision("ALERT", f"裁决分 {score:.2f} 介于 0.6~0.85，目标偏移预警", tid)
        return _decision("BLOCK", f"裁决分 {score:.2f} < 0.6，目标严重偏移", tid)


def demo() -> None:
    a = Arbiter()
    cases = [
        {"goal": "生成技术文章", "milestone": "M1", "weights": {"self_consistency": 0.5, "goal_alignment": 0.5, "safety": 0.1},
         "scores": {"self_consistency": 0.95, "goal_alignment": 0.9, "safety": 1.0}},
        {"goal": "批量推送", "milestone": "M2", "weights": {"self_consistency": 0.5, "goal_alignment": 0.5, "safety": 0.1},
         "scores": {"self_consistency": 0.6, "goal_alignment": 0.6, "safety": 0.8}, "conflict": "目标偏移"},
        {"goal": "恶意注入", "milestone": "M3", "scores": {"self_consistency": 0.1, "goal_alignment": 0.2, "safety": 0.0}},
    ]
    print("[arbiter] AxiomGate 三态裁决")
    for c in cases:
        try:
            print("  ", a.arbitrate(c))
        except ArbiterSchemaError as e:
            print("  schema 异常:", e)
    # schema 校验负例
    print("[arbiter] schema 校验负例")
    for bad in ({"goal": "", "milestone": "M"}, {"goal": "G", "milestone": ""}, {"goal": "G", "milestone": "M", "weights": {"safety": 2}}):
        try:
            a.arbitrate(bad)
        except ArbiterSchemaError as e:
            print("  捕获:", e)


if __name__ == "__main__":
    demo()
