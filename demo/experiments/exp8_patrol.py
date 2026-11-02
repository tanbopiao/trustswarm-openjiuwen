# -*- coding: utf-8 -*-
"""exp8 自主巡检脉冲：扫描账本、老化分标记、防抖、归档建议"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patrol import Patrol
now = time.time()
mems = [
    {"memory_id": "m1", "trust_level": "verified", "created_ts": now, "reference_count": 3},
    {"memory_id": "m2", "trust_level": "verified", "created_ts": now - 200*86400, "reference_count": 1},
    {"memory_id": "m3", "trust_level": "observed", "created_ts": now - 400*86400, "reference_count": 0},
]
p = Patrol()
r1 = p.scan(mems, now)
r2 = p.scan(mems, now + 60)   # 防抖重扫
print("[exp8] 首次巡检建议:", [s["memory_id"] for s in r1["new_suggestions"]])
print("[exp8] 老化分公式:", r1["aging_score_formula"])
print("[exp8] 防抖重扫:", r2)
assert r1["new_suggestions"], "应有老化记忆标记"
assert r2["debounced"] is True, "短时间重复扫描应防抖"
print("[exp8] PASS ✅ 巡检 + 防抖 + 归档建议")
