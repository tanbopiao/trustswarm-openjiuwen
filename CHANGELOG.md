# Changelog

本仓库遵循「只增不覆盖」：基座契约不动，增强全部为新增文件。

## [v0.2.0-enhancement] 2026-11-03

### 新增
- `demo/gateway_sim.py`：内存 A2A 网关模拟器（作用域 Token 签发/校验、记忆上报/查询、链式哈希凭证核验、零信任拦截）
- `demo/arbiter.py`：AxiomGate 轻量裁决器（放行/告警/阻断三态；输入 schema 结构化异常 `ArbiterInputError`；判决落解释账本）
- `demo/patrol.py`：自主巡检脉冲（纯度老化标记、归档建议防抖窗口、链式哈希断链检测）
- `demo/trace.py`：trace_id 全链路追踪与统一返回体信封
- `demo/audit_log.py`：分级审计日志（INFO/TRUST_PASS/TRUST_FAIL/ALERT/DENY，JSON Lines）
- `demo/experiments/exp7_arbiter_governance.py`：裁决器三态 + 结构化异常实验
- `demo/experiments/exp8_patrol_pulse.py`：老化/防抖/断链实验
- `run_all.sh`：一键复现（内存网关仿真模式 / `--offline` 离线降级模式）
- `docs/simulation_report.md`：第二轮内存闭环仿真复测报告（8 组用例实测全过）

### 实测
- `bash run_all.sh` 11 组步骤全过；`bash run_all.sh --offline` 全部优雅 SKIP
- 篡改注入：合法校验 PASS、篡改校验 FAIL、巡检断链报警，三处独立检测互为冗余

### 边界（如实标注）
- 内存账本进程退出即失；生产需对接远端 Merkle-DAG 持久网关
- 注入防御为演示级关键词匹配；无真实多节点联邦同步
