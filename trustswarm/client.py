# -*- coding: utf-8 -*-
"""TrustSwarm SDK v0 · HTTP 客户端

四步主链路：issue_token → report → query → verify（+ merkle_proof）。
路径与环境变量可覆盖，便于对齐真实网关；网络错误与鉴权错误分开抛出。
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request


class TrustSwarmError(RuntimeError):
    """SDK 统一异常基类。"""


class GatewayUnavailable(TrustSwarmError):
    """网络不可达/超时：可降级为离线演示。"""


class AuthError(TrustSwarmError):
    """鉴权失败/作用域不足/Token 过期：不得当作离线成功。"""


def _pick(body: dict, *keys):
    for k in keys:
        if body.get(k) is not None:
            return body[k]
    payload = body.get("payload") or body.get("data") or {}
    if isinstance(payload, dict):
        for k in keys:
            if payload.get(k) is not None:
                return payload[k]
    return None


class TrustSwarmClient:
    """TrustSwarm HTTP 客户端：按操作自动签发对应作用域 Token。"""

    PATHS = {
        "issue": os.environ.get("FM_ISSUE_PATH", "/issue/"),
        "report": os.environ.get("FM_REPORT_PATH", "/a2a/report"),
        "query": os.environ.get("FM_QUERY_PATH", "/a2a/query"),
        "verify": os.environ.get("FM_VERIFY_PATH", "/a2a/verify"),
        "merkle": os.environ.get("FM_MERKLE_PATH", "/merkle/proof"),
    }

    def __init__(
        self,
        node_id: str,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.node_id = node_id
        self.base_url = (base_url or os.environ.get("FM_API_BASE") or "https://api.huodouai.com").rstrip("/")
        self.api_key = api_key if api_key is not None else os.environ.get("FM_API_KEY", "")
        self.timeout = timeout
        self._tokens: dict[str, str] = {}

    def _request(self, method: str, path: str, payload=None, token: str | None = None,
                 extra_headers: dict | None = None) -> dict:
        url = self.base_url + path
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        for key, value in (extra_headers or {}).items():
            req.add_header(key, value)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:200]
            if exc.code in (401, 403):
                raise AuthError(f"HTTP {exc.code}: {detail}") from exc
            raise TrustSwarmError(f"HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GatewayUnavailable(str(exc)) from exc
        return body

    def token(self, scope: str) -> str:
        """签发并缓存作用域 Token。"""
        if scope in self._tokens:
            return self._tokens[scope]
        body = self._request("POST", self.PATHS["issue"],
                             {"api_key": self.api_key, "scope": scope, "node_id": self.node_id})
        tk = _pick(body, "access_token", "token")
        if not tk:
            raise AuthError("签发接口未返回 access_token/token")
        self._tokens[scope] = tk
        return tk

    def adopt_token(self, token: str, scopes: tuple = ("report", "query", "verify")) -> None:
        """接管既有令牌：跳过 /issue/ 签发，直接用外部可信会话的访问令牌。

        典型场景：工作流经 ATH 九步握手拿到访问令牌后，记忆通道直接复用该令牌
        （网关侧校验令牌主体与 X-ATH-DID 一致），实现端到端可信闭环。
        """
        for scope in scopes:
            self._tokens[scope] = token

    def report(self, memory: dict, trust: str = "observed",
               extra_headers: dict | None = None) -> dict:
        """真值上报，返回含 memory_id / entry_hash / merkle_path 的响应。

        extra_headers 可携带可信身份头（如 X-ATH-DID / X-ATH-Access-Token），
        网关侧接入校验后即成为端到端可信通道（当前为预留接缝）。
        """
        return self._request("POST", self.PATHS["report"],
                             {"memory": memory, "trust_level": trust}, self.token("report"),
                             extra_headers=extra_headers)

    def query(self, subject: str) -> dict:
        """跨 Agent 查询：只编码一次 subject。"""
        path = f"{self.PATHS['query']}?subject={urllib.parse.quote(subject, safe='')}"
        return self._request("GET", path, None, self.token("query"))

    def verify(self, credential: dict, memory: dict | None = None,
               extra_headers: dict | None = None) -> dict:
        """采信前校验：链式哈希 + Merkle 路径。"""
        return self._request("POST", self.PATHS["verify"],
                             {"credential": credential, "memory": memory}, self.token("verify"),
                             extra_headers=extra_headers)

    def merkle_proof(self, memory_id, extra_headers: dict | None = None) -> dict:
        """获取指定记忆的 Merkle 路径证明。"""
        mid = urllib.parse.quote(str(memory_id), safe="")
        return self._request("GET", f"{self.PATHS['merkle']}?memory_id={mid}", None,
                             self.token("verify"), extra_headers=extra_headers)

    def is_valid(self, credential: dict, memory: dict | None = None) -> bool:
        return bool(self.verify(credential, memory).get("valid"))


def connect(node_id: str, base_url: str | None = None, api_key: str | None = None,
            timeout: float = 15.0) -> TrustSwarmClient:
    """一行接入：connect(node_id) 即得客户端。"""
    return TrustSwarmClient(node_id=node_id, base_url=base_url, api_key=api_key, timeout=timeout)