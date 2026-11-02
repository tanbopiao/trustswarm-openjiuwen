# TrustSwarm DEMO 骨架

> 三 Agent 场景：Researcher（检索上报）→ Writer（联邦读取引用）→ Auditor（采信前校验 + 篡改对照）
> 另含六个对照实验（含 P0 增强：记忆生命周期），对应《docs/07-技术方案.md》第 7/14/15 节与《docs/05-演示主链路脚本-v1.md》。

## 运行（沙箱凭据，演示后即作废）

```bash
export FM_API_BASE="https://api.huodouai.com"
export FM_API_KEY="<一次性沙箱 api_key>"
export FM_NODE_ID="<沙箱节点 ID>"

python demo/run_demo.py                              # 三 Agent 主链路
python demo/run_demo.py --all                        # 主链路 + 五个实验
python demo/run_demo.py --experiment exp1_fault_propagation   # 单实验

# 或容器一键：
docker compose -f demo/docker-compose.yml up --build
```

## 离线行为

未配置凭据或网关不可用时，脚本以 `SKIP` 打印流程并展示本地校验逻辑，**不会伪造 PASS**。

## 六个对照实验

| 脚本 | 证明 |
|---|---|
| `experiments/exp1_fault_propagation.py` | 被篡改记忆校验失败，故障不扩散 |
| `experiments/exp2_feedback_noise.py` | 恶意/错误反馈判为噪声，不触发演进 |
| `experiments/exp3_governed_evolution.py` | 演进变更输出 diff、依据、凭证、回滚点 |
| `experiments/exp4_zero_trust.py` | 越权交易与来源白名单拦截 |
| `experiments/exp5_cost_comparison.py` | 记忆复用 vs 全上下文传递的 Token/时延对比 |
| `experiments/exp6_lifecycle.py` | 记忆衰减归档 + 纯度校验：过期/低质记忆不污染查询 |

## 输出预期

```
[Researcher] Token 签发 OK（scope=report）→ 真值上报 OK（含凭证）
[Writer]     联邦查询 OK（含可信级别）→ 起草并引用凭证
[Auditor]    合法校验 PASS ✅ / 篡改实验 FAIL ❌ → 归档留证
```

## 验收指标（DEMO 评审口径）

- 端到端 < 3 分钟 ｜ 校验接口 P95 < 500ms（run_demo 输出已带延迟测量）｜ 一键部署

## P0 增强模块

- `explanation_ledger.py` —— 解释账本（AXIOMGATE-ILOCK 第二层），记录门控决策的"为什么"，Merkle 链可校验
- `lifecycle.py` —— 记忆生命周期（衰减归档 + 纯度校验），纯度分 = 可信基础分 × 时间衰减 + 引用加成

## TODO（v1.1）

- [ ] 与真实网关联调，确认 report/query/verify 路径与返回体字段
- [ ] WorkSwarm 适配器 v0：`trustswarm.connect(node_id)` 一行接入
- [ ] 私有部署版：docker-compose 增加 trustswarm-server 服务