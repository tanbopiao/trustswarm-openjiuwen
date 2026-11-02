#!/bin/bash
# ============================================================
# TrustSwarm-openJiuwen · 全量闭环仿真一键复现（加固版）
# 环境自检 → 全模块编译门禁 → 顺序执行全部 10 组实验
# 全程白盒内存仿真，不调用任何外部大模型 API。
# 用法：bash run_all.sh
# 加固点（2026-11-03 第一批打磨）：
#   ① Python ≥3.10 预检（联合类型语法依赖）
#   ② 全模块 py_compile 门禁，语法错误先于实验暴露
#   ③ set -euo pipefail，任何一步失败立即中断并保留退出码
#   ④ 第 10 组=落盘持久化（重启续链/落盘篡改/损坏行）
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1

step() { echo; echo "##### $1 #####"; }

# --- 环境自检 ---
step "环境自检"
if ! command -v python3 >/dev/null 2>&1; then
    echo "缺少 python3，请先安装" >&2; exit 2
fi
PYV=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
python3 - <<'EOF'
import sys
if sys.version_info < (3, 10):
    sys.exit("需要 Python ≥3.10（联合类型语法），当前 " + ".".join(map(str, sys.version_info[:2])))
EOF
echo "python3 $PYV ✓"

# --- 编译门禁 ---
step "编译门禁：全部模块 py_compile"
python3 -m py_compile \
    demo/memory_gateway.py demo/arbiter.py demo/patrol.py demo/trace.py \
    demo/audit_log.py demo/explanation_ledger.py demo/lifecycle.py \
    demo/agents/common.py demo/agents/researcher.py demo/agents/writer.py demo/agents/auditor.py \
    demo/experiments/exp1_fault_propagation.py demo/experiments/exp2_feedback_noise.py \
    demo/experiments/exp3_governed_evolution.py demo/experiments/exp4_zero_trust.py \
    demo/experiments/exp5_cost_comparison.py demo/experiments/exp5_offline_fallback.py \
    demo/experiments/exp6_lifecycle.py demo/experiments/exp7_axiomgate_arbiter.py \
    demo/experiments/exp8_patrol.py demo/experiments/exp9_http_contract.py \
    demo/experiments/exp10_persistence.py
echo "全模块编译通过 ✓"

# --- 10 组闭环实验 ---
step "exp1 基础主链路：Researcher→Writer→Auditor 三Agent协同（上轮故障传播基线）"
python3 demo/experiments/exp1_fault_propagation.py

step "exp2 篡改注入检测：链式哈希 + auditor 篡改检测触发 FAIL"
python3 demo/experiments/exp2_feedback_noise.py

step "exp3 权限域零信任：作用域越权 / 来源白名单拦截"
python3 demo/experiments/exp4_zero_trust.py

step "exp4 演进门控：diff + 回滚锚点 + 演进凭证"
python3 demo/experiments/exp3_governed_evolution.py

step "exp5 离线降级：FM_API_BASE 不可达 → 统一 SKIP"
python3 demo/experiments/exp5_offline_fallback.py

step "exp6 生命周期状态机：fresh / active / stale / archived"
python3 demo/experiments/exp6_lifecycle.py

step "exp7 AxiomGate 轻量裁决器：schema校验 + 放行/告警/阻断三态"
python3 demo/experiments/exp7_axiomgate_arbiter.py

step "exp8 自主巡检脉冲：老化分 + 防抖 + 归档建议"
python3 demo/experiments/exp8_patrol.py

step "exp9 真实 HTTP 契约仿真：基座三 Agent 走真网络链路（增量合并件）"
python3 demo/experiments/exp9_http_contract.py

step "exp10 落盘持久化：跨进程重启续链 + 落盘篡改检出 + 损坏行防护（第一批打磨件）"
python3 demo/experiments/exp10_persistence.py

echo
echo "=========================================================="
echo " 全部 10 组闭环仿真执行完毕（正向/异常/离线/HTTP契约/持久化全覆盖）"
echo "=========================================================="
