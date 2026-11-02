# -*- coding: utf-8 -*-
"""exp5 离线降级：FM_API_BASE 不可达，所有网关接口统一 SKIP，不伪造成功"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from memory_gateway import demo_offline
r = demo_offline()
print("[exp5] 离线降级结果:", r)
assert r["report"] == "SKIP" and r["query"] == "SKIP" and r["chain"] == "SKIP", "离线应全 SKIP"
print("[exp5] PASS ✅ 无网关优雅 SKIP，不伪造成功")
