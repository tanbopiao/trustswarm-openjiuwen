#!/usr/bin/env bash
# ============================================================
# TrustSwarm DEMO · 一键复现脚本（run_all.sh）
# 模式一（默认）：拉起内存网关模拟器 → 主链路 + 全部 8 组实验 → 收网关
# 模式二：bash run_all.sh --offline   离线降级模式（不拉网关，验证 SKIP 分支）
# ============================================================
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
MODE="${1:-sim}"
PY="${PYTHON:-python3}"

PIDS=()
cleanup() {
  for p in "${PIDS[@]:-}"; do kill "$p" 2>/dev/null; done
}
trap cleanup EXIT

if [ "$MODE" = "--offline" ]; then
  echo "== [run_all] 离线降级模式：不拉网关，所有网关接口应优雅 SKIP =="
  unset FM_API_KEY FM_NODE_ID
  export FM_API_BASE="https://api.huodouai.invalid"   # 刻意不可达
else
  PORT="${FM_SIM_PORT:-8010}"
  export FM_SIM_PORT="$PORT"
  export FM_API_BASE="http://127.0.0.1:$PORT"
  export FM_API_KEY="demo-key"
  export FM_NODE_ID="demo-node-01"
  export FM_CREDENTIAL_FILE="$(mktemp -d)/ts_credential.json"
  echo "== [run_all] 拉起内存网关模拟器：$FM_API_BASE =="
  "$PY" "$HERE/demo/gateway_sim.py" &
  PIDS+=($!)
  for _ in $(seq 1 20); do
    "$PY" - "$PORT" <<'EOF' 2>/dev/null && break
import socket, sys
s = socket.socket(); s.settimeout(0.3)
sys.exit(0 if s.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0 else 1)
EOF
    sleep 0.3
  done
fi

STEPS=(
  "demo/agents/researcher.py:①主链路-Researcher"
  "demo/agents/writer.py:②主链路-Writer"
  "demo/agents/auditor.py:③主链路-Auditor"
  "demo/experiments/exp1_fault_propagation.py:④exp1-故障传播"
  "demo/experiments/exp2_feedback_noise.py:⑤exp2-反馈噪声"
  "demo/experiments/exp3_governed_evolution.py:⑥exp3-受控演进"
  "demo/experiments/exp4_zero_trust.py:⑦exp4-零信任"
  "demo/experiments/exp5_cost_comparison.py:⑧exp5-成本对比"
  "demo/experiments/exp6_lifecycle.py:⑨exp6-生命周期"
  "demo/experiments/exp7_arbiter_governance.py:⑩exp7-轻量裁决"
  "demo/experiments/exp8_patrol_pulse.py:⑪exp8-巡检脉冲"
)

FAILED=()
for step in "${STEPS[@]}"; do
  path="${step%%:*}"; label="${step#*:}"
  echo; echo "== [run_all] $label =="
  if ! "$PY" "$HERE/$path"; then
    FAILED+=("$label")
    echo "== [run_all] $label 失败 =="
  fi
done

echo; echo "=============================================="
if [ ${#FAILED[@]} -eq 0 ]; then
  echo "== [run_all] 全部通过 ✅（模式：$MODE）"
else
  echo "== [run_all] 失败项：${FAILED[*]} ❌"
  exit 1
fi
