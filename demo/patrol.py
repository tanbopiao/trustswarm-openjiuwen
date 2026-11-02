# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 自主巡检脉冲（patrol）

定时扫描记忆账本，按老化分标记老化记忆并给出归档建议。
老化分 = trust_base × 0.5^(age/30) + 0.05 × refs
新增：防抖阈值——短时间重复扫描不重复生成归档建议。

体系对齐：元极恒一 ZONGYUAN-ROOT · 联邦记忆"只读锁档"巡检投影
"""
import math
import time

TRUST_BASE = {"verified": 1.0, "observed": 0.6, "disputed": 0.3, "rejected": 0.0}
HALF_LIFE_DAYS = 30.0
REFERENCE_BOOST = 0.05
ARCHIVE_THRESHOLD = 0.35
DEBOUNCE_SEC = 3600.0   # 防抖窗口：1 小时内不重复归档建议


def aging_score(trust: str, age_days: float, refs: int) -> float:
    base = TRUST_BASE.get(trust, 0.0)
    return round(min(base * math.pow(0.5, age_days / HALF_LIFE_DAYS) + REFERENCE_BOOST * refs, 1.0), 4)


class Patrol:
    def __init__(self) -> None:
        self.last_scan_ts = 0.0
        self.suggestions: list[dict] = []

    def scan(self, memories: list[dict], now_ts: float | None = None) -> dict:
        now_ts = now_ts or time.time()
        # 防抖：窗口内重复扫描直接返回，不重复生成建议
        if now_ts - self.last_scan_ts < DEBOUNCE_SEC and self.suggestions:
            return {"debounced": True, "new_suggestions": [], "total_suggestions": len(self.suggestions)}
        self.last_scan_ts = now_ts
        fresh: list[dict] = []
        for m in memories:
            age = (now_ts - m.get("created_ts", now_ts)) / 86400.0
            score = aging_score(m.get("trust_level", "observed"), age, m.get("reference_count", 0))
            if score < ARCHIVE_THRESHOLD:
                s = {"memory_id": m.get("memory_id"), "aging_score": score,
                     "age_days": round(age, 1), "action": "archive",
                     "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
                fresh.append(s)
                self.suggestions.append(s)
        return {"debounced": False, "new_suggestions": fresh,
                "total_suggestions": len(self.suggestions), "aging_score_formula": "trust_base*0.5^(age/30)+0.05*refs"}


def demo() -> None:
    now = time.time()
    mems = [
        {"memory_id": "m1", "trust_level": "verified", "created_ts": now, "reference_count": 3},
        {"memory_id": "m2", "trust_level": "verified", "created_ts": now - 200 * 86400, "reference_count": 1},
        {"memory_id": "m3", "trust_level": "observed", "created_ts": now - 400 * 86400, "reference_count": 0},
    ]
    p = Patrol()
    r1 = p.scan(mems, now)
    r2 = p.scan(mems, now + 60)   # 60 秒后重复扫描 → 防抖
    print("[patrol] 首次扫描:", r1)
    print("[patrol] 防抖重扫(60s):", r2)


if __name__ == "__main__":
    demo()
