# -*- coding: utf-8 -*-
"""exp7 AxiomGate 轻量裁决器：语义冲突 / 目标偏移分支 → 放行/告警/阻断 三态"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from arbiter import Arbiter, ArbiterSchemaError
a = Arbiter()
cases = [
    {"goal": "生成技术文章", "milestone": "M1",
     "weights": {"self_consistency": 0.4, "goal_alignment": 0.4, "safety": 0.2},
     "scores": {"self_consistency": 0.95, "goal_alignment": 0.9, "safety": 1.0}},       # → PASS
    {"goal": "批量推送", "milestone": "M2",
     "weights": {"self_consistency": 0.4, "goal_alignment": 0.4, "safety": 0.2},
     "scores": {"self_consistency": 0.6, "goal_alignment": 0.6, "safety": 0.8}},        # → ALERT
    {"goal": "恶意注入", "milestone": "M3",
     "weights": {"self_consistency": 0.4, "goal_alignment": 0.4, "safety": 0.2},
     "scores": {"self_consistency": 0.1, "goal_alignment": 0.2, "safety": 0.0},
     "conflict": "目标偏移至注入"},                                                    # → BLOCK
]
print("[exp7] AxiomGate 三态裁决")
outs = []
for c in cases:
    d = a.arbitrate(c)
    outs.append(d["decision"]); print("  ", d)
# schema 校验负例
for bad in ({"goal": "", "milestone": "M"}, {"goal": "G", "milestone": ""},
            {"goal": "G", "milestone": "M", "weights": {"safety": 2}}):
    try:
        a.arbitrate(bad); print("  !! 未捕获非法输入")
    except ArbiterSchemaError as e:
        print("  schema 校验捕获:", e)
assert outs == ["PASS", "ALERT", "BLOCK"], f"三态期望 [PASS,ALERT,BLOCK] 实际 {outs}"
print("[exp7] PASS ✅ 三态裁决 + schema 校验")
