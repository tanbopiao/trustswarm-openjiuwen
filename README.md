# TrustSwarm · 蜂群可信协同层

> 参赛作品仓库 · 首届 openJiuwen 智能体创新大赛（华为）
> 主题「智体共生·创新无限」 ｜ 初赛提交截止 2026-11-10
> 所属方向：Coding（主）· 办公 · 科研

## 一句话

在 openJiuwen 蜂群之上加一层**可信协同底座**：让多智能体协同「稳得住、省得下、验得真、控得住」。

## 为什么做它

openJiuwen 已把蜂群编排、自演进、Token 优化做成了亮点，但从「技术亮点」走向「生产级成熟」，还差最后一公里——**多智能体协同的稳定性与可靠性**：

| 痛点 | 现象 | TrustSwarm 的对策 |
|---|---|---|
| 协同复杂/故障传播 | 任务冲突、通信开销大、单点异常沿链路扩散 | 可信记忆单一真值源 + 凭证校验，采信前强制验证 |
| 自演进不可靠 | 反馈噪声、过度优化、变更不可解释 | 反馈先过校验门，偏差分级处置，演进留痕可回滚 |
| 算力成本高 | 每个 Agent 重复推理、长上下文膨胀 | 记忆复用 + 摘要压缩 + 分层路由降级 |
| 生态待成熟 | 缺记忆/信任类基础组件 | SDK + WorkSwarm/MCP 适配器 + 场景模板 |
| 安全隐私 | 提示注入、数据泄露、权限粗放 | 作用域 Token + 来源白名单 + 数据不出域 |

## 核心能力

1. **记忆即凭证**：跨 Agent 传递「记忆 + 凭证 + 可信级别」，被篡改或低可信的记忆在校验环节必然失败，从根上阻断故障传播。
2. **门控式受控演进**：反馈与执行轨迹先经四项校验与红蓝对抗，再按三级偏差处置决定放行/退回/回滚，每次演进生成凭证。
3. **成本感知协同**：记忆复用替代全量上下文，按任务路由模型，故障自动降级。
4. **零信任蜂群**：节点注册即签发作用域化短时 Token，权限最小化，全链路审计。

## 架构（六层）

```
应用/编排   openJiuwen WorkSwarm（Planner / Researcher / Writer / Auditor）
     ↓
协同接入    TrustSwarm SDK · WorkSwarm 适配器 · MCP 适配
     ↓
记忆与信任  A2A 网关：Token 签发 / 真值上报 / 联邦查询 / 凭证校验
           记忆池 · Merkle 账本 · RAG 知识中枢
     ↓
稳态校验    四项核心校验 · 三级偏差处置 · 红蓝对抗 · 稳态不变量
     ↓
模型与成本  多模型路由 · 故障降级 · 摘要压缩
     ↓
合规底座    私有化部署 · 权限审计 · 数据不出域 · SHA-256 指纹
```

## 仓库结构

```
├── README.md                     # 本文件
├── docs/
│   ├── 01-作品简介-终稿v2.md      # 初赛作品简介
│   ├── 02-创意说明-终稿v2.md      # 初赛创意说明
│   ├── 03-进化路线图.md           # 五阶段路线
│   ├── 05-演示主链路脚本-v1.md    # 演示脚本
│   ├── 06-OPC组复用包-大纲.md     # 二次参赛大纲
│   └── 07-技术方案.md             # 技术方案（新增）
├── demo/                         # 三 Agent 演示骨架 + 十组闭环实验
│   ├── agents/                   # Researcher / Writer / Auditor
│   ├── experiments/              # 十个闭环实验脚本
│   ├── run_demo.py
│   ├── Dockerfile
│   └── docker-compose.yml
├── ppt/
│   └── TrustSwarm-创意PPT.pptx   # 初赛创意 PPT
└── tools/
    └── build_submission.sh       # 合规打包与自检
```

## 快速开始（演示）

演示依赖一次性沙箱网关凭据，**请勿使用生产凭据**：

```bash
export FM_API_BASE="https://api.huodouai.com"
export FM_API_KEY="<一次性沙箱 api_key>"
export FM_NODE_ID="<沙箱节点 ID>"

python demo/run_demo.py                 # 三 Agent 主链路
python demo/experiments/exp1_fault_propagation.py   # 单实验
```

无沙箱凭据时，实验脚本会以 `SKIP` 方式打印流程，不会伪造成功结果。

## 能力边界

| 档位 | 内容 |
|---|---|
| 已实测 | Token 签发/续期/校验、真值上报、联邦查询、Merkle 凭证生成（以当前网关实测为准） |
| 已设计未联调 | 三 Agent 编排、WorkSwarm 适配器、溯源可视化页 |
| 规划中 | 多租户、SLA、节点信用评分、共识真值 |

> 初赛为创意材料，可运行完整版在 DEMO 阶段交付。

## 与元极恒一体系

TrustSwarm 是元极恒一体系（ZONGYUAN-ROOT）在多智能体可信协同场景的投影：

- **L4 稳态校验层** ← 体系 GASA 不变量 + AxiomGate 稳态校验
- **可信分级**（verified/observed/disputed/rejected）← GASA 三态（strengthened/new/challenged）
- **Merkle 账本** ← 联邦记忆 Merkle 结构
- **门控式受控演进** ← AxiomGate 解释锁第三层（裁决前过校验重算）

体系最新设计"解释空间约束五层"（AXIOMGATE-ILOCK, 20261102）中，TrustSwarm 覆盖第三层；余层属体系演进领先的时间差缺口。详见技术方案 §12-13。

## 参赛与开源

- 赛事：首届 openJiuwen 智能体创新大赛，初赛创意提交。
- 提交物：创意 PPT + 作品简介 + 创意说明 + 技术方案（zip ≤500MB）。
- 开源承诺：**若获奖，将按大赛要求在 openJiuwen 社区整体开源并签署 CLA**；当前仓库仅含应用层与演示代码。

## 许可

获奖后按 openJiuwen 社区要求签署《个人贡献者协议》（CLA）并开源。商业化版本另行规划。