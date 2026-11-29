# -*- coding: utf-8 -*-
"""TrustSwarm SDK v0 · 一行接入

    from trustswarm import connect
    mem = connect(node_id="researcher-01")
    cred = mem.report({"subject": "角色A", "claim": "..."})
    ok = mem.verify(cred)

纯标准库实现，兼容 docs/07 的 HTTP 契约；离线/鉴权失败显式抛错，不伪造成功。
"""
from .client import (
    AuthError,
    GatewayUnavailable,
    TrustSwarmClient,
    TrustSwarmError,
    connect,
)
from .adapters import WorkSwarmAdapter

__version__ = "0.1.0"
__all__ = [
    "connect",
    "TrustSwarmClient",
    "WorkSwarmAdapter",
    "TrustSwarmError",
    "GatewayUnavailable",
    "AuthError",
]