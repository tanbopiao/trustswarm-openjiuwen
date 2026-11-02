# CHANGELOG

本文件记录 TrustSwarm-openjiuwen 作品的版本演进与变更。

## rev:007（2026-11-03）· 第二轮内存闭环仿真复测 + 作品补齐迭代

- **新增** `demo/memory_gateway.py`：内存 A2A 网关模拟器
  - 凭证签发 / 真值上报 / 链式哈希存证 / 可信核验 / 篡改检测 / 权限零信任 / 离线降级 SKIP
  - 全链路 `trace_id` + 统一 JSON 响应 schema + 分级审计日志（INFO/TRUST_PASS/TRUST_FAIL/ALERT/DENY）
- **新增** `demo/arbiter.py`：AxiomGate 轻量裁决器
  - 输入 schema 校验（空目标 / 空里程碑 / 非法权重 → 结构化异常 ArbiterSchemaError）
  - 三态裁决（放行 PASS / 告警 ALERT / 阻断 BLOCK）
- **新增** `demo/patrol.py`：自主巡检脉冲
  - 老化分 `trust_base×0.5^(age/30)+0.05×refs`
  - 防抖阈值：短时间重复扫描不重复生成归档建议
- **新增实验** `demo/experiments/`：`exp7_axiomgate_arbiter.py`、`exp8_patrol.py`、`exp5_offline_fallback.py`
- **新增** `run_all.sh`：一键复现（内存网关 + 8 组实验顺序执行）
- **新增** `docs/simulation_report.md`：仿真用例、逐项结果、边界 case、剩余短板，与 docs/08/09/10/11 串联
- **验证**：8 组闭环实验（主链路 / 篡改注入 / 权限域 / 演进门控 / 生命周期 / AxiomGate / patrol / 离线降级）本地白盒仿真全部通过
- **锚定**：父锚 `OPENJIWEN.SEED.BASELINE-DEBT-ANALYSIS-20261103-001`

## 基线（rev 之前）
- 六模块基础（swarm_orchestrator / swarm_skills / swarm_evolution / harness_rsi / kv_cache_coordinator / text_gradient_optimizer）
- 解释账本 `demo/explanation_ledger.py`（Merkle 链式哈希）
- 生命周期 `demo/lifecycle.py`（纯度衰减归档）
- 五对照实验 `demo/experiments/exp1_fault_propagation ~ exp6_lifecycle`
- docs/01-11 文档体系
