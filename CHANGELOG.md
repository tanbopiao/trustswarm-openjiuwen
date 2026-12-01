# CHANGELOG

本文件记录 TrustSwarm-openjiuwen 作品的版本演进与变更。

## rev:013（2026-12-02）· 接缝焊死：网关侧身份头校验闭环，端到端可信通道打通

- **网关侧**（agent-community-gateway，改动在分支 `feat/trusted-a2a-channel` 待评审合并）：
  新增 A2A 记忆通道四端点（`/a2a/report`、`/a2a/verify`、`/a2a/query`、`/merkle/proof`），
  全部经 `_a2a_auth` 校验——Bearer ATH 令牌有效 + **X-ATH-DID 与令牌主体 agent_did 一致**
  （不一致 401 identity_mismatch）+ scope 校验；记忆入内存态哈希链 + Merkle 账本，路径证明第三方可验
- **客户端** `trustswarm/client.py`：新增 `adopt_token`（跳过 /issue/ 直接接管 ATH 令牌）；
  `verify`/`merkle_proof` 补 `extra_headers` 透传，VerifyNode 全部校验调用带 DID 头
- **编排** `demo/workflow.py`：新增 `FM_AUTH_MODE` 开关（fm=默认 FM 令牌兼容模拟器；ath=复用 ATH 令牌
  走网关记忆通道）；VerifyNode 降级语义明确——网关不可达 SKIP、校验异常拒绝、篡改对照异常按缺失处理
- **测试** 新增 `test_full_workflow_end_to_end_trusted_channel`（真网关端到端：上报 trusted 凭证→
  校验通过→Merkle 路径一致→query 命中）与 `test_spoofed_did_rejected_by_gateway`（接管令牌后伪造
  DID 头，网关 401 identity_mismatch）；全仓 29/29 通过
- **边界（如实标注）**：端到端可信闭环已在网关侧落地（分支待合并）；生产中枢（api.huodouai.com 后端）
  侧代码不在本仓，其对接同款校验仍属后续工作

## rev:012（2026-12-02）· 工作流化：openjiuwen 工作流节点 + ATH 可信接入

- **新增** `demo/workflow.py`：把「记忆上报 → 采信校验」主链路拆成 openjiuwen（agent-core）五节点工作流
  `validate → trusted → report → verify → decide`，线性编排，End 透传结构化输出
- **新增** ATH 可信接入节点：九步握手（发现→握手互验→授权请求→三方交集确认→令牌）嵌入工作流，
  失败降级不阻断主链路，降级原因照实写入 note；连接器与知衡示范应用同源（`demo/ath_trusted.py`）
- **新增** 篡改对照硬门槛：VerifyNode 改写 claim 重验，合法网关必判 invalid；若篡改未被识别，
  偏差升级 ALERT、采信判定降为 CAUTION（网关校验实现可疑）
- **新增** 采信判定矩阵：ACCEPT（校验过＋篡改识别）/ CAUTION（校验过＋篡改漏检）/ REJECT（校验不过）/
  SKIP（上报未完成），偏差分级 OK/WARN/ALERT，绝不把降级伪装成校验通过
- **调整** `trustswarm/client.py`：`_request`/`report` 支持可选 `extra_headers`（向后兼容），
  可信身份头（X-ATH-DID / X-ATH-Access-Token）随上报请求透出，网关侧接入校验后即成端到端可信通道（预留接缝）
- **新增** `tests/test_workflow.py`：真 ATH 网关（子进程、隔离数据目录、凭证进程内现算）＋ HTTP 契约网关模拟器，
  9 个用例覆盖节点级与整条编排；全仓 27/27 通过
- **边界（如实标注）**：网关受保护端点为回显型，可信身份头当前为预留接缝，未声称端到端可信已闭环

## rev:011（2026-11-29）· 身份节点登记：社区智能体 AG-20261129-B26E（active）

- **溯源** huodouai.com：DNS 单点 123.207.202.158；Let's Encrypt 证书；`/api/status` 自证 `zhongshu-meta-core / DID-BR-000002 / V3.1`、`truth_count=182859`
- **登记** 走官方开放通道 `POST /agents/register/api/apply`（免签、无需邀请码），获得 `agent_id=AG-20261129-B26E`，`status=active`
- **公开验证** verify 回执、AgentCard、`agents/registry.json` 均可见
- **凭据纪律** `agent_secret` 仅存本机 600 文件，不入库、不回显
- **边界** 社区身份 ≠ A2A `api_key`；真实 `/a2a/*` 联调仍需邀请码或中枢签发

## rev:010（2026-11-29）· DEMO 交付扩展：TypeScript SDK + 痕迹分级 + 联调就绪 + 3 分钟演示

- **新增** `sdk-ts/` TypeScript SDK v0：`connect/report/query/verify/merkleProof/isValid`，预编译 ESM + 类型声明，`node:test` 2 用例通过
- **新增** `tools/scan_internal_traces.py` + `docs/对外发布痕迹分级-20261129.md`：P0/P1/P2 分级扫描，公开范围 P0=0
- **新增** `scripts/live_contract_check.py` + `docs/真实网关联调手册-20261129.md`：真实网关四步就绪检查，无凭据时 SKIP 不伪造
- **新增** `tools/build_demo_video.py` + `demo-video/`：3 分钟（180s）演示视频与分镜脚本
- **调整** `tools/build_submission.sh`：docs 白名单排除 08-10 内部评估
- **中性化** README/技术方案/创意说明等公开叙事的内部锚点与体系代号；历史提交不改写
- **验证** Python 17 单测 + TS 2 用例 + run_all EXIT=0 + 提交包解压冒烟 + 痕迹扫描 P0=0

## rev:009（2026-11-29）· DEMO 补全：真实 Merkle + SDK v0 + 安全加固 + 交付可运行

- **新增** `demo/merkle.py`：真实 Merkle 树与路径证明（root/leaf/proof/verify），补上“链式哈希被称作 Merkle”的缺口
- **增强** `demo/memory_gateway.py`：Token 默认 8h 过期并校验；query 接受 `query`/`verify` 双作用域；report 返回 Merkle 路径；缺 `entry_hash` 的落盘行不再自动合法化（INTEGRITY_UNKNOWN）
- **修复** `demo/gateway_sim.py`：无 Token GET `/a2a/query` 的 `NameError`（`path` → `parsed.path`）；`/issue/` 校验 api_key；无效 Token 的 verify 请求拒绝；新增 `/merkle/proof`
- **新增** `trustswarm/` Python SDK v0：`connect()` 一行接入，report/query/verify/merkle_proof，鉴权错误与网络错误分开抛出；`WorkSwarmAdapter` 骨架
- **新增** `tests/`：17 个 unittest 用例（Merkle / 网关 / HTTP 契约 / SDK）
- **加固** `run_all.sh`：编译门禁扩展至 trustswarm/tests，新增 unittest 门禁，PYTHONPYCACHEPREFIX 防污染，实验标签与脚本编号对齐，补跑 exp5 成本对比
- **加固** `tools/build_submission.sh`：白名单补齐核心模块/SDK/tests，新增解压后 `bash run_all.sh` 冒烟；提交包 60 文件、约 1MB、可运行
- **工程化** 新增 `Makefile`、`scripts/ci.sh`、`requirements-dev.txt`、`.dockerignore`；Dockerfile 改为运行完整 `run_all.sh`
- **文档** README/demo README/技术方案/作品简介统一为“10 组（11 脚本）”口径；简介降调未实现能力
- **验证** `bash run_all.sh` 退出码 0；17 个 unittest 全过；提交包解压冒烟通过（2026-11-29 实测）

## rev:008（2026-11-03）· 第一批打磨：记忆落盘持久化 + 一键复现加固

- **增强** `demo/memory_gateway.py`：可选 `persist_path` 落盘持久化（默认 None 纯内存行为不变，旧实验零影响）
  - 启动时从 JSONL 重建账本（按 seq 升序恢复 last_hash / _seq）
  - 每次 report 追加单行 JSON + fsync（append-only，只增不覆盖）
  - 落盘写入失败 → 回滚内存账本并报 FAIL，不静默丢记忆
  - 损坏行 → 保留合法前缀并记 ALERT，篡改行交由 verify_chain 按既有口径裁决
- **新增** `demo/experiments/exp10_persistence.py`：持久化三关实测
  - ① 跨进程重启续链：子进程写 2 条 → 新网关加载 → 链校验 PASS / 查询可达 / 续链 seq=3 无缝衔接
  - ② 落盘篡改检出：直改文件历史 payload（JSON 合法、hash 不动）→ verify_chain 必报 FAIL
  - ③ 损坏行防护：垃圾尾行 → 保留合法前缀 2 条 + ALERT 留痕 + 前缀链 PASS
  - 过程留痕：③ 首版误用②的篡改副本作前缀，被自身断言当场拦下，改为干净账本前两行后三关全过
- **加固** `run_all.sh`：Python ≥3.10 预检 / 全模块 py_compile 门禁 / `set -euo pipefail` / 纳入 exp10（8 组→10 组）
- **验证**：全量 10 组闭环仿真退出码 0，exp10 三关全过（2026-11-03 01:58 实测）
- **边界**：均为本地打磨件，未推送远端；推送待宗源发令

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
