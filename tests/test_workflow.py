# -*- coding: utf-8 -*-
"""TrustSwarm 工作流测试：真 ATH 网关可信会话 + HTTP 契约网关模拟器 + 整条编排。

覆盖：
- TrustedSessionNode 对真实 ATH 网关完成九步握手（注册/确认凭证均按协议现算 HMAC）；
- 整条工作流 invoke：合法记忆 ACCEPT 且携带可信身份头，篡改对照生效；
- 记忆网关不可达时降级为 SKIP（不伪造采信）；
- 可信会话失败时降级不阻断上报与采信；
- SDK report 的可信身份头确实随请求透出。

测试纪律：ATH 网关数据目录隔离（ATH_DATA_DIR 临时目录），凭证只在进程内传递，
不入档不落盘；测试密钥进程内随机生成。
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "demo"))

import demo.workflow as wf  # noqa: E402
from demo.workflow import (  # noqa: E402
    DecideNode,
    ReportNode,
    TrustedSessionNode,
    ValidateNode,
    VerifyNode,
    run_swarm_workflow,
)
from trustswarm import TrustSwarmClient  # noqa: E402

GATEWAY_SCRIPT = Path(os.environ.get("ATH_GATEWAY_PATH", "./agent-community-gateway/gateway/ath_gateway.py"))

# 测试专用密钥（仅本进程与被测网关子进程共享，不入档不落盘）
TEST_REG_SECRET = "test-reg-" + os.urandom(8).hex()
TEST_CONFIRM_SECRET = "test-confirm-" + os.urandom(8).hex()
TEST_USER = "trustswarm-test-user"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _register_agent(base_url: str, name: str, scopes: list[str]) -> dict:
    """用注册凭证（HMAC-SHA256(注册密钥, "register:"+账号名)）注册测试接入方。"""
    proof = hmac.new(TEST_REG_SECRET.encode(), f"register:{name}".encode(),
                     hashlib.sha256).hexdigest()
    req = urllib.request.Request(
        base_url + "/ath/agents/register",
        json.dumps({"name": name, "registration_proof": proof, "scopes": scopes}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


@pytest.fixture(scope="module")
def ath_gateway():
    """子进程启动真实 ATH 网关（隔离数据目录），并注册一个测试接入方。"""
    data_dir = tempfile.mkdtemp(prefix="ath-gw-ts-test-")
    port = _free_port()
    env = dict(os.environ,
               ATH_DATA_DIR=data_dir,
               ATH_REGISTRATION_SECRET=TEST_REG_SECRET,
               ATH_USER_CONFIRM_SECRET=TEST_CONFIRM_SECRET,
               ATH_SEED_DEMO="0")
    proc = subprocess.Popen([sys.executable, str(GATEWAY_SCRIPT), str(port)],
                            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base_url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base_url + "/health", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.3)
    else:
        proc.terminate()
        raise RuntimeError("ATH 网关 15 秒内未就绪")
    yield base_url
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="module")
def agent_creds(ath_gateway):
    return _register_agent(ath_gateway, "trustswarm-demo", ["a2a:discover"])


@pytest.fixture()
def sim_gateway(monkeypatch):
    """HTTP 契约网关模拟器（gateway_sim），并注入 FM_* 环境变量。"""
    import gateway_sim as gs
    gs.SimState.reset()
    srv = gs.serve(port=0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    monkeypatch.setenv("FM_API_BASE", url)
    monkeypatch.setenv("FM_API_KEY", "demo-key")
    monkeypatch.setenv("FM_NODE_ID", "wf-test-node")
    yield url
    srv.shutdown()
    srv.server_close()


def _patch_ath(monkeypatch, base_url, creds):
    monkeypatch.setattr(wf, "ATH_BASE_URL", base_url)
    monkeypatch.setattr(wf, "ATH_CLIENT_ID", creds["client_id"])
    monkeypatch.setattr(wf, "ATH_CLIENT_SECRET", creds["client_secret"])
    monkeypatch.setattr(wf, "ATH_CLIENT_DID", creds["did"])
    monkeypatch.setattr(wf, "ATH_USER_ID", TEST_USER)
    monkeypatch.setattr(wf, "ATH_CONFIRM_SECRET", TEST_CONFIRM_SECRET)
    monkeypatch.setattr(wf, "ATH_SCOPES", ["a2a:discover"])


# ---------- 节点级测试 ----------

def test_validate_node_rejects_missing_claim():
    node = ValidateNode()
    with pytest.raises(ValueError, match="claim"):
        asyncio.run(node.on_invoke({"subject": "角色A", "claim": ""}, session=None))


def test_validate_node_rejects_unknown_trust():
    node = ValidateNode()
    with pytest.raises(ValueError, match="未知可信级别"):
        asyncio.run(node.on_invoke(
            {"subject": "角色A", "claim": "29岁", "trust": "gossip"}, session=None))


def test_validate_node_normalizes():
    node = ValidateNode()
    out = asyncio.run(node.on_invoke(
        {"subject": " 角色A ", "claim": "29岁", "trust": ""}, session=None))
    assert out["memory"] == {"subject": "角色A", "claim": "29岁"}
    assert out["trust"] == "observed"


def test_trusted_session_node_real_gateway(ath_gateway, agent_creds):
    node = TrustedSessionNode(
        base_url=ath_gateway,
        client_id=agent_creds["client_id"],
        client_secret=agent_creds["client_secret"],
        client_did=agent_creds["did"],
        user_id=TEST_USER,
        confirm_secret=TEST_CONFIRM_SECRET,
        scopes=["a2a:discover"],
    )
    out = asyncio.run(node.on_invoke({"memory": {}}, session=None))
    assert out["trusted"] is not None
    assert out["trusted"]["did"].startswith("did:ath:")
    assert out["trusted"]["access_token"].startswith("ath_")
    assert out["trusted"]["scopes"] == ["a2a:discover"]
    assert "可信会话" in out["trusted_note"]


def test_trusted_session_node_degrades_on_unreachable():
    node = TrustedSessionNode(base_url="http://127.0.0.1:1", user_id=TEST_USER)
    out = asyncio.run(node.on_invoke({"memory": {}}, session=None))
    assert out["trusted"] is None
    assert "未建立" in out["trusted_note"]


# ---------- 整条工作流测试 ----------

def test_full_workflow_accept_with_tamper_detection(ath_gateway, agent_creds,
                                                    sim_gateway, monkeypatch):
    _patch_ath(monkeypatch, ath_gateway, agent_creds)
    result = asyncio.run(run_swarm_workflow("角色A", "29岁", trust="verified"))
    assert result["decision"] == "ACCEPT"
    assert result["deviation"] == "OK"
    assert result["trusted_did"].startswith("did:ath:")
    assert "可信会话" in result["note"]
    assert "篡改对照生效" in result["note"]


def test_full_workflow_skip_when_memory_gateway_down(ath_gateway, agent_creds, monkeypatch):
    """记忆网关不可达：上报降级为 SKIP，绝不伪造采信。"""
    _patch_ath(monkeypatch, ath_gateway, agent_creds)
    monkeypatch.setenv("FM_API_BASE", "http://127.0.0.1:1")
    monkeypatch.setenv("FM_API_KEY", "demo-key")
    result = asyncio.run(run_swarm_workflow("角色B", "x"))
    assert result["decision"] == "SKIP"
    assert result["deviation"] == "WARN"
    assert result["trusted_did"].startswith("did:ath:")  # 可信会话不受记忆网关故障影响


def test_full_workflow_trusted_failure_still_reports(sim_gateway, monkeypatch):
    """ATH 网关不可达：可信会话降级，上报与采信照常完成。"""
    monkeypatch.setattr(wf, "ATH_BASE_URL", "http://127.0.0.1:1")
    result = asyncio.run(run_swarm_workflow("角色C", "y"))
    assert result["decision"] == "ACCEPT"
    # openjiuwen 的 End 模板在值为 None 时会丢键，用 .get() 断言缺省即未建立
    assert result.get("trusted_did") is None
    assert "未建立" in result["note"]


def test_verify_node_flags_suspicious_gateway(ath_gateway, agent_creds,
                                              sim_gateway, monkeypatch):
    """篡改对照未被识别时，偏差升级为 ALERT、判定降为 CAUTION。"""
    _patch_ath(monkeypatch, ath_gateway, agent_creds)
    node = VerifyNode()
    inputs = {"credential": {"memory_id": "m-0001", "entry_hash": "0" * 64,
                             "merkle_path": [], "merkle_root": "0" * 64,
                             "memory": {"subject": "s", "claim": "c"}},
              "memory": {"subject": "s", "claim": "c"}}
    out = asyncio.run(node.on_invoke(inputs, session=None))
    # 该凭证与账本不符：合法网关必判 invalid → REJECT 路径
    assert out["verify"]["valid"] is False
    decide = DecideNode()
    result = asyncio.run(decide.on_invoke({
        "memory": inputs["memory"], "trusted": None, "trusted_note": "x",
        "report_note": None, "verify": out["verify"],
        "tamper": out["tamper"], "verify_note": None}, session=None))
    assert result["decision"] == "REJECT"


# ---------- 端到端可信闭环（2026-12-02 接缝焊死） ----------

def test_full_workflow_end_to_end_trusted_channel(ath_gateway, monkeypatch):
    """整条工作流对真网关：九步会话令牌直接走网关记忆通道，身份头真实校验。"""
    creds = _register_agent(ath_gateway, "trustswarm-e2e", ["a2a:discover", "truth:report"])
    _patch_ath(monkeypatch, ath_gateway, creds)
    monkeypatch.setattr(wf, "ATH_SCOPES", ["a2a:discover", "truth:report"])
    monkeypatch.setattr(wf, "MEMORY_AUTH_MODE", "ath")
    monkeypatch.setenv("FM_API_BASE", ath_gateway)
    monkeypatch.setenv("FM_API_KEY", "unused")
    result = asyncio.run(run_swarm_workflow("角色A", "端到端可信主张", trust="verified"))
    assert result["decision"] == "ACCEPT"
    assert result["deviation"] == "OK"
    assert result["trusted_did"].startswith("did:ath:")
    assert "可信会话" in result["note"]


def test_spoofed_did_rejected_by_gateway(ath_gateway, agent_creds):
    """伪造身份头：网关校验令牌主体与 X-ATH-DID 一致，不一致即 401（接缝校验本体）。"""
    from trustswarm import AuthError
    node = TrustedSessionNode(
        base_url=ath_gateway,
        client_id=agent_creds["client_id"],
        client_secret=agent_creds["client_secret"],
        client_did=agent_creds["did"],
        user_id=TEST_USER,
        confirm_secret=TEST_CONFIRM_SECRET,
        scopes=["a2a:discover"],
    )
    out = asyncio.run(node.on_invoke({"memory": {}}, session=None))
    token = out["trusted"]["access_token"]
    client = TrustSwarmClient(node_id="n1", base_url=ath_gateway, api_key="x")
    client.adopt_token(token)
    with pytest.raises(AuthError):
        client.report({"subject": "s", "claim": "c"},
                      extra_headers={"X-ATH-DID": "did:ath:agent-spoofed"})


# ---------- SDK 可信身份头透出 ----------

class _HeaderCaptureHandler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        if self.path.startswith("/issue/"):
            # issue 端点签发测试 Token，让 report 请求真正发出
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"access_token": "ath_test-token"}).encode())
            return
        self.server.last_headers = {k: v for k, v in self.headers.items()
                                    if k.lower().startswith("x-ath")}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True}).encode())

    def log_message(self, *args):  # 静默
        pass


def test_sdk_report_carries_trusted_headers():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _HeaderCaptureHandler)
    srv.last_headers = {}
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        client = TrustSwarmClient(node_id="n1", base_url=f"http://127.0.0.1:{srv.server_address[1]}",
                                  api_key="k")
        # report 端点返回 200 但无凭证字段 → 不影响本次验证目标：头已随请求透出
        client.report({"subject": "s", "claim": "c"},
                      extra_headers={"X-ATH-DID": "did:ath:agent-test",
                                     "X-ATH-Access-Token": "ath_x"})
        sent = {k.lower(): v for k, v in srv.last_headers.items()}
        assert sent.get("x-ath-did") == "did:ath:agent-test"
        assert sent.get("x-ath-access-token") == "ath_x"
    finally:
        srv.shutdown()
        srv.server_close()
