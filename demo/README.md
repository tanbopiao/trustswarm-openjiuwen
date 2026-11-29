# TrustSwarm DEMO 骨架

> 三 Agent 场景：Researcher（检索上报）→ Writer（联邦读取引用）→ Auditor（采信前校验 + 篡改对照）
> 十组闭环实验（11 个脚本），对应《docs/07-技术方案.md》第 7/14/15 节与《docs/05-演示主链路脚本-v1.md》。

## 运行（沙箱凭据，演示后即作废）

```bash
export FM_API_BASE="https://api.huodouai.com"
export FM_API_KEY="<一次性沙箱 api_key>"
export FM_NODE_ID="<沙箱节点 ID>"

python demo/run_demo.py                              # 三 Agent 主链路
python demo/run_demo.py --all                        # 主链路 + 全部实验脚本
python demo/run_demo.py --experiment exp1_fault_propagation   # 单实验

# 或容器一键：
docker compose -f demo/docker-compose.yml up --build
```

## 离线行为

未配置凭据或网关不可用时，脚本以 `SKIP` 打印流程并展示本地校验逻辑，**不会伪造 PASS**。

## 十组闭环实验（11 个脚本）

| 组 | 脚本 | 证明 |
|---|---|---|
| exp1 | `experiments/exp1_fault_propagation.py` | 被篡改记忆校验失败，故障不扩散 |
| exp2 | `experiments/exp2_feedback_noise.py` | 恶意/错误反馈判为噪声，不触发演进 |
| exp3 | `experiments/exp3_governed_evolution.py` | 演进变更输出 diff、依据、凭证、回滚点 |
| exp4 | `experiments/exp4_zero_trust.py` | 越权交易与来源白名单拦截 |
| exp5 | `experiments/exp5_cost_comparison.py` | 记忆复用 vs 全上下文传递的 Token 估算 |
| exp5 | `experiments/exp5_offline_fallback.py` | 网关不可达统一 SKIP，不伪造成功 |
| exp6 | `experiments/exp6_lifecycle.py` | 记忆衰减归档 + 纯度校验 |
| exp7 | `experiments/exp7_axiomgate_arbiter.py` | AxiomGate 三态裁决 + schema 校验 |
| exp8 | `experiments/exp8_patrol.py` | 巡检老化分 + 防抖 + 归档建议 |
| exp9 | `experiments/exp9_http_contract.py` | 基座三 Agent 真实 HTTP 契约闭环 |
| exp10 | `experiments/exp10_persistence.py` | 重启续链 / 落盘篡改 / 损坏行三关 |

## 单元测试

```bash
make test          # python3 -m unittest discover -s tests -v
bash run_all.sh    # 编译 + 单测 + 10 组闭环
```

覆盖：Merkle 根/路径/篡改拒绝、Token 过期、作用域越权、缺 entry_hash 不合法化、HTTP 无 Token 401、api_key 校验、Merkle 路径篡改、SDK 一行接入。

## 输出预期

```
[Researcher] Token 签发 OK（scope=report）→ 真值上报 OK（含 Merkle 凭证）
[Writer]     联邦查询 OK（含可信级别）→ 起草并引用凭证
[Auditor]    合法校验 PASS ✅ / 篡改实验 FAIL ❌ → 归档留证
```

## 验收指标（DEMO 评审口径）

- 端到端 < 3 分钟 ｜ 校验接口 P95 < 500ms（run_demo 输出已带延迟测量）｜ 一键部署

## 核心模块

- `memory_gateway.py` —— 内存 A2A 网关：链式哈希 + Merkle 路径 + Token 过期 + 落盘持久化
- `gateway_sim.py` —— HTTP 契约网关：`/issue/`、`/a2a/report|query|verify`、`/merkle/proof`
- `merkle.py` —— Merkle 树与路径证明（真实实现，非命名借用）
- `explanation_ledger.py` —— 解释账本（AXIOMGATE-ILOCK 第二层），Merkle 链可校验
- `lifecycle.py` —— 记忆生命周期（衰减归档 + 纯度校验）
- `arbiter.py / patrol.py` —— 规则级三态裁决 / 自主巡检脉冲

## 后续（DEMO 期）

- [ ] 与真实 huodouai 网关联调，确认 report/query/verify 返回体字段
- [ ] WorkSwarm 适配器联调（SDK 已提供 `WorkSwarmAdapter` 骨架）
- [ ] TypeScript SDK 与溯源可视化页
- [ ] 3 分钟演示视频与真实任务 A/B 成本数据