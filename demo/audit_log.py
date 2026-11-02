# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 分级审计日志（增强层）

日志级别（区别于普通 INFO/ERROR，面向信任审计语义）：
  INFO       常规动作（签发、上报、查询、扫描）
  TRUST_PASS 可信核验通过（凭证/链式哈希校验 OK）
  TRUST_FAIL 可信核验失败（篡改、凭证不匹配——最高优先级证据）
  ALERT      告警（裁决器告警、巡检发现老化/异常）
  DENY       拒绝（越权、白名单外、口令错误）

输出为 JSON Lines（每行一个 JSON 对象），字段固定：
  ts / level / trace_id / event / detail
可直接逐行导入飞书 Base / 任何台账系统。
"""
import json
import os
import sys
import time

LEVELS = ("INFO", "TRUST_PASS", "TRUST_FAIL", "ALERT", "DENY")

_LOG_PATH = os.environ.get("FM_AUDIT_LOG", "")  # 为空则只打 stdout


def log(level: str, event: str, detail: dict | None = None, trace_id: str = "") -> dict:
    if level not in LEVELS:
        level = "INFO"
    rec = {
        "ts": int(time.time()),
        "level": level,
        "trace_id": trace_id,
        "event": event,
        "detail": detail or {},
    }
    line = json.dumps(rec, ensure_ascii=False)
    print(f"[AUDIT] {line}", flush=True)
    if _LOG_PATH:
        try:
            with open(_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            print("[AUDIT] 警告：审计日志文件不可写，仅保留 stdout", file=sys.stderr, flush=True)
    return rec
