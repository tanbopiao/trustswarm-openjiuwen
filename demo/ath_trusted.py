"""ATH 可信接入客户端（TrustSwarm 内置版，纯标准库，零第三方依赖）。

与开源仓 agent-community-gateway connector/ath-connector 及知衡示范应用同源
（2026-12-02 版），供 TrustSwarm 工作流的「可信接入节点」建立与 ATH 网关的
可信会话：发现 → 注册 → 握手互验 → 授权请求 → 三方交集确认 → 令牌。

凭证约定（绝不写入任何文件，全部经环境变量注入）：
    ATH_BASE_URL      网关地址，默认 https://api.huodouai.com
    ATH_CLIENT_ID     已注册代理的 client_id
    ATH_CLIENT_SECRET 对应 client_secret
    ATH_CLIENT_DID    对应 DID（did:ath:agent-*）
"""

import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_BASE = "https://api.huodouai.com"


class ATHError(RuntimeError):
    """ATH 流程错误，携带 HTTP 状态码与响应体。"""

    def __init__(self, message, status=None, response=None):
        super().__init__(message)
        self.status = status
        self.response = response


class ATHConnector:
    """一次持有会话状态（握手 id、令牌），按序调用即可完成可信接入。"""

    def __init__(self, base_url=None, client_id=None, client_secret=None,
                 client_did=None, timeout=10):
        self.base_url = (base_url or os.environ.get("ATH_BASE_URL") or DEFAULT_BASE).rstrip("/")
        self.client_id = client_id or os.environ.get("ATH_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("ATH_CLIENT_SECRET", "")
        self.client_did = client_did or os.environ.get("ATH_CLIENT_DID", "")
        self.timeout = timeout
        self.hs_id = None
        self.scopes_supported = []
        self.request_id = None
        self.user_id = None
        self.final_scopes = []
        self._token = None
        self._token_exp = 0.0

    # ---- 底层 HTTP ----
    def _request(self, method, path, body=None, headers=None):
        req = urllib.request.Request(self.base_url + path,
                                     json.dumps(body).encode() if body is not None else None,
                                     headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8"))
            except Exception:
                return e.code, {}
        except Exception as exc:
            return 0, {"error": "network_error", "detail": str(exc)}

    def _post(self, path, body=None, headers=None):
        return self._request("POST", path, body, headers)

    def _get(self, path, headers=None):
        return self._request("GET", path, None, headers)

    # ---- 步骤 0：发现 ----
    def discover(self):
        """读取网关发现文档，校验协议版本并记录支持的权限。"""
        status, doc = self._get("/.well-known/ath.json")
        if status != 200:
            raise ATHError("发现文档不可达", status, doc)
        self.scopes_supported = [s for p in doc.get("supported_providers", [])
                                 for s in p.get("scopes_supported", [])]
        return doc

    # ---- 注册（仅未持凭证的外部智能体；需服务方发放的注册凭证）----
    def register(self, account, registration_credential, scopes=None):
        """用服务方发放的注册凭证注册，取得 client_id / client_secret / DID。

        注册凭证 = HMAC-SHA256(注册密钥, "register:" + 账号名)，只对固定账号名有效。
        """
        status, resp = self._post("/ath/agents/register", {
            "name": account, "registration_proof": registration_credential,
            "scopes": scopes or ["a2a:discover"],
        })
        if status != 200:
            raise ATHError("注册失败", status, resp)
        self.client_id = resp.get("client_id", self.client_id)
        self.client_secret = resp.get("client_secret", self.client_secret)
        self.client_did = resp.get("did", self.client_did)
        return resp

    # ---- 步骤 1-4：握手与身份互验 ----
    def handshake(self):
        """发起握手并完成身份证明（proof = HMAC(client_secret, 服务端 nonce)）。"""
        if not (self.client_id and self.client_secret and self.client_did):
            raise ATHError("缺少客户端凭证，请先注册或配置 ATH_CLIENT_* 环境变量")
        status, hr = self._post("/ath/handshake/init",
                                {"client_did": self.client_did, "nonce": os.urandom(16).hex()})
        if status != 200 or hr.get("type") != "handshake_response":
            raise ATHError("握手发起失败", status, hr)
        self.hs_id = hr["hs_id"]
        proof = hmac.new(self.client_secret.encode(), hr["nonce"].encode(),
                         hashlib.sha256).hexdigest()
        status, ir = self._post("/ath/handshake/verify",
                                {"hs_id": self.hs_id, "client_id": self.client_id, "proof": proof})
        if status != 200 or not ir.get("success"):
            raise ATHError("身份验证未通过", status, ir)
        return ir

    # ---- 步骤 5-8：授权请求与三方交集确认 ----
    def request_scopes(self, scopes, user_id, pre_authorization=None):
        """请求权限；越权项会被网关三方交集拦截。返回 request_id。"""
        if not self.hs_id:
            raise ATHError("请先完成 handshake()")
        body = {"hs_id": self.hs_id, "client_id": self.client_id,
                "user_id": user_id, "scopes": list(scopes)}
        if pre_authorization:
            body["pre_authorization"] = pre_authorization
        status, ar = self._post("/ath/auth/request", body)
        if status != 200:
            raise ATHError("授权请求失败", status, ar)
        self.request_id = ar["request_id"]
        self.user_id = user_id
        return self.request_id

    def confirm(self, approved_scopes, confirm_credential=None):
        """用户侧确认（只同意合法项），返回三方交集后的最终权限。

        confirm_credential 为服务方就本次请求动态签发的确认凭证
        （HMAC-SHA256(确认密钥, "confirm:" + request_id + ":" + user_id)），
        经邮箱等带外通道获取；本机同源通道可不传。
        """
        if not self.request_id:
            raise ATHError("请先 request_scopes()")
        body = {"request_id": self.request_id, "approved": True,
                "scopes": list(approved_scopes)}
        if confirm_credential:
            body["confirmation_proof"] = confirm_credential
        status, pa = self._post("/ath/auth/confirm", body)
        if status != 200:
            raise ATHError("授权确认失败", status, pa)
        self.final_scopes = pa.get("scope_intersection", {}).get("final", [])
        return self.final_scopes

    # ---- 步骤 9：令牌 ----
    def get_token(self):
        """凭 request_id 换取访问令牌（TTL 3600s，自动缓存）。"""
        if self._token and time.time() < self._token_exp - 30:
            return self._token
        if not self.request_id:
            raise ATHError("请先完成授权确认")
        status, tr = self._post("/ath/token", {"request_id": self.request_id})
        if status != 200 or not tr.get("access_token", "").startswith("ath_"):
            raise ATHError("令牌颁发失败", status, tr)
        self._token = tr["access_token"]
        self._token_exp = time.time() + int(tr.get("expires_in", 3600))
        return self._token

    # ---- 受保护访问与吊销 ----
    def protected(self, path):
        """带令牌访问受保护端点（如 /ath/protected/ping）。"""
        token = self.get_token()
        status, resp = self._get(path, {"Authorization": "Bearer " + token})
        if status != 200:
            raise ATHError("受保护访问失败", status, resp)
        return resp

    def revoke(self):
        """吊销当前令牌；吊销后令牌立即失效。"""
        if not self._token:
            return
        self._post("/ath/token/revoke", {}, {"Authorization": "Bearer " + self._token})
        self._token = None
        self._token_exp = 0.0

    # ---- 便捷：一步建立可信会话 ----
    def trusted_session(self, scopes, user_id, confirm_credential=None):
        """发现 → 握手 → 授权请求 → 确认 → 令牌，返回 (token, final_scopes)。

        confirm_credential 为服务方就本次请求动态签发的确认凭证；
        公网网关必填，本机同源通道如未启用确认凭证校验可省略。
        """
        self.discover()
        self.handshake()
        self.request_scopes(scopes, user_id)
        self.confirm(scopes, confirm_credential=confirm_credential)
        return self.get_token(), self.final_scopes
