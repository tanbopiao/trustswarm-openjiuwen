# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 自主巡检脉冲（增强层，exp8 内核）

职责：
  1. 扫描记忆账本：按纯度分公式标记老化记忆
     purity = trust_base × 0.5^(age_days/30) + 0.05 × refs（与 lifecycle 同一口径）
  2. 归档建议 + 防抖：同一 memory_id 在防抖窗口内不重复建议
  3. 断链检测：复算链式哈希，任何历史篡改立即 TRUST_FAIL + ALERT

防抖语义：建议由 memory_id 记账去重；窗口（默认 600 秒）内重复扫描，
已建议的条目不会再次产出——"短时间多次扫描不刷屏"。
"""
import os
import time

from audit_log import log
from lifecycle import ARCHIVE_THRESHOLD, TRUST_BASE, purity_score  # noqa: F401
from trace import new_trace_id

DEBOUNCE_SECONDS = float(os.environ.get("FM_PATROL_DEBOUNCE_S", "600"))


class PatrolPulse:
    def __init__(self, now: float | None = None) -> None:
        self._now = now if now is not None else time.time()
        self._suggested: dict[str, float] = {}   # memory_id -> 建议时间
        self.pulse_count = 0

    def scan(self, ledger_entries: list[dict], now: float | None = None) -> dict:
        """扫一轮：返回 {chain_ok, aged, new_suggestions, suppressed, trace_id}。
        ledger_entries 为 gateway_sim.MemoryLedger.entries() 的结构。"""
        self.pulse_count += 1
        now = now if now is not None else self._now
        tid = new_trace_id("patrol")

        # 1) 断链检测：逐条复算 entry_hash
        prev = "0" * 64
        chain_ok = True
        for e in ledger_entries:
            import hashlib, json
            body = json.dumps(e["memory"], sort_keys=True, ensure_ascii=False).encode()
            recompute = hashlib.sha256((prev + body.decode()).encode()).hexdigest()
            if recompute != e["entry_hash"] or e["prev_hash"] != prev:
                chain_ok = False
                log("TRUST_FAIL", "patrol_chain_break",
                    {"memory_id": e["memory_id"], "seq": e.get("memory_id")}, tid)
                break
            prev = e["entry_hash"]

        # 2) 老化标记 + 归档建议（防抖）
        aged, new_suggestions, suppressed = [], [], 0
        for e in ledger_entries:
            mem = e["memory"]
            age_days = max(0.0, (now - float(mem.get("created_ts", now))) / 86400.0)
            refs = int(mem.get("reference_count", 0))
            purity = purity_score(mem.get("trust_level", "observed"), age_days, refs)
            if purity < ARCHIVE_THRESHOLD:
                aged.append({"memory_id": e["memory_id"], "purity": purity, "age_days": round(age_days, 1)})
                last = self._suggested.get(e["memory_id"])
                if last is not None and now - last < DEBOUNCE_SECONDS:
                    suppressed += 1
                else:
                    self._suggested[e["memory_id"]] = now
                    new_suggestions.append({"memory_id": e["memory_id"], "purity": purity,
                                            "action": "archive（只读留证）"})

        if not chain_ok:
            log("ALERT", "patrol_alert", {"reason": "账本断链，需人工介入"}, tid)
        log("INFO", "patrol_scan", {
            "pulse": self.pulse_count, "entries": len(ledger_entries),
            "aged": len(aged), "new_suggestions": len(new_suggestions),
            "suppressed": suppressed, "chain_ok": chain_ok,
        }, tid)
        return {"trace_id": tid, "chain_ok": chain_ok, "aged": aged,
                "new_suggestions": new_suggestions, "suppressed": suppressed}
