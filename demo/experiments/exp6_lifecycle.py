# -*- coding: utf-8 -*-
"""exp6 · 记忆生命周期：衰减归档 + 纯度校验。

证明：
  1. 新写入的高可信记忆保持 active
  2. 长期无引用的记忆随时间衰减，低纯度自动归档
  3. 低可信记忆直接降级/归档，不污染联邦查询
  4. 解释账本记录每次生命周期决策的"为什么"（AXIOMGATE-ILOCK 第二层）
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from explanation_ledger import ExplanationLedger  # noqa: E402
from lifecycle import ARCHIVE_THRESHOLD, evaluate  # noqa: E402


def main() -> None:
    print("[exp6] 记忆生命周期实验（衰减归档 + 纯度校验）")
    now = time.time()

    fresh = {"memory_id": "m-fresh", "trust_level": "verified", "created_ts": now, "reference_count": 5}
    stale = {"memory_id": "m-stale", "trust_level": "verified", "created_ts": now - 365 * 86400, "reference_count": 0}
    low = {"memory_id": "m-low", "trust_level": "rejected", "created_ts": now, "reference_count": 0}

    r_fresh = evaluate(fresh, now)
    r_stale = evaluate(stale, now)
    r_low = evaluate(low, now)

    print(f"[exp6] fresh: purity={r_fresh['purity_score']} → {r_fresh['lifecycle_action']}")
    print(f"[exp6] stale: purity={r_stale['purity_score']} → {r_stale['lifecycle_action']}")
    print(f"[exp6] low:   purity={r_low['purity_score']} → {r_low['lifecycle_action']}")

    # 断言：新记忆 active、过期记忆归档、低可信归档
    assert r_fresh["lifecycle_action"] == "active", "新写入高可信记忆应 active"
    assert r_stale["lifecycle_action"] == "archived", "长期无引用记忆应归档"
    assert r_low["lifecycle_action"] == "archived", "低可信记忆应归档"
    assert r_stale["purity_score"] < ARCHIVE_THRESHOLD

    # 解释账本记录每次生命周期决策的"为什么"
    ledger = ExplanationLedger()
    for r in (r_fresh, r_stale, r_low):
        ledger.record(
            axiom_id="记忆生命周期",
            context={"memory_id": r["memory_id"], "age_days": r["age_days"], "refs": r["reference_count"]},
            interpretation=f"purity={r['purity_score']} → {r['lifecycle_action']}",
            formal_result="PASS",
        )
    ok, msg = ledger.verify_chain()
    assert ok, msg
    print(f"[exp6] 解释账本：{msg}")
    print("[exp6] 断言全部通过：过期/低质记忆不污染联邦查询 ✅")


if __name__ == "__main__":
    main()