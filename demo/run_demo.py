# -*- coding: utf-8 -*-
"""一键演示：Researcher → Writer → Auditor 主链路，以及五个对照实验。

用法：
  python demo/run_demo.py                 # 三 Agent 主链路
  python demo/run_demo.py --all           # 主链路 + 五个实验
  python demo/run_demo.py --experiment exp1_fault_propagation
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

EXPERIMENTS = [
    "exp1_fault_propagation",
    "exp2_feedback_noise",
    "exp3_governed_evolution",
    "exp4_zero_trust",
    "exp5_cost_comparison",
    "exp5_offline_fallback",
    "exp6_lifecycle",
    "exp7_axiomgate_arbiter",
    "exp8_patrol",
    "exp9_http_contract",
    "exp10_persistence",
]


def run_script(path: str, label: str) -> None:
    print("\n" + "=" * 62)
    print(f"[run_demo] {label}")
    r = subprocess.run([sys.executable, path])
    if r.returncode != 0:
        raise SystemExit(f"[run_demo] {label} 失败，链路终止")


def run_main_chain() -> None:
    for step in ("researcher", "writer", "auditor"):
        run_script(os.path.join(HERE, "agents", f"{step}.py"), step)


def run_experiment(name: str) -> None:
    path = os.path.join(HERE, "experiments", f"{name}.py")
    if not os.path.exists(path):
        raise SystemExit(f"[run_demo] 找不到实验：{name}")
    run_script(path, name)


def main() -> None:
    parser = argparse.ArgumentParser(description="TrustSwarm DEMO")
    parser.add_argument("--all", action="store_true", help="主链路 + 五个对照实验")
    parser.add_argument("--experiment", choices=EXPERIMENTS, help="只运行指定实验")
    args = parser.parse_args()

    if not os.environ.get("FM_API_KEY"):
        print("⚠️  未配置一次性沙箱凭据（FM_API_BASE/FM_API_KEY/FM_NODE_ID）")
        print("   将运行离线骨架：只演示流程，不伪造成功结果。")

    if args.experiment:
        run_experiment(args.experiment)
        return

    run_main_chain()
    if args.all:
        for exp in EXPERIMENTS:
            run_experiment(exp)

    print("\n✅ 完成：签发 → 上报 → 查询 → 校验（含篡改对照）")


if __name__ == "__main__":
    main()