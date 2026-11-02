#!/bin/bash
# ============================================================
# TrustSwarm-openJiuwen · 第二轮内存闭环仿真一键复现
# 拉起内存 A2A 网关 → 顺序执行全部 8 组实验 → 关闭网关
# 全程白盒内存仿真，不调用任何外部大模型 API。
# 用法：bash run_all.sh
# ============================================================
set -e
cd "$(dirname "$0")"
echo "=========================================================="
echo " TrustSwarm-openJiuwen · 第二轮内存闭环仿真（白盒）"
echo "=========================================================="

step() { echo; echo "##### $1 #####"; }

# --- 拉网关（内存模拟器自检，含日志分级/trace_id/统一JSON schema）---
step "网关自检：memory_gateway（日志分级 + trace_id + 统一schema + 篡改/权限/降级）"
python3 demo/memory_gateway.py

# --- 8 组闭环实验 ---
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

# --- 关网关（内存模拟器，无需显式关闭；此处打印结束标记）---
echo
echo "=========================================================="
echo " 全部 9 组闭环仿真执行完毕（正向/异常/离线/HTTP契约全覆盖）"
echo "=========================================================="
