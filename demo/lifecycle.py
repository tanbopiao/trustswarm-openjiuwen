# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 记忆生命周期（衰减归档 + 纯度校验）

补齐 openJiuwen 记忆体系的两个缺口：
  1. 衰减归档：记忆按"可信级别 + 时间 + 引用次数"计算纯度分，低纯度归档只读
  2. 纯度校验：记忆写入时计算纯度分，纯度低则降级（verified → observed）

体系对齐（元极恒一 ZONGYUAN-ROOT）：
  纯度分 = GASA 稳态打分的记忆层投影
  衰减归档 = 联邦记忆"只读锁档"的记忆层投影
"""
import math
import time

# 可信级别基础分
TRUST_BASE = {"verified": 1.0, "observed": 0.6, "disputed": 0.3, "rejected": 0.0}

# 衰减参数
HALF_LIFE_DAYS = 30.0      # 30 天无引用，纯度减半
REFERENCE_BOOST = 0.05     # 每次引用 +0.05
ARCHIVE_THRESHOLD = 0.35   # 纯度低于此值归档
DEMOTE_THRESHOLD = 0.55    # 纯度低于此值降级


def purity_score(trust_level: str, age_days: float, reference_count: int) -> float:
    """记忆纯度分 = 可信基础分 × 时间衰减 + 引用加成，封顶 1.0。"""
    base = TRUST_BASE.get(trust_level, 0.0)
    decay = math.pow(0.5, age_days / HALF_LIFE_DAYS)
    score = base * decay + REFERENCE_BOOST * reference_count
    return round(min(score, 1.0), 4)


def lifecycle_action(score: float) -> str:
    """按纯度分决定处置：保持 / 降级 / 归档。"""
    if score < ARCHIVE_THRESHOLD:
        return "archived"     # 只读归档，不参与默认联邦查询
    if score < DEMOTE_THRESHOLD:
        return "demoted"      # verified → observed
    return "active"


def evaluate(memory: dict, now_ts: float | None = None) -> dict:
    """评估一条记忆的生命周期状态。"""
    now_ts = now_ts or time.time()
    age_days = (now_ts - memory.get("created_ts", now_ts)) / 86400.0
    score = purity_score(
        memory.get("trust_level", "observed"),
        age_days,
        memory.get("reference_count", 0),
    )
    action = lifecycle_action(score)
    return {
        "memory_id": memory.get("memory_id"),
        "trust_level": memory.get("trust_level"),
        "age_days": round(age_days, 1),
        "reference_count": memory.get("reference_count", 0),
        "purity_score": score,
        "lifecycle_action": action,
        "archive_status": "archived" if action == "archived" else "active",
    }


def demo() -> None:
    """演示：四种记忆的生命周期评估。"""
    now = time.time()
    cases = [
        {"memory_id": "m-new-verified", "trust_level": "verified", "created_ts": now, "reference_count": 3},
        {"memory_id": "m-old-verified", "trust_level": "verified", "created_ts": now - 90 * 86400, "reference_count": 1},
        {"memory_id": "m-observed", "trust_level": "observed", "created_ts": now - 10 * 86400, "reference_count": 0},
        {"memory_id": "m-stale", "trust_level": "verified", "created_ts": now - 365 * 86400, "reference_count": 0},
    ]
    print("[lifecycle] 记忆生命周期评估")
    for m in cases:
        r = evaluate(m, now)
        print(
            f"  {r['memory_id']:16s} trust={r['trust_level']:9s} "
            f"age={r['age_days']:5.1f}d refs={r['reference_count']} "
            f"purity={r['purity_score']:.4f} → {r['lifecycle_action']}"
        )
    print("[lifecycle] 结论：低纯度记忆自动降级/归档，防止过期/低质记忆污染联邦查询 ✅")


if __name__ == "__main__":
    demo()