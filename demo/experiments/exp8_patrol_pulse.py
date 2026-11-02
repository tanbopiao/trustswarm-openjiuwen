# -*- coding: utf-8 -*-
"""exp8 · 自主巡检脉冲仿真：老化标记 + 归档建议防抖 + 断链检测。

证明：
  1. 老化记忆（老、无引用、低可信）被标记并产出归档建议
  2. 新鲜高引用记忆不被误伤
  3. 防抖：紧接的第二轮扫描不重复产出同一批建议
  4. 篡改历史记忆 → 巡检断链检测立即报警（TRUST_FAIL + ALERT）
"""
import copy
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from patrol import PatrolPulse  # noqa: E402

NOW = time.time()
failures: list[str] = []


def mk_ledger() -> list[dict]:
    """按 gateway_sim.MemoryLedger 的链式哈希结构造 4 条记忆。"""
    import hashlib, json

    def canon(m):
        return json.dumps(m, sort_keys=True, ensure_ascii=False)

    mems = [
        {"memory_id": "m-fresh", "subject": "A", "trust_level": "verified",
         "created_ts": NOW - 1 * 86400, "reference_count": 5},            # 新鲜高引用 → 不动
        {"memory_id": "m-aging", "subject": "B", "trust_level": "observed",
         "created_ts": NOW - 120 * 86400, "reference_count": 2},          # 老化 → 建议
        {"memory_id": "m-ancient", "subject": "C", "trust_level": "observed",
         "created_ts": NOW - 365 * 86400, "reference_count": 0},          # 一年前无引用 → 建议
        {"memory_id": "m-low", "subject": "D", "trust_level": "disputed",
         "created_ts": NOW - 90 * 86400, "reference_count": 0},           # 低可信且老 → 建议
    ]
    entries, prev = [], "0" * 64
    for m in mems:
        h = hashlib.sha256((prev + canon(m)).encode()).hexdigest()
        entries.append({"memory_id": m["memory_id"], "entry_hash": h, "prev_hash": prev, "memory": m})
        prev = h
    return entries


def main() -> None:
    print("[exp8] 自主巡检脉冲实验（老化 + 防抖 + 断链）")
    entries = mk_ledger()
    patrol = PatrolPulse(now=NOW)

    # ① 第一轮扫描
    r1 = patrol.scan(entries, now=NOW)
    ids1 = {s["memory_id"] for s in r1["new_suggestions"]}
    print(f"[exp8] 第一轮：老化 {len(r1['aged'])} 条，新建议 {len(r1['new_suggestions'])} 条")
    if "m-fresh" in ids1:
        failures.append("新鲜记忆被误伤")
    for must in ("m-aging", "m-ancient", "m-low"):
        if must not in ids1:
            failures.append(f"{must} 未被建议归档")

    # ② 防抖：紧接的第二轮（防抖窗口内）不得重复建议
    r2 = patrol.scan(entries, now=NOW + 60)
    print(f"[exp8] 第二轮（60 秒后）：新建议 {len(r2['new_suggestions'])} 条，"
          f"被防抖抑制 {r2['suppressed']} 条")
    if r2["new_suggestions"]:
        failures.append("防抖失效，重复建议")
    if r2["suppressed"] != len(r2["aged"]):
        failures.append("防抖计数与老化数不一致")

    # ③ 防抖窗口过期后可再次建议（不永封）
    r3 = patrol.scan(entries, now=NOW + 700)
    print(f"[exp8] 第三轮（窗口过期后）：新建议 {len(r3['new_suggestions'])} 条（应恢复产出）")
    if not r3["new_suggestions"]:
        failures.append("防抖窗口过期后仍不产出建议")

    # ④ 断链检测：篡改一条历史记忆的 claim
    tampered = copy.deepcopy(entries)
    tampered[1]["memory"] = dict(tampered[1]["memory"], subject="被篡改的B")
    r4 = patrol.scan(tampered, now=NOW + 700)
    print(f"[exp8] 篡改注入：chain_ok={r4['chain_ok']}（期望 False → 断链报警）")
    if r4["chain_ok"]:
        failures.append("篡改未被断链检测发现")

    if failures:
        raise SystemExit(f"[exp8] 失败项：{failures}")
    print("[exp8] 结论：老化标记、归档建议防抖、断链检测全对位 ✅")


if __name__ == "__main__":
    main()
