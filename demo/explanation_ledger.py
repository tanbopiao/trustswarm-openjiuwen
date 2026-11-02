# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 解释账本（AXIOMGATE-ILOCK 第二层落地）

门控演进的每次决策生成"解释记录"，入 Merkle 链，与记忆账本同构。
这把门控演进从"任务反馈环"升级为"准元认知环"——不仅记录"做了什么"，
还记录"为什么这么做"（触发依据 + 校验结果 + 模型版本 + 时间戳）。

体系对齐（元极恒一 ZONGYUAN-ROOT）：
  解释账本 = AXIOMGATE-ILOCK 第二层（解释账本）
  与记忆账本同构的 Merkle 链，为后续第一层（形式化锚定）、
  第四层（多模型共识）预留接口。
"""
import hashlib
import json
import time

# 解释记录字段（对应 AXIOMGATE-ILOCK 解释账本 schema）
INTERPRETATION_FIELDS = (
    "axiom_id",        # 公理/校验项 ID（如 "数理自洽"）
    "context_hash",    # 输入上下文哈希
    "interpretation",  # 解释输出（判定 + 依据）
    "formal_result",   # 形式化验证结果 PASS/FAIL/SKIP
    "model_version",   # 裁决模型版本
    "timestamp",       # 时间戳
)


class ExplanationLedger:
    """解释账本：记录每次门控决策的"为什么"，入 Merkle 链。"""

    def __init__(self) -> None:
        self._entries: list[dict] = []
        self._last_hash = "0" * 64

    def _context_hash(self, context: dict) -> str:
        return hashlib.sha256(
            json.dumps(context, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()

    def record(
        self,
        axiom_id: str,
        context: dict,
        interpretation: str,
        formal_result: str = "SKIP",
        model_version: str = "rule-engine-v1",
    ) -> dict:
        """记录一条解释。返回含 Merkle 链哈希的完整记录。"""
        entry = {
            "seq": len(self._entries) + 1,
            "axiom_id": axiom_id,
            "context_hash": self._context_hash(context),
            "interpretation": interpretation,
            "formal_result": formal_result,
            "model_version": model_version,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "prev_hash": self._last_hash,
        }
        # 链式哈希：本条 = hash(内容 + 上一条哈希)，防篡改
        payload = json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()
        entry["entry_hash"] = hashlib.sha256(payload).hexdigest()
        self._last_hash = entry["entry_hash"]
        self._entries.append(entry)
        return entry

    def verify_chain(self) -> tuple[bool, str]:
        """校验整条解释链完整性（Merkle 链式校验）。"""
        last = "0" * 64
        for e in self._entries:
            if e["prev_hash"] != last:
                return False, f"seq={e['seq']} prev_hash 断裂"
            body = {k: v for k, v in e.items() if k != "entry_hash"}
            recomputed = hashlib.sha256(
                json.dumps(body, sort_keys=True, ensure_ascii=False).encode()
            ).hexdigest()
            if recomputed != e["entry_hash"]:
                return False, f"seq={e['seq']} entry_hash 被篡改"
            last = e["entry_hash"]
        return True, f"解释链完整（{len(self._entries)} 条）"

    def to_dict(self) -> dict:
        return {
            "layer": "AXIOMGATE-ILOCK-L2",
            "count": len(self._entries),
            "root_hash": self._last_hash,
            "entries": self._entries,
        }


def demo() -> None:
    """演示：门控演进四次决策的解释账本。"""
    ledger = ExplanationLedger()
    checks = [
        ("数理自洽", {"claim": "年龄29岁", "logic": "consistent"}, "数值一致，无逻辑悖论"),
        ("仿真复现", {"claim": "深海考古学家", "repro": True}, "结果可复现"),
        ("认知拓扑同构", {"persona": "角色A", "worldview": "v1"}, "人设/世界观未漂移"),
        ("工程实测", {"latency_ms": 320, "compliance": True}, "时延/合规符合约束"),
    ]
    for axiom_id, ctx, interp in checks:
        ledger.record(axiom_id, ctx, interp, formal_result="PASS")

    ok, msg = ledger.verify_chain()
    print(f"[explanation_ledger] {msg}")
    print(f"[explanation_ledger] root_hash={ledger._last_hash}")
    print("[explanation_ledger] 结论：门控演进每次决策可解释、可审计、可校验 ✅")


if __name__ == "__main__":
    demo()