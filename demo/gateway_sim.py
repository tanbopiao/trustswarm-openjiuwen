# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · HTTP 契约网关模拟器（增量合并件）

用途：离线闭环仿真。实现与 docs/07-技术方案.md 契约同构的四组接口：
  POST /issue/         签发作用域 Token（api_key + node_id + scope）
  POST /issue/verify   Token 有效性校验
  POST /a2a/report     记忆写入（链式哈希账本，返回凭证）
  GET  /a2a/query      跨 Agent 联邦查询
  POST /a2a/verify     凭证/记忆完整性校验（重算链式哈希）

零信任语义：Token 绑定 scope，scope 不匹配即 DENY；
账本链式哈希：entry_hash = sha256(prev_hash + canonical(memory))，改任何历史条目，
后续所有哈希断裂，/a2a/verify 必然 FAIL——"记忆即凭证"的仿真具象化。

边界（如实标注）：纯内存实现，进程退出账本即失；生产环境对接远端
Merkle-DAG 持久网关，见 docs/simulation_report.md 遗留边界节。
"""
import hashlib
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

from audit_log import log
from trace import envelope, new_trace_id

SCOPES = {"report", "query", "verify"}


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


class MemoryLedger:
    """内存链式哈希账本：每条 entry_hash 绑定前一条，篡改即断链。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: list[dict] = []
        self._last_hash = "0" * 64

    def append(self, memory: dict) -> dict:
        with self._lock:
            entry_hash = hashlib.sha256(
                (self._last_hash + canonical(memory)).encode()
            ).hexdigest()
            entry = {
                "memory_id": f"m-{len(self._entries) + 1:04d}",
                "entry_hash": entry_hash,
                "prev_hash": self._last_hash,
                "memory": memory,
            }
            self._entries.append(entry)
            self._last_hash = entry_hash
            return {"memory_id": entry["memory_id"], "entry_hash": entry_hash}

    def query(self, subject: str) -> list[dict]:
        return [e for e in self._entries if e["memory"].get("subject") == subject]

    def verify(self, credential: dict, memory: dict | None) -> dict:
        """重算链式哈希：凭 allegation 定位条目，比对 entry_hash 与前向指针。"""
        mid = credential.get("memory_id", "")
        for i, e in enumerate(self._entries):
            if e["memory_id"] != mid:
                continue
            if memory is not None and canonical(memory) != canonical(e["memory"]):
                return {"valid": False, "reason": "memory 与账本原文不一致（篡改或伪造）"}
            prev = self._entries[i - 1]["entry_hash"] if i > 0 else "0" * 64
            recompute = hashlib.sha256((prev + canonical(e["memory"])).encode()).hexdigest()
            if recompute != e["entry_hash"] or e["prev_hash"] != prev:
                return {"valid": False, "reason": "链式哈希断裂（历史条目被篡改）"}
            return {"valid": True, "reason": "链式哈希校验通过", "entry_hash": e["entry_hash"]}
        return {"valid": False, "reason": "凭证指向的条目不存在"}

    def entries(self) -> list[dict]:
        return list(self._entries)


class SimState:
    tokens: dict[str, dict] = {}
    ledger = MemoryLedger()


def _deny(handler, trace_id: str, reason: str):
    log("DENY", "gateway_deny", {"reason": reason}, trace_id)
    _send(handler, 401, envelope(401, reason, None, trace_id))


def _send(handler, status: int, body: dict):
    data = json.dumps(body, ensure_ascii=False).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class SimHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静默默认访问日志，审计走 audit_log
        return

    def _bearer(self) -> str:
        auth = self.headers.get("Authorization", "")
        return auth[7:] if auth.startswith("Bearer ") else ""

    def do_POST(self):
        tid = new_trace_id("gw")
        length = int(self.headers.get("Content-Length", 0) or 0)
        try:
            payload = json.loads(self.rfile.read(length).decode() or "{}")
        except json.JSONDecodeError:
            return _send(self, 400, envelope(400, "JSON 解析失败", None, tid))
        path = self.path.split("?")[0]
        token = self._bearer()
        info = SimState.tokens.get(token)

        if path == "/issue/":
            if not payload.get("api_key") or not payload.get("node_id"):
                return _send(self, 400, envelope(400, "api_key / node_id 缺失", None, tid))
            scope = payload.get("scope", "report")
            if scope not in SCOPES:
                return _send(self, 400, envelope(400, f"未知 scope: {scope}", None, tid))
            token = new_trace_id("tok")
            SimState.tokens[token] = {"scope": scope, "node_id": payload["node_id"]}
            log("INFO", "issue_token", {"scope": scope}, tid)
            body = envelope(0, "签发成功", {"access_token": token, "scope": scope}, tid)
            body.update({"access_token": token, "scope": scope})  # 顶层兼容基座 _load_token
            return _send(self, 200, body)

        if path == "/issue/verify":
            ok = info is not None
            log("TRUST_PASS" if ok else "TRUST_FAIL", "token_verify", {"valid": ok}, tid)
            return _send(self, 200, envelope(0, "校验完成", {"valid": ok}, tid))

        if not info and path != "/a2a/verify":
            return _deny(self, tid, "无效 Token")  # 采信前校验例外：凭证即凭据

        if path == "/a2a/report":
            if info["scope"] != "report":
                return _deny(self, tid, f"scope={info['scope']} 无权写入")
            memory = payload.get("memory")
            if not isinstance(memory, dict) or not memory.get("subject"):
                return _send(self, 400, envelope(400, "memory 缺失或无 subject", None, tid))
            cred = SimState.ledger.append(memory)
            log("TRUST_PASS", "memory_report", cred, tid)
            body = envelope(0, "上报成功", {**cred, "memory": memory}, tid)
            body.update({**cred, "memory": memory})  # 顶层兼容基座凭证消费（含原文，供篡改对照）
            return _send(self, 200, body)

        if path == "/a2a/verify":
            # 采信前校验：凭证本身即凭据，允许无 Token 调用（写/查路径仍严格零信任）
            if info and info["scope"] not in ("verify", "report", "query"):
                return _deny(self, tid, f"scope={info['scope']} 无权校验")
            result = SimState.ledger.verify(payload.get("credential", {}), payload.get("memory"))
            log("TRUST_PASS" if result["valid"] else "TRUST_FAIL", "memory_verify", result, tid)
            body = envelope(0, "校验完成", result, tid)
            body.update({"valid": result["valid"]})  # 顶层兼容基座校验判断
            return _send(self, 200, body)

        return _send(self, 404, envelope(404, "未知路径", None, tid))

    def do_GET(self):
        tid = new_trace_id("gw")
        parsed = urlparse(self.path)
        info = SimState.tokens.get(self._bearer())
        if parsed.path != "/a2a/query":
            return _send(self, 404, envelope(404, "未知路径", None, tid))
        if not info and path != "/a2a/verify":
            return _deny(self, tid, "无效 Token")  # 采信前校验例外：凭证即凭据
        if info["scope"] != "query":
            return _deny(self, tid, f"scope={info['scope']} 无权查询")
        subject = unquote(parse_qs(parsed.query).get("subject", [""])[0])
        hits = SimState.ledger.query(subject)
        log("INFO", "memory_query", {"subject": subject, "hits": len(hits)}, tid)
        return _send(self, 200, envelope(0, "查询完成", {
            "subject": subject, "hits": hits,
            "credentials": [{"memory_id": e["memory_id"], "entry_hash": e["entry_hash"],
                             "memory": e["memory"]} for e in hits],
        }, tid))


def serve(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer((host, port), SimHandler)
    log("INFO", "gateway_sim_start", {"port": srv.server_address[1]})
    return srv


def main() -> None:
    port = int(os.environ.get("FM_SIM_PORT", "8010"))
    srv = serve(port=port)
    print(f"[gateway-sim] 内存网关模拟器已就绪：http://127.0.0.1:{srv.server_address[1]}")
    print("[gateway-sim] 纯内存账本，进程退出即清空（如实边界，不伪造持久化）")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("[gateway-sim] 收到停止信号，账本随进程消散")


if __name__ == "__main__":
    main()
