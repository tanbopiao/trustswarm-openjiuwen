# -*- coding: utf-8 -*-
"""exp5 · 成本对比：记忆复用 vs 全上下文传递（估算，DEMO 阶段以实测回填）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 估算参数（可由环境变量覆盖）
CTX_TOKENS = int(os.environ.get("TS_CTX_TOKENS", "4000"))   # 每轮全量上下文
MEM_TOKENS = int(os.environ.get("TS_MEM_TOKENS", "160"))    # 单条可复用记忆摘要
ROUNDS = int(os.environ.get("TS_ROUNDS", "3"))              # 协作轮次
AGENTS = int(os.environ.get("TS_AGENTS", "3"))              # Agent 数


def main() -> None:
    print("[exp5] 成本对比实验（估算口径，需 DEMO 阶段实测回填）")
    full = CTX_TOKENS * ROUNDS * AGENTS
    reused = MEM_TOKENS * ROUNDS + CTX_TOKENS  # 首轮建上下文 + 后续记忆复用
    saved = full - reused
    ratio = saved / full * 100 if full else 0

    print(f"[exp5] 全上下文传递：{CTX_TOKENS}×{ROUNDS}轮×{AGENTS}Agent = {full} tokens")
    print(f"[exp5] 记忆复用策略：{CTX_TOKENS}+{MEM_TOKENS}×{ROUNDS} = {reused} tokens")
    print(f"[exp5] 预计节省：{saved} tokens（{ratio:.1f}%）")

    if ratio < 30:
        print("[exp5] 提示：当前参数下节省未达 30%，可调整摘要粒度或轮次")
    else:
        print("[exp5] 结论：记忆复用显著降低 Token 消耗 ✅")
    print("[exp5] 注意：以上为估算值，DEMO 阶段用真实任务 A/B 数据回填")


if __name__ == "__main__":
    main()