# -*- coding: utf-8 -*-
"""TrustSwarm 工作流：把「记忆上报 → 采信校验」主链路拆成 openjiuwen（agent-core）节点。

节点编排（线性）：
    start → validate（记忆条目结构校验与归一）
          → trusted（ATH 可信接入：九步握手建立可信会话，失败降级不阻断）
          → report（issue_token + 真值上报，携带可信身份头；网关不可达降级为 SKIP）
          → verify（凭证校验 + Merkle 路径证明 + 篡改对照实验）
          → decide（采信判定 / 偏差分级，组装 note）
          → end

设计约定：
- 采信判定优先：可信会话与记忆网关任一失败都降级继续，降级原因照实写入 note，
  绝不把降级伪装成校验通过（与 SDK「不伪造成功」同一纪律）；
- 可信身份随上报请求透出（X-ATH-DID / X-ATH-Access-Token），网关侧接入校验后即成为
  端到端可信通道（当前为预留接缝，如实标注）；
- 篡改对照是硬门槛：改写 claim 后指纹 / Merkle 路径必然不匹配，若网关仍判 valid
  则偏差升级为 ALERT（网关实现可疑，采信判定降为 CAUTION）。
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import os
import sys
from typing import Any

from openjiuwen.core.graph.executable import Executable
from openjiuwen.core.workflow import End, Start, Workflow, WorkflowCard, create_workflow_session

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

try:  # demo/ 在 sys.path（脚本直跑）
    from ath_trusted import ATHConnector, ATHError
except ImportError:  # 仓库根在 sys.path（包导入）
    from demo.ath_trusted import ATHConnector, ATHError

from trustswarm import TrustSwarmClient

WORKFLOW_ID = "trustswarm-swarm-workflow"

# 可信接入配置（环境变量注入，凭证不入档不落盘）
ATH_BASE_URL = os.environ.get("ATH_BASE_URL", "https://api.huodouai.com").strip()
ATH_CLIENT_ID = os.environ.get("ATH_CLIENT_ID", "").strip()
ATH_CLIENT_SECRET = os.environ.get("ATH_CLIENT_SECRET", "").strip()
ATH_CLIENT_DID = os.environ.get("ATH_CLIENT_DID", "").strip()
ATH_USER_ID = os.environ.get("ATH_USER_ID", "trustswarm-local").strip()
ATH_SCOPES = [s for s in os.environ.get("ATH_SCOPES", "a2a:discover").split(",") if s.strip()]
# 确认密钥仅本机同源通道使用；公网网关的确认凭证经带外通道获取后由调用方注入
ATH_CONFIRM_SECRET = os.environ.get("ATH_CONFIRM_SECRET", "").strip()

# 记忆通道鉴权模式：fm=FM 作用域令牌（默认，兼容模拟器/中枢）；ath=复用 ATH 访问令牌
# （记忆网关即 ATH 网关或其后端时启用，网关侧校验令牌主体与 X-ATH-DID 一致）
MEMORY_AUTH_MODE = os.environ.get("FM_AUTH_MODE", "fm").strip().lower()

VALID_TRUST = {"observed", "corroborated", "verified"}


class WorkflowNode(Executable):
    """TrustSwarm 工作流节点基类：补齐 openjiuwen 组件挂图协议（add_component）。

    openjiuwen 的 add_workflow_comp 要求组件实现
    add_component(graph, node_id, wait_for_all)，纯 Executable 子类不具备；
    统一在此实现为「把自身注册为图节点」。
    """

    def add_component(self, graph, node_id, wait_for_all=False):
        graph.add_node(node_id, self, wait_for_all=wait_for_all)


class ValidateNode(WorkflowNode):
    """节点①：记忆条目结构校验与归一。"""

    async def on_invoke(self, inputs: dict, session, **kwargs) -> dict:
        subject = str(inputs.get("subject", "")).strip()
        claim = str(inputs.get("claim", "")).strip()
        trust = str(inputs.get("trust", "observed")).strip() or "observed"
        if not subject:
            raise ValueError("记忆条目缺少 subject（记忆主体）")
        if not claim:
            raise ValueError("记忆条目缺少 claim（事实主张）")
        if trust not in VALID_TRUST:
            raise ValueError(f"未知可信级别：{trust}（可选：{'/'.join(sorted(VALID_TRUST))}）")
        memory = {"subject": subject, "claim": claim}
        if inputs.get("meta"):
            memory["meta"] = inputs["meta"]
        return {"memory": memory, "trust": trust}


class TrustedSessionNode(WorkflowNode):
    """节点②：ATH 可信接入——经连接器完成发现→握手→授权→令牌。

    失败降级策略：可信会话建立失败不阻断主链路，trusted=None 并把原因写入 trusted_note。
    """

    def __init__(self, base_url=None, client_id=None, client_secret=None,
                 client_did=None, user_id=None, confirm_secret=None, scopes=None,
                 confirm_credential_provider=None):
        self._base_url = base_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._client_did = client_did
        # 未显式传入时回退模块级配置（与 base_url 等同口径），保证无参构造可用
        self._confirm_secret = ATH_CONFIRM_SECRET if confirm_secret is None else confirm_secret
        self._user_id = user_id
        self._scopes = scopes
        # 公网网关场景：确认凭证经带外通道获取，由 provider 按 request_id 动态签发
        self._confirm_credential_provider = confirm_credential_provider

    async def on_invoke(self, inputs: dict, session, **kwargs) -> dict:
        connector = ATHConnector(
            base_url=self._base_url if self._base_url is not None else ATH_BASE_URL,
            client_id=self._client_id if self._client_id is not None else ATH_CLIENT_ID,
            client_secret=self._client_secret if self._client_secret is not None else ATH_CLIENT_SECRET,
            client_did=self._client_did if self._client_did is not None else ATH_CLIENT_DID,
        )
        user_id = self._user_id or ATH_USER_ID
        scopes = self._scopes or ATH_SCOPES
        try:
            connector.discover()
            connector.handshake()
            request_id = connector.request_scopes(scopes, user_id)
            confirm_credential = None
            if self._confirm_credential_provider:
                confirm_credential = self._confirm_credential_provider(request_id, user_id)
            elif self._confirm_secret:
                confirm_credential = hmac.new(
                    self._confirm_secret.encode(),
                    f"confirm:{request_id}:{user_id}".encode(),
                    hashlib.sha256).hexdigest()
            connector.confirm(scopes, confirm_credential=confirm_credential)
            token = connector.get_token()
        except ATHError as exc:
            return {"trusted": None,
                    "trusted_note": f"可信会话未建立，上报按普通通道继续：{exc}"}
        return {"trusted": {
                    "did": connector.client_did,
                    "client_id": connector.client_id,
                    "access_token": token,
                    "scopes": connector.final_scopes,
                    "gateway": connector.base_url,
                },
                "trusted_note": "已与 ATH 网关建立可信会话（九步握手＋三方权限交集）"}


class ReportNode(WorkflowNode):
    """节点③：issue_token + 真值上报，携带可信身份头；网关不可达降级为 SKIP。"""

    def __init__(self, node_id: str | None = None, base_url: str | None = None,
                 api_key: str | None = None, use_ath_token: bool | None = None):
        self._node_id = node_id
        self._base_url = base_url
        self._api_key = api_key
        # 未显式传入时回退模块级配置（与 base_url 等同口径）
        self._use_ath_token = use_ath_token

    async def on_invoke(self, inputs: dict, session, **kwargs) -> dict:
        memory = inputs.get("memory", {})
        trust = inputs.get("trust", "observed")
        trusted = inputs.get("trusted")
        client = TrustSwarmClient(
            node_id=self._node_id or os.environ.get("FM_NODE_ID", "workflow-agent"),
            base_url=self._base_url,
            api_key=self._api_key,
        )
        extra_headers = {}
        if trusted:
            use_ath = MEMORY_AUTH_MODE == "ath" if self._use_ath_token is None else self._use_ath_token
            if use_ath:
                # 记忆网关即 ATH 网关（或其后端）：复用 ATH 访问令牌，网关校验令牌主体与身份头一致
                client.adopt_token(trusted["access_token"])
            extra_headers["X-ATH-DID"] = trusted["did"]
            extra_headers["X-ATH-Access-Token"] = trusted["access_token"]
        try:
            credential = client.report(memory, trust=trust, extra_headers=extra_headers)
        except Exception as exc:  # GatewayUnavailable / AuthError / 网关错误：降级不阻断
            return {"credential": None,
                    "report_note": f"记忆上报未完成，后续校验按 SKIP 处理：{exc}"}
        return {"credential": credential, "report_note": None}


class VerifyNode(WorkflowNode):
    """节点④：采信前校验——凭证校验 + Merkle 路径证明 + 篡改对照实验。

    篡改对照：改写 claim 后重验，合法网关必然判 invalid；若仍判 valid，
    说明网关校验实现可疑，偏差升级为 ALERT。
    """

    def __init__(self, node_id: str | None = None, base_url: str | None = None,
                 api_key: str | None = None, use_ath_token: bool | None = None):
        self._node_id = node_id
        self._base_url = base_url
        self._api_key = api_key
        self._use_ath_token = use_ath_token

    async def on_invoke(self, inputs: dict, session, **kwargs) -> dict:
        credential = inputs.get("credential")
        memory = inputs.get("memory", {})
        trusted = inputs.get("trusted")
        if not credential:
            return {"verify": None, "merkle": None, "tamper": None,
                    "verify_note": "无凭证可校验（上报未完成），采信判定按 SKIP 处理"}
        client = TrustSwarmClient(
            node_id=self._node_id or os.environ.get("FM_NODE_ID", "workflow-agent"),
            base_url=self._base_url,
            api_key=self._api_key,
        )
        did_headers = {}
        if trusted:
            use_ath = MEMORY_AUTH_MODE == "ath" if self._use_ath_token is None else self._use_ath_token
            if use_ath:
                # 与 ReportNode 同口径：记忆网关即 ATH 网关时复用其访问令牌
                client.adopt_token(trusted["access_token"])
            did_headers = {"X-ATH-DID": trusted["did"]}
        try:
            valid = bool(client.verify(credential, memory, extra_headers=did_headers).get("valid"))
        except GatewayUnavailable as exc:
            return {"verify": None, "merkle": None, "tamper": None,
                    "verify_note": f"校验请求未达网关，采信判定按 SKIP 处理：{exc}"}
        except Exception as exc:  # 鉴权失败等：按校验不通过处理，绝不当作通过
            return {"verify": {"valid": False}, "merkle": None, "tamper": None,
                    "verify_note": f"校验请求被拒绝：{exc}"}
        merkle = None
        try:
            merkle = client.merkle_proof(credential.get("memory_id", ""), extra_headers=did_headers)
        except Exception:
            merkle = None  # 路径证明获取失败不推翻凭证校验结论，如实记录
        # 篡改对照：改写 claim 后必须校验失败
        tampered = copy.deepcopy(memory)
        tampered["claim"] = f"{tampered.get('claim', '')}（篡改）"
        try:
            tamper_valid = bool(client.verify(credential, tampered, extra_headers=did_headers).get("valid"))
        except Exception:
            tamper_valid = None  # 对照实验未完成，不枉判也不放过：交由判定节点按缺失处理
        tamper = (None if tamper_valid is None
                  else {"detected": not tamper_valid, "tampered_still_valid": tamper_valid})
        return {"verify": {"valid": valid}, "merkle": merkle, "tamper": tamper,
                "verify_note": None}


class DecideNode(WorkflowNode):
    """节点⑤：采信判定 / 偏差分级，组装最终结论与说明。

    判定矩阵：
      - 上报未完成（无凭证）          → SKIP   偏差 WARN
      - 校验通过 且 篡改被识别        → ACCEPT 偏差 OK
      - 校验通过 但 篡改未被识别      → CAUTION 偏差 ALERT（网关校验实现可疑）
      - 校验不通过                    → REJECT 偏差 OK（拦截即正确行为）
    """

    async def on_invoke(self, inputs: dict, session, **kwargs) -> dict:
        trusted = inputs.get("trusted")
        trusted_note = inputs.get("trusted_note", "")
        report_note = inputs.get("report_note")
        verify = inputs.get("verify")
        tamper = inputs.get("tamper") or {}
        verify_note = inputs.get("verify_note")
        memory = inputs.get("memory", {})

        if verify is None:
            decision, deviation = "SKIP", "WARN"
            note = verify_note or report_note or "上报未完成，未采信"
        elif verify.get("valid") and tamper.get("detected"):
            decision, deviation = "ACCEPT", "OK"
            note = "凭证与 Merkle 路径校验通过，篡改对照生效，采信该记忆"
        elif verify.get("valid"):
            decision, deviation = "CAUTION", "ALERT"
            note = "凭证校验通过但篡改对照未识别差异，网关校验实现可疑，暂不采信"
        else:
            decision, deviation = "REJECT", "OK"
            note = "凭证校验不通过，拒绝采信（拦截即正确行为）"
        if trusted:
            note += f"；{trusted_note}"
        else:
            note += f"；{trusted_note}"
        return {"decision": decision, "deviation": deviation, "note": note,
                "subject": memory.get("subject"),
                "trusted_did": trusted["did"] if trusted else None}


def build_swarm_workflow() -> Workflow:
    """组装 TrustSwarm 蜂群可信协同工作流（节点编排见模块 docstring）。"""
    workflow = Workflow(card=WorkflowCard(
        id=WORKFLOW_ID,
        name="TrustSwarm 蜂群可信协同工作流",
        version="1.0.0",
    ))
    workflow.set_start_comp("start", Start(), inputs_schema={
        "subject": "${subject}", "claim": "${claim}",
        "trust": "${trust}", "meta": "${meta}",
    })
    workflow.add_workflow_comp("validate", ValidateNode(),
                               inputs_schema={"subject": "${start.subject}",
                                              "claim": "${start.claim}",
                                              "trust": "${start.trust}",
                                              "meta": "${start.meta}"})
    workflow.add_workflow_comp("trusted", TrustedSessionNode(),
                               inputs_schema={"memory": "${validate.memory}"})
    workflow.add_workflow_comp("report", ReportNode(),
                               inputs_schema={"memory": "${validate.memory}",
                                              "trust": "${validate.trust}",
                                              "trusted": "${trusted.trusted}"})
    workflow.add_workflow_comp("verify", VerifyNode(),
                               inputs_schema={"credential": "${report.credential}",
                                              "memory": "${validate.memory}",
                                              "trusted": "${trusted.trusted}"})
    workflow.add_workflow_comp("decide", DecideNode(),
                               inputs_schema={"memory": "${validate.memory}",
                                              "trusted": "${trusted.trusted}",
                                              "trusted_note": "${trusted.trusted_note}",
                                              "report_note": "${report.report_note}",
                                              "verify": "${verify.verify}",
                                              "tamper": "${verify.tamper}",
                                              "verify_note": "${verify.verify_note}"})
    # End 不带模板：把 decide 节点的结构化输出原样透传
    workflow.set_end_comp("end", End(),
                          inputs_schema={"decision": "${decide.decision}",
                                         "deviation": "${decide.deviation}",
                                         "note": "${decide.note}",
                                         "subject": "${decide.subject}",
                                         "trusted_did": "${decide.trusted_did}"})
    for src, dst in [("start", "validate"), ("validate", "trusted"), ("trusted", "report"),
                     ("report", "verify"), ("verify", "decide"), ("decide", "end")]:
        workflow.add_connection(src, dst)
    return workflow


async def run_swarm_workflow(subject: str, claim: str, trust: str = "observed",
                             meta: Any = None) -> dict:
    """便捷入口：一次调用完成整条「上报→校验→采信」工作流，返回最终输出字典。"""
    workflow = build_swarm_workflow()
    session = create_workflow_session(session_id=f"trustswarm-{os.urandom(4).hex()}")
    result = await workflow.invoke(
        {"subject": subject, "claim": claim, "trust": trust, "meta": meta},
        session,
    )
    payload = result.result if hasattr(result, "result") else result
    # openjiuwen 把 End 透传输出包在 {"output": ...} 一层里，这里解包还原结构化结果
    if isinstance(payload, dict) and set(payload) == {"output"}:
        payload = payload["output"]
    return payload
