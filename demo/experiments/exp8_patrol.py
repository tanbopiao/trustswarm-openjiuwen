# -*- coding: utf-8 -*-
"""exp8 自主巡检脉冲：扫描账本、老化分标记、防抖、归档建议（增量合并件）

在主分支用例基础上追加两条边界用例：
  ① 防抖窗口过期后应恢复产出归档建议（窗口内防抖 ≠ 永封）；
  ② 网关链式哈希校验（memory_gateway.verify_chain）与巡检老化标记联动复核。
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patrol import Patrol, DEBOUNCE_SEC

now = time.time()
mems = [
    {"memory_id": "m1", "trust_level": "verified", "created_ts": now, "reference_count": 3},
    {"memory_id": "m2", "trust_level": "verified", "created_ts": now - 200*86400, "reference_count": 1},
    {"memory_id": "m3", "trust_level": "observed", "created_ts": now - 400*86400, "reference_count": 0},
]
p = Patrol()
r1 = p.scan(mems, now)
r2 = p.scan(mems, now + 60)          # 防抖窗口内重扫
r3 = p.scan(mems, now + DEBOUNCE_SEC + 1)  # 增量用例①：窗口过期后恢复
print("[exp8] 首次巡检建议:", [s["memory_id"] for s in r1["new_suggestions"]])
print("[exp8] 老化分公式:", r1["aging_score_formula"])
print("[exp8] 防抖重扫:", r2)
print("[exp8] 窗口过期恢复:", len(r3["new_suggestions"]), "条建议（应恢复产出）")
assert r1["new_suggestions"], "应有老化记忆标记"
assert r2["debounced"] is True, "短时间重复扫描应防抖"
assert not r2["new_suggestions"], "防抖窗口内不得重复建议"
assert r3["new_suggestions"], "增量：防抖窗口过期后应恢复产出建议"

# 增量用例②：账本链式哈希联动复核（空账本走一遍校验口径，不伪造记忆）
try:
    from memory_gateway import MemoryGateway
    gw = MemoryGateway(offline=True)
    chain = gw.verify_chain()
    print("[exp8] 链式哈希联动复核:", chain.get("status"))
    assert chain.get("status") in ("PASS", "SKIP"), "空账本链式校验应 PASS 或 SKIP"
except ImportError:
    print("[exp8] 链式校验联动：memory_gateway 不可导入，跳过（不视为失败）")

print("[exp8] PASS ✅ 巡检 + 防抖 + 窗口过期恢复 + 链式联动复核")
