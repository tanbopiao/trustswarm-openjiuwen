# -*- coding: utf-8 -*-
"""TrustSwarm DEMO · 公共客户端

四步主链路：issue_token() → report() → query() → verify()
对应 docs/05-演示主链路脚本-v1.md 与 docs/07-技术方案.md。
所有路径均可通过环境变量覆盖；无需真实网关时脚本以 SKIP 分支处理。

体系对齐（元极恒一 ZONGYUAN-ROOT）：
  issue_token  → 零信任入口（作用域 Token = 权限最小化）
  report       → 记忆写入 + Merkle 凭证（= 联邦记忆账本）
  query        → 跨 Agent 联邦读取（= 联邦记忆跨节点查询）
  verify       → 采信前校验（= AxiomGate 解释锁第三层：裁决前过校验重算）
"""
import json
import os
import time
import urllib.parse
import urllib.request

API_BASE = os.environ.get("FM_API_BASE", "https://api.huodouai.com")
API_KEY = os.environ.get("FM_API_KEY", "")
NODE_ID = os.environ.get("FM_NODE_ID", "")

P_REPORT = os.environ.get("FM_REPORT_PATH", "/a2a/report")
P_QUERY = os.environ.get("FM_QUERY_PATH", "/a2a/query")
P_VERIFY = os.environ.get("FM_VERIFY_PATH", "/a2a/verify")
P_ISSUE = os.environ.get("FM_ISSUE_PATH", "/issue/")
P_TOKEN_VERIFY = os.environ.get("FM_TOKEN_VERIFY_PATH", "/issue/verify")


class GatewayUnavailable(RuntimeError):
    """沙箱网关不可用：用于离线演示降级，不伪造成功。"""


def has_credentials() -> bool:
    return bool(API_KEY and NODE_ID)


def _call(method: str, path: str, payload: dict | None = None, token: str | None = None) -> dict:
    url = API_BASE.rstrip("/") + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode())
    except Exception as exc:  # 网络/鉴权/网关错误统一降级，避免演示中断
        raise GatewayUnavailable(str(exc)) from exc
    latency_ms = (time.perf_counter() - t0) * 1000
    return {"latency_ms": round(latency_ms, 1), "body": body}


def issue_token(scope: str = "report") -> dict:
    """STEP 1 · 签发作用域化 Token（零信任入口）"""
    return _call("POST", P_ISSUE, {"api_key": API_KEY, "scope": scope, "node_id": NODE_ID})


def report(token: str, memory: dict) -> dict:
    """STEP 2 · 真值上报（记忆写入，生成凭证）"""
    return _call("POST", P_REPORT, {"memory": memory}, token)


def query(token: str, subject: str) -> dict:
    """STEP 3 · 跨 Agent 查询（只在此处编码一次，避免双重编码）"""
    q = urllib.parse.quote(subject, safe="")
    return _call("GET", f"{P_QUERY}?subject={q}", None, token)


def verify(token: str) -> dict:
    """STEP 4a · Token 有效性校验"""
    return _call("POST", P_TOKEN_VERIFY, {"token": token})


def verify_memory(credential: dict, memory: dict | None = None) -> dict:
    """STEP 4b · 记忆凭证/Merkle 完整性校验（采信前强制）"""
    payload = {"credential": credential}
    if memory is not None:
        payload["memory"] = memory
    return _call("POST", P_VERIFY, payload)