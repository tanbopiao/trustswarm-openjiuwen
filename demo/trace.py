# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 全链路追踪与统一返回体（增强层，不改动基座契约）

trace_id 全链路追踪：每次请求/裁决/巡检生成唯一追踪号，贯穿网关、
裁决器、巡检脉冲与审计日志，事后可按 trace_id 串起完整证据链。

envelope() 是统一返回体 JSON Schema 的构造器：
  {code, msg, payload, trace_id, ts}
"""
import secrets
import time


def new_trace_id(prefix: str = "t") -> str:
    """生成全链路追踪号：前缀 + 时间戳 + 随机尾巴，全局唯一。"""
    return f"{prefix}-{int(time.time() * 1000)}-{secrets.token_hex(4)}"


def envelope(code: int, msg: str, payload: dict | None = None, trace_id: str = "") -> dict:
    """统一返回体：所有接口/模块输出同构，方便审计与导入台账。"""
    return {
        "code": code,          # 0=成功；非 0=按类分层（4xx 拒绝，5xx 异常）
        "msg": msg,
        "payload": payload or {},
        "trace_id": trace_id or new_trace_id(),
        "ts": int(time.time()),
    }
