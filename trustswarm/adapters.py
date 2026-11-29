# -*- coding: utf-8 -*-
"""TrustSwarm SDK v0 · WorkSwarm 适配器骨架

把“写前上报、采信前校验”收敛成两个钩子，供 Planner/Researcher/Writer/Auditor 调用。
"""
from .client import TrustSwarmClient


class WorkSwarmAdapter:
    """WorkSwarm 侧最小适配器：不重造编排，只补信任层。"""

    def __init__(self, client: TrustSwarmClient) -> None:
        self.client = client

    def before_write(self, memory: dict, trust: str = "observed") -> dict:
        """Agent 产出主张后、写入记忆池前调用。"""
        return self.client.report(memory, trust=trust)

    def before_consume(self, credential: dict, memory: dict | None = None) -> bool:
        """下游引用记忆前强制校验；失败返回 False，由编排层阻断引用。"""
        return self.client.is_valid(credential, memory)

    def merkle_proof(self, memory_id) -> dict:
        """溯源证明：只返回路径，不暴露整本账本。"""
        return self.client.merkle_proof(memory_id)