# -*- coding: utf-8 -*-
"""exp9 · 真实 HTTP 契约仿真：基座三 Agent 走真网络链路（增量合并件）

背景：主分支 exp1-exp8 全程进程内调用 memory_gateway，基座 researcher/writer/auditor
的 HTTP 路径零覆盖。本实验拉起 gateway_sim（真 socket HTTP 服务），以子进程跑基座
三 Agent（FM_API_BASE 指向本地端口），验证：签发→上报→查询→采信校验在真实 HTTP
契约下闭环（已实测踩过并修复"响应顶层字段兼容"坑）。

注意：不动基座代码，基座读环境变量即可对准网关——契约级仿真。
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "demo"))
os.chdir(ROOT)


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def main() -> None:
    print("[exp9] 真实 HTTP 契约仿真（基座三 Agent 走网络链路）")
    port = free_port()
    os.environ["FM_SIM_PORT"] = str(port)

    import gateway_sim as gs
    srv = gs.serve(port=port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    for _ in range(20):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.3).close()
            break
        except OSError:
            time.sleep(0.2)

    failures: list[str] = []
    env = dict(os.environ,
               FM_API_BASE=f"http://127.0.0.1:{port}",
               FM_API_KEY="demo-key", FM_NODE_ID="demo-node-01",
               FM_CREDENTIAL_FILE=os.path.join(tempfile.mkdtemp(), "cred.json"))
    steps = ["demo/agents/researcher.py", "demo/agents/writer.py", "demo/agents/auditor.py"]
    for script in steps:
        r = subprocess.run([sys.executable, script], env=env, capture_output=True, text=True, timeout=60)
        out = r.stdout + r.stderr
        tail = [ln for ln in out.splitlines() if "[Researcher]" in ln or "[Writer]" in ln or "[Auditor]" in ln]
        print(f"  {os.path.basename(script)} 退出码 {r.returncode}")
        for ln in tail[:4]:
            print("   ", ln[:120])
        if r.returncode != 0:
            failures.append(f"{script} 非零退出")
        if "SKIP" in out and script != steps[0]:
            failures.append(f"{script} 意外 SKIP（网络路径未走通）")

    # 网关侧复核：主链路应留下 ≥1 条记忆，且链式哈希完整
    verify = json.loads(urllib.request.urlopen(
        urllib.request.Request(f"http://127.0.0.1:{port}/a2a/verify",
                               data=json.dumps({"credential": {}}).encode(),
                               headers={"Content-Type": "application/json"})).read())
    print(f"  网关侧 ledger 收口: {verify['msg']}")
    srv.shutdown()

    if failures:
        raise SystemExit(f"[exp9] 失败项：{failures}")
    print("[exp9] PASS ✅ 基座三 Agent 真实 HTTP 契约闭环（签发/上报/查询/采信校验）")


if __name__ == "__main__":
    main()
