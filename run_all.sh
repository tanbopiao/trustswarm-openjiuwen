#!/bin/bash
# ============================================================
# TrustSwarm-openJiuwen · 全量闭环仿真一键复现
# 环境自检 → 全模块编译门禁 → unittest 门禁 → 10 组实验顺序执行
# 全程白盒内存仿真，不调用任何外部大模型 API。
# 用法：bash run_all.sh
# 加固点：
#   ① Python ≥3.10 预检
#   ② 全模块 py_compile 门禁（demo / trustswarm / tests）
#   ③ unittest 门禁（Merkle / 网关 / HTTP / SDK）
#   ④ set -euo pipefail，任何一步失败立即中断并保留退出码
#   ⑤ PYTHONPYCACHEPREFIX 指向临时目录，运行后不污染工作树
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"
PYCACHE="$(mktemp -d)"
export PYTHONPYCACHEPREFIX="$PYCACHE"
export PYTHONDONTWRITEBYTECODE=1
trap 'rm -rf "$PYCACHE"' EXIT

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
step "编译门禁：demo / trustswarm / tests 全模块 py_compile"
python3 -m py_compile \
    demo/*.py demo/agents/*.py demo/experiments/*.py trustswarm/*.py tests/*.py
echo "全模块编译通过 ✓"

# --- 单元测试门禁 ---
step "单元测试门禁：Merkle / 内存网关 / HTTP 契约 / SDK"
python3 -m unittest discover -s tests -q
echo "单元测试通过 ✓"

# --- 10 组闭环实验 ---
step "exp1 基础主链路：Researcher→Writer→Auditor 三 Agent 协同"
python3 demo/experiments/exp1_fault_propagation.py

step "exp2 反馈噪声过滤：恶意/错误反馈判为噪声，不触发演进"
python3 demo/experiments/exp2_feedback_noise.py

step "exp3 受控演进：diff + 触发依据 + 演进凭证 + 回滚点"
python3 demo/experiments/exp3_governed_evolution.py

step "exp4 权限域零信任：作用域越权 / 来源白名单拦截"
python3 demo/experiments/exp4_zero_trust.py

step "exp5 成本对比 + 离线降级：记忆复用估算 / 网关不可达统一 SKIP"
python3 demo/experiments/exp5_cost_comparison.py
python3 demo/experiments/exp5_offline_fallback.py

step "exp6 生命周期状态机：fresh / active / stale / archived"
python3 demo/experiments/exp6_lifecycle.py

step "exp7 AxiomGate 轻量裁决器：schema 校验 + 放行/告警/阻断三态"
python3 demo/experiments/exp7_axiomgate_arbiter.py

step "exp8 自主巡检脉冲：老化分 + 防抖 + 归档建议"
python3 demo/experiments/exp8_patrol.py

step "exp9 真实 HTTP 契约仿真：基座三 Agent 走真网络链路"
python3 demo/experiments/exp9_http_contract.py

step "exp10 落盘持久化：跨进程重启续链 + 落盘篡改检出 + 损坏行防护"
python3 demo/experiments/exp10_persistence.py

echo
echo "=========================================================="
echo " 全部门禁 + 10 组闭环仿真执行完毕（正向/异常/离线/HTTP契约/持久化）"
echo "=========================================================="