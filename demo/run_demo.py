# -*- coding: utf-8 -*-
"""一键演示：Researcher → Writer → Auditor 全链路（目标 <3 分钟）。"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(name: str) -> None:
    print("\n" + "=" * 62)
    r = subprocess.run([sys.executable, f"{HERE}/agents/{name}.py"])
    if r.returncode != 0:
        raise SystemExit(f"[run_demo] {name} 失败，链路终止")


if __name__ == "__main__":
    if not os.environ.get("FM_API_KEY"):
        print("⚠️  请先配置一次性沙箱凭据：export FM_API_BASE/FM_API_KEY/FM_NODE_ID")
        print("    （演示后立即作废该沙箱节点凭据）")
        raise SystemExit(1)
    for step in ("researcher", "writer", "auditor"):
        run(step)
    print("\n✅ 四步主链路演示完成：签发 → 上报 → 查询 → 校验（含篡改对照）")
