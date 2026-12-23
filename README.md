# TrustSwarm · 蜂群可信协同层

> 参赛作品仓库 · 首届 openJiuwen 智能体创新大赛（华为）
> 主题「智体共生·创新无限」 ｜ 初赛提交截止 2026-11-10
> 所属方向：Coding（主）· 办公 · 科研

## 一句话

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
在 openJiuwen 蜂群之上加一层**可信协同底座**：让多智能体协同「稳得住、省得下、验得真、控得住」。

## 为什么做它

openJiuwen 已把蜂群编排、自演进、Token 优化做成了亮点，但从「技术亮点」走向「生产级成熟」，还差最后一公里——**多智能体协同的稳定性与可靠性**：

| 痛点 | 现象 | TrustSwarm 的对策 |
|---|---|---|
| 协同复杂/故障传播 | 任务冲突、通信开销大、单点异常沿链路扩散 | 可信记忆单一真值源 + 凭证校验，采信前强制验证 |
| 自演进不可靠 | 反馈噪声、过度优化、变更不可解释 | 反馈先过校验门，偏差分级处置，演进留痕可回滚 |
| 算力成本高 | 每个 Agent 重复推理、长上下文膨胀 | 记忆复用 + 摘要压缩 + 分层路由降级 |
| 生态待成熟 | 缺记忆/信任类基础组件 | SDK v0 + WorkSwarm/MCP 适配器（规划） + 场景模板 |
| 安全隐私 | 提示注入、数据泄露、权限粗放 | 作用域 Token（含过期）+ 来源白名单 + 数据不出域 |

## 核心能力

1. **记忆即凭证**：跨 Agent 传递「记忆 + 凭证 + 可信级别」，被篡改或低可信的记忆在校验环节必然失败，从根上阻断故障传播。
2. **链式哈希 + Merkle 路径**：账本按链式哈希防篡改，记忆可出 Merkle 路径证明（`/merkle/proof`），第三方仅凭 leaf + path + root 即可验证。
3. **门控式受控演进**：反馈与执行轨迹先经校验与红蓝对抗（规划），再按偏差分级决定放行/退回/回滚，每次演进生成凭证。
4. **零信任蜂群**：节点注册即签发作用域化短时 Token（默认 8h 过期），权限最小化，全链路审计。
5. **一行接入**：`from trustswarm import connect` 即可上报/查询/校验，SDK v0 纯标准库实现。

## 架构（六层）

```
应用/编排   openJiuwen WorkSwarm（Planner / Researcher / Writer / Auditor）
     ↓
协同接入    TrustSwarm SDK v0 · WorkSwarm 适配器（骨架）
     ↓
记忆与信任  A2A 网关：Token 签发 / 真值上报 / 联邦查询 / 凭证校验
            记忆池 · 链式哈希账本 + Merkle 路径 · RAG 知识中枢（规划）
     ↓
稳态校验    四项核心校验（规则级）· 偏差分级 · 红蓝对抗（规划）· 稳态不变量
     ↓
模型与成本  多模型路由（规划）· 故障降级 · 摘要压缩（规划）
     ↓
合规底座    私有化部署 · 权限审计 · 数据不出域 · SHA-256 指纹
```

> 如实标注：L2 的 WorkSwarm 适配器为骨架，L5 的多模型路由/摘要压缩仍在规划；当前代码实现集中在 L3（网关/账本/Merkle）与 L4（规则裁决/生命周期/巡检）。

## 仓库结构

```
├── README.md                     # 本文件
├── CHANGELOG.md                  # 版本变更
├── docs/
│   ├── 01-作品简介-终稿v2.md
│   ├── 02-创意说明-终稿v2.md
│   ├── 03-进化路线图.md
│   ├── 05-演示主链路脚本-v1.md
│   ├── 06-OPC组复用包-大纲.md
│   ├── 07-技术方案.md
│   ├── simulation_report.md      # 闭环仿真报告
│   ├── 身份节点登记-20261129.md
│   ├── 真实网关联调手册-20261129.md
│   └── 对外发布痕迹分级-20261129.md
├── demo/                         # 三 Agent 演示骨架 + 十组闭环实验（11 脚本）
│   ├── agents/                   # Researcher / Writer / Auditor
│   ├── experiments/              # exp1-exp10（exp5 含成本对比 + 离线降级）
│   ├── memory_gateway.py         # 内存网关：链式哈希 + Merkle 路径 + Token 过期
│   ├── gateway_sim.py            # HTTP 契约网关：含 /merkle/proof
│   ├── merkle.py                 # Merkle 树与路径证明
│   ├── arbiter.py / patrol.py / lifecycle.py / explanation_ledger.py
│   ├── run_demo.py
│   ├── Dockerfile
│   └── docker-compose.yml
├── trustswarm/                   # Python SDK v0（connect / report / query / verify）
├── sdk-ts/                       # TypeScript SDK v0（src + dist + node:test）
├── tests/                        # unittest：Merkle / 网关 / HTTP / SDK
├── scripts/                      # ci.sh + live_contract_check.py
├── Makefile                      # make compile / test / run
├── ppt/
│   └── TrustSwarm-创意PPT.pptx
└── tools/
    ├── build_submission.sh       # 合规打包 + 解压冒烟自检
    └── scan_internal_traces.py   # 对外发布痕迹分级扫描
```

## 快速开始（演示）

```bash
# 无外部依赖：编译 + 单元测试 + 10 组闭环
bash run_all.sh
make test            # 只跑 Python 单元测试

# 三 Agent 主链路 / 全部实验
python demo/run_demo.py
python demo/run_demo.py --all

# TypeScript SDK 测试（Node ≥ 18）
cd sdk-ts && npm test
```

SDK 一行接入（对本地仿真网关或真实网关）：

```python
from trustswarm import connect

mem = connect(node_id="researcher-01",
              base_url="http://127.0.0.1:8010",   # 真实网关可用 FM_API_BASE
              api_key="<一次性沙箱 api_key>")
cred = mem.report({"subject": "角色A", "claim": "年龄29岁，职业是深海考古学家"})
assert mem.verify(cred)                              # 采信前校验（链式哈希 + Merkle 路径）
proof = mem.merkle_proof(cred["memory_id"])          # 溯源证明
```

真实网关联调依赖一次性沙箱凭据，**请勿使用生产凭据**：

```bash
export FM_API_BASE="https://api.huodouai.com"
export FM_API_KEY="<一次性沙箱 api_key>"
export FM_NODE_ID="<沙箱节点 ID>"
python demo/run_demo.py
```

无沙箱凭据时，实验脚本会以 `SKIP` 方式打印流程，不会伪造成功结果。

## 能力边界

| 档位 | 内容 |
|---|---|
| 已实测 | Token 签发/过期校验、真值上报、联邦查询、链式哈希 + Merkle 路径证明、HTTP 契约闭环、落盘持久化、Python SDK v0、TypeScript SDK v0、痕迹分级扫描 |
| 已设计未联调 | 真实 huodouai 网关字段对齐（就绪脚本已交付，待一次性沙箱凭据）、WorkSwarm 适配器联调、溯源可视化页 |
| 规划中 | 多模型路由、摘要压缩、红蓝对抗、多租户、SLA、节点信用评分、共识真值 |

> 初赛为创意材料，可运行完整版在 DEMO 阶段持续交付。实验组数以 `bash run_all.sh` 实跑为准：10 组（11 个脚本）。

## 方法论映射（对外版）

TrustSwarm 的设计与内部方法体系存在方法论映射；公开仓库只保留抽象关系，不展开内部锚点与代号：

- **L4 稳态校验层** ← 稳态不变量与规则裁决思路
- **可信分级**（verified/observed/disputed/rejected）← 三态证据分级思路
- **链式哈希 + Merkle 路径** ← 联邦记忆的完整性结构
- **门控式受控演进** ← 裁决前重算的“解释锁”思路

内部体系的完整设计与锚点不在公开仓库展开；对外提交以本仓库代码、实验与文档为准。

## 参赛与开源

- 赛事：首届 openJiuwen 智能体创新大赛，初赛创意提交。
- 提交物：创意 PPT + 作品简介 + 创意说明 + 技术方案（zip ≤500MB，当前约 1MB）。
- 开源承诺：**若获奖，将按大赛要求在 openJiuwen 社区整体开源并签署 CLA**；当前仓库仅含应用层与演示代码。
- 许可证：当前未附加开源许可证，默认保留所有权利；获奖后按社区要求补 LICENSE 与 CLA。

## 许可

获奖后按 openJiuwen 社区要求签署《个人贡献者协议》（CLA）并开源。商业化版本另行规划。

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope 作品页</a></p>
<!-- PORTAL:END -->


## FAQ

**What is trustswarm-openjiuwen?**
TrustSwarm · 蜂群可信协同层 (trustswarm-openjiuwen) — 在 openJiuwen 蜂群之上加一层可信协同底座：让多智能体协同「稳得住、省得下、验得真、控得住」。. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

## Agent 一键接入

```bash
bash run_all.sh
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
