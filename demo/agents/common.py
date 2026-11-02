# -*- coding: utf-8 -*-
"""FedMemory DEMO · 公共客户端（Phase 2 骨架）

四步主链路对应 docs/05-演示主链路脚本-v1.md：
  issue_token() → report() → query() → verify()
API 路径经环境变量可配置；TODO 标记处待真实路径确认后升级 v1.1。
"""
import json
import os
import time
import urllib.request

API_BASE = os.environ.get("FM_API_BASE", "https://api.huodouai.com")
API_KEY = os.environ.get("FM_API_KEY", "")
NODE_ID = os.environ.get("FM_NODE_ID", "")
# TODO(作者确认): 真值上报 / 查询 / 凭证校验的真实路径
P_REPORT = os.environ.get("FM_REPORT_PATH", "/a2a/report")
P_QUERY = os.environ.get("FM_QUERY_PATH", "/a2a/query")
P_VERIFY = os.environ.get("FM_VERIFY_PATH", "/issue/verify")


def _call(method: str, path: str, payload: dict | None = None, token: str | None = None) -> dict:
    url = API_BASE.rstrip("/") + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode())
    latency_ms = (time.perf_counter() - t0) * 1000
    return {"latency_ms": round(latency_ms, 1), "body": body}


def issue_token(scope: str = "report") -> dict:
    """STEP 1 · 签发作用域化 Token（零信任入口）"""
    return _call("POST", "/issue/", {"api_key": API_KEY, "scope": scope, "node_id": NODE_ID})


def report(token: str, memory: dict) -> dict:
    """STEP 2 · 真值上报（记忆写入，生成凭证）"""
    return _call("POST", P_REPORT, {"memory": memory}, token)


def query(token: str, subject: str) -> dict:
    """STEP 3 · 跨 Agent 查询（联邦读取）"""
    return _call("GET", f"{P_QUERY}?subject={urllib.parse.quote(subject)}", None, token)


def verify(token: str) -> dict:
    """STEP 4 · Token 有效性 / 记忆完整性校验（采信前强制）"""
    return _call("POST", P_VERIFY, {"token": token})
