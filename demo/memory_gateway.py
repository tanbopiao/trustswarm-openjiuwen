# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 内存 A2A 网关模拟器（MemoryGateway）

白盒内存闭环仿真，不调用任何外部大模型 API。
承载：凭证签发（含过期）、真值上报、链式哈希存证、Merkle 路径证明、可信核验、
      篡改检测、权限零信任拦截、离线降级(SKIP)、全链路 trace_id 与日志分级。

日志级别：INFO / TRUST_PASS / TRUST_FAIL / ALERT / DENY
统一响应 schema：
  {"ok": bool, "status": "PASS|FAIL|DENY|SKIP", "trace_id": str,
   "data": {...} | None, "error": {"code": str, "message": str} | None}

体系对齐：元极恒一 ZONGYUAN-ROOT · AXIOMGATE-ILOCK · 零信任蜂群
"""
import hashlib
import json
import os
import time
import uuid

try:  # 兼容脚本直跑（demo/ 在 sys.path）与包导入（仓库根在 sys.path）
    from merkle import MerkleTree, hash_leaf
except ImportError:  # pragma: no cover
    from demo.merkle import MerkleTree, hash_leaf

# ---- 审计日志分级 ----
LEVELS = ("INFO", "TRUST_PASS", "TRUST_FAIL", "ALERT", "DENY")
TOKEN_TTL_SEC = int(os.environ.get("FM_TOKEN_TTL_SEC", str(8 * 3600)))


class AuditLog:
    """分级审计日志，输出可直接导入飞书 Base 台账。"""

    def __init__(self) -> None:
        self.records: list[dict] = []

    def write(self, level: str, tag: str, message: str, trace_id: str = "") -> None:
        rec = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "level": level,
            "tag": tag,
            "message": message,
            "trace_id": trace_id or str(uuid.uuid4())[:8],
        }
        self.records.append(rec)
        print(f"[{rec['level']}] [{rec['tag']}] {rec['message']} ({rec['trace_id']})")

    def as_lines(self) -> list[str]:
        return [json.dumps(r, ensure_ascii=False) for r in self.records]


class MemoryGateway:
    """内存 A2A 记忆网关：凭证签发 / 上报 / 查询 / 链式校验 / Merkle 证明 / 零信任 / 降级。

    persist_path（可选）：给定 JSONL 文件路径时启用**落盘持久化**——
      启动时加载既有账本（按 seq 升序重建 last_hash/_seq），
      每次 report 追加写入单行 JSON 并 fsync（append-only，只增不覆盖）。
      默认 None 保持纯内存行为，旧实验零影响。
      落盘文件被篡改时不会静默丢弃：加载保留合法前缀并记 ALERT，
      verify_chain 会对被篡改行报 FAIL（与内存侧同一判定口径）。
    """

    def __init__(self, offline: bool | None = None, persist_path: str | None = None) -> None:
        # 离线降级：FM_API_BASE 不可达（本环境未配置）时，所有网关接口统一 SKIP
        self.offline = (
            offline if offline is not None
            else not os.environ.get("FM_API_BASE")
        )
        self.ledger: list[dict] = []
        self._leaves: list[str] = []
        self.last_hash = "0" * 64
        self.tokens: dict[str, dict] = {}      # token -> {node, scope, issued, expires_at}
        self.log = AuditLog()
        self._seq = 0
        self.persist_path = persist_path
        if persist_path and os.path.exists(persist_path):
            self._load_from_disk(persist_path)

    # ---- 落盘持久化（JSONL append-only）----
    def _load_from_disk(self, path: str) -> None:
        """启动时从 JSONL 重建账本；损坏行保留合法前缀并记 ALERT，交由链式校验裁决。"""
        entries: list[dict] = []
        with open(path, "r", encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    self.log.write("ALERT", "persist",
                                   f"落盘账本第 {lineno} 行损坏，保留合法前缀 {len(entries)} 条")
                    break
        entries.sort(key=lambda e: e.get("seq", 0))
        for e in entries:
            if "entry_hash" not in e:
                # 残缺行不自动合法化：补占位哈希但标记完整性未知，verify_chain 必须 FAIL
                e["_integrity_unknown"] = True
                e["prev_hash"] = self.last_hash
                body = json.dumps({k: v for k, v in e.items() if k != "entry_hash"},
                                  sort_keys=True, ensure_ascii=False).encode()
                e["entry_hash"] = hashlib.sha256(body).hexdigest()
                self.log.write("ALERT", "persist",
                               f"账本 seq={e.get('seq')} 缺 entry_hash，标记完整性未知")
            self.ledger.append(e)
            self._leaves.append(hash_leaf(e["entry_hash"]))
            self.last_hash = e["entry_hash"]
        if entries:
            self._seq = entries[-1]["seq"]
        self.log.write("TRUST_PASS", "persist",
                       f"落盘账本加载完成 {len(self.ledger)} 条，seq 恢复至 {self._seq}")

    def _append_to_disk(self, entry: dict) -> None:
        """单条追加写 + fsync；磁盘故障向上抛，由 report 转为 FAIL（不静默丢记忆）。"""
        with open(self.persist_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())

    # ---- 响应统一 schema ----
    def _resp(self, ok: bool, status: str, data=None, error=None) -> dict:
        return {
            "ok": ok,
            "status": status,
            "trace_id": str(uuid.uuid4())[:12],
            "data": data,
            "error": error,
        }

    # ---- 零信任：作用域 Token（默认 8h 过期）----
    def issue_token(self, node: str, scope: tuple[str, ...]) -> dict:
        if self.offline:
            self.log.write("INFO", "token", "离线模式：Token 签发 SKIP")
            return self._resp(False, "SKIP", None, {"code": "OFFLINE", "message": "网关离线"})
        t = uuid.uuid4().hex[:16]
        now = time.time()
        expires_at = int(now + TOKEN_TTL_SEC)
        self.tokens[t] = {"node": node, "scope": set(scope), "issued": now, "expires_at": expires_at}
        self.log.write("TRUST_PASS", "token",
                       f"签发作用域 Token node={node} scope={scope} expires_at={expires_at}")
        return self._resp(True, "PASS",
                          {"token": t, "node": node, "scope": list(scope), "expires_at": expires_at})

    def _check_token(self, token: str, need: str | tuple[str, ...]) -> dict | None:
        info = self.tokens.get(token)
        if not info:
            self.log.write("DENY", "auth", "非法 Token（未签发）")
            return self._resp(False, "DENY", None, {"code": "BAD_TOKEN", "message": "非法凭证"})
        if info.get("expires_at", 0) <= time.time():
            self.tokens.pop(token, None)
            self.log.write("DENY", "auth", "Token 已过期")
            return self._resp(False, "DENY", None, {"code": "TOKEN_EXPIRED", "message": "凭证已过期"})
        needs = (need,) if isinstance(need, str) else tuple(need)
        if not set(needs) & info["scope"]:
            self.log.write("DENY", "auth",
                           f"作用域越权：需要 {needs}，实际 {sorted(info['scope'])}")
            return self._resp(False, "DENY", None, {"code": "SCOPE_DENIED", "message": "作用域不足"})
        return None

    # ---- 真值上报：链式哈希存证 + Merkle 路径 ----
    def report(self, agent: str, payload: dict, token: str, trust: str = "observed") -> dict:
        if self.offline:
            self.log.write("INFO", "report", "离线模式：真值上报 SKIP")
            return self._resp(False, "SKIP", None, {"code": "OFFLINE", "message": "网关离线"})
        deny = self._check_token(token, "report")
        if deny:
            return deny
        self._seq += 1
        entry = {
            "seq": self._seq,
            "agent": agent,
            "payload": payload,
            "trust": trust,
            "ts": time.time(),
            "prev_hash": self.last_hash,
        }
        body = json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()
        entry["entry_hash"] = hashlib.sha256(body).hexdigest()
        self.last_hash = entry["entry_hash"]
        self.ledger.append(entry)
        leaf = hash_leaf(entry["entry_hash"])
        self._leaves.append(leaf)
        tree = MerkleTree(self._leaves)
        leaf_index = len(self._leaves) - 1
        if self.persist_path:
            try:
                self._append_to_disk(entry)
            except OSError as exc:
                self.log.write("ALERT", "report", f"落盘写入失败：{exc} → 记忆不落地")
                self.ledger.pop()
                self._leaves.pop()
                self.last_hash = entry["prev_hash"]
                self._seq -= 1
                return self._resp(False, "FAIL", None, {"code": "PERSIST_FAILED", "message": "落盘写入失败"})
        self.log.write("TRUST_PASS", "report",
                       f"{agent} 上报记忆 seq={self._seq} hash={entry['entry_hash'][:12]} trust={trust}")
        return self._resp(True, "PASS", {
            "memory_id": self._seq,
            "entry_hash": entry["entry_hash"],
            "leaf": leaf,
            "leaf_index": leaf_index,
            "merkle_path": tree.proof(leaf_index),
            "merkle_root": tree.root,
        })

    # ---- 查询（权限校验：query 或 verify 均可，兼容旧口径） ----
    def query(self, memory_id: int, token: str) -> dict:
        if self.offline:
            self.log.write("INFO", "query", "离线模式：联邦查询 SKIP")
            return self._resp(False, "SKIP", None, {"code": "OFFLINE", "message": "网关离线"})
        deny = self._check_token(token, ("query", "verify"))
        if deny:
            return deny
        for e in self.ledger:
            if e["seq"] == memory_id:
                self.log.write("TRUST_PASS", "query",
                               f"查询 seq={memory_id} agent={e['agent']} trust={e['trust']}")
                return self._resp(True, "PASS",
                                  {"memory_id": e["seq"], "payload": e["payload"], "trust": e["trust"]})
        self.log.write("TRUST_FAIL", "query", f"查询 seq={memory_id} 不存在")
        return self._resp(False, "FAIL", None, {"code": "NOT_FOUND", "message": "记忆不存在"})

    # ---- 链式校验（Auditor） ----
    def verify_chain(self) -> dict:
        if self.offline:
            self.log.write("INFO", "audit", "离线模式：链式校验 SKIP")
            return self._resp(False, "SKIP", None, {"code": "OFFLINE", "message": "网关离线"})
        last = "0" * 64
        for e in self.ledger:
            if e.get("_integrity_unknown"):
                self.log.write("TRUST_FAIL", "audit",
                               f"链式校验失败 seq={e.get('seq')} 缺 entry_hash（完整性未知）")
                return self._resp(False, "FAIL", None,
                                  {"code": "INTEGRITY_UNKNOWN",
                                   "message": f"seq={e.get('seq')} 缺 entry_hash，完整性未知"})
            if e["prev_hash"] != last:
                self.log.write("TRUST_FAIL", "audit",
                               f"链式校验失败 seq={e['seq']} prev_hash 断裂 → 篡改注入")
                return self._resp(False, "FAIL", None,
                                  {"code": "CHAIN_BROKEN", "message": f"seq={e['seq']} prev_hash 断裂"})
            body = {k: v for k, v in e.items() if k != "entry_hash"}
            recomputed = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            if recomputed != e["entry_hash"]:
                self.log.write("TRUST_FAIL", "audit",
                               f"链式校验失败 seq={e['seq']} entry_hash 被篡改 → 篡改注入")
                return self._resp(False, "FAIL", None,
                                  {"code": "TAMPERED", "message": f"seq={e['seq']} entry_hash 被篡改"})
            last = e["entry_hash"]
        merkle_root = MerkleTree(self._leaves).root
        self.log.write("TRUST_PASS", "audit",
                       f"账本链式校验通过（{len(self.ledger)} 条），chain_root={last[:12]} merkle_root={merkle_root[:12]}")
        return self._resp(True, "PASS",
                          {"count": len(self.ledger), "root_hash": last, "merkle_root": merkle_root})

    # ---- Merkle 路径证明 ----
    def merkle_root(self) -> str:
        return MerkleTree(self._leaves).root

    def merkle_proof(self, memory_id: int) -> dict | None:
        for i, e in enumerate(self.ledger):
            if e["seq"] == memory_id:
                tree = MerkleTree(self._leaves)
                return {
                    "memory_id": memory_id,
                    "leaf": hash_leaf(e["entry_hash"]),
                    "leaf_index": i,
                    "merkle_path": tree.proof(i),
                    "merkle_root": tree.root,
                }
        return None

    def verify_merkle(self, memory_id: int, proof: list[dict], root: str) -> dict:
        """仅凭 leaf + path + root 校验成员关系，不返回整本账本。"""
        for e in self.ledger:
            if e["seq"] == memory_id:
                ok = MerkleTree.verify_proof(hash_leaf(e["entry_hash"]), proof, root)
                return self._resp(ok, "PASS" if ok else "FAIL",
                                  {"memory_id": memory_id, "merkle_root": root} if ok else None,
                                  None if ok else {"code": "MERKLE_MISMATCH", "message": "Merkle 路径不匹配"})
        return self._resp(False, "FAIL", None, {"code": "NOT_FOUND", "message": "记忆不存在"})

    # ---- 篡改注入（模拟攻击） ----
    def tamper(self, memory_id: int, new_payload: dict) -> dict:
        if self.offline:
            return self._resp(False, "SKIP", None, {"code": "OFFLINE", "message": "网关离线"})
        for e in self.ledger:
            if e["seq"] == memory_id:
                e["payload"] = new_payload  # 篡改 payload（不更新 hash）
                self.log.write("ALERT", "tamper", f"注入篡改 seq={memory_id} payload 已修改但 hash 未更新")
                return self._resp(True, "PASS", {"tampered": memory_id})
        return self._resp(False, "FAIL", None, {"code": "NOT_FOUND", "message": "记忆不存在"})


def demo_mainline(gw: MemoryGateway) -> dict:
    """exp1 基础主链路：Researcher → Writer → Auditor 三 Agent 协同。"""
    r = gw.issue_token("researcher", ("report",))
    w = gw.issue_token("writer", ("report", "query"))
    gw.issue_token("auditor", ("verify",))
    resp = gw.report("Researcher", {"topic": "AIOS 群发中枢", "result": "gallery:OK"}, r["data"]["token"], "verified")
    gw.report("Writer", {"topic": "AIOS 群发中枢", "draft": "文章已成型"}, w["data"]["token"], "observed")
    q = gw.query(resp["data"]["memory_id"], w["data"]["token"])
    v = gw.verify_chain()
    return {"tokens": {"R": "OK", "W": "OK", "A": "OK"},
            "report": resp["status"], "query": q["status"], "chain": v["status"],
            "merkle_root": v["data"]["merkle_root"][:12]}


def demo_tamper(gw: MemoryGateway) -> dict:
    """exp2 篡改注入：修改历史 payload，链式校验须触发 FAIL。"""
    r = gw.issue_token("researcher", ("report",))
    gw.issue_token("auditor", ("verify",))
    resp = gw.report("Researcher", {"topic": "账本", "value": 1}, r["data"]["token"], "verified")
    mid = resp["data"]["memory_id"]
    gw.tamper(mid, {"topic": "账本", "value": 999})  # 篡改
    v = gw.verify_chain()
    return {"tamper_injected": mid, "chain_after_tamper": v["status"], "expect": "FAIL"}


def demo_permission(gw: MemoryGateway) -> dict:
    """exp3 权限域：无 query/verify 作用域 / 越权查询 → 零信任拦截 DENY。"""
    r = gw.issue_token("researcher", ("report",))     # 仅 report，无 query/verify
    resp = gw.report("Researcher", {"topic": "涉密", "value": "X"}, r["data"]["token"], "observed")
    mid = resp["data"]["memory_id"]
    q1 = gw.query(mid, r["data"]["token"])   # 无查询作用域
    return {"no_scope_query": q1["status"], "expect": "DENY"}


def demo_offline() -> dict:
    """exp5 离线降级：FM_API_BASE 不可达，所有接口统一 SKIP。"""
    gw = MemoryGateway(offline=True)
    gw.issue_token("researcher", ("report",))
    resp = gw.report("Researcher", {"x": 1}, "any-token", "verified")
    q = gw.query(1, "any-token")
    v = gw.verify_chain()
    return {"offline": True, "report": resp["status"], "query": q["status"], "chain": v["status"], "expect": "SKIP"}


if __name__ == "__main__":
    gw = MemoryGateway(offline=False)
    print("=== exp1 基础主链路 ==="); print(demo_mainline(gw))
    gw2 = MemoryGateway(offline=False)
    print("=== exp2 篡改注入 ==="); print(demo_tamper(gw2))
    gw3 = MemoryGateway(offline=False)
    print("=== exp3 权限域 ==="); print(demo_permission(gw3))
    print("=== exp5 离线降级 ==="); print(demo_offline())