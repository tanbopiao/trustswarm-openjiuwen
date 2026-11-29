# TrustSwarm-openJiuwen · 第二轮内存闭环仿真报告

> 仿真模式：白盒内存模拟器闭环（不调用任何外部大模型 API）
> 复现方式：`bash run_all.sh`（一键拉起内存网关 → 顺序执行 10 组实验（11 脚本）→ 结束）
> 真值锁档：rev:007 ｜ 时间 2026-11-03T23:02:14+08:00 ｜ 父锚 `OPENJIWEN.SEED.BASELINE-DEBT-ANALYSIS-20261103-001`
> 与评估文档串联：docs/08（客观评估）、docs/09（修正版）、docs/10（重新评估）、docs/11 之后续迭代

---

## 一、本轮新增/补齐模块

| 模块 | 路径 | 能力 |
|---|---|---|
| 内存 A2A 网关模拟器 | `demo/memory_gateway.py` | 凭证签发 / 真值上报 / 链式哈希存证 / 可信核验 / 篡改检测 / 权限零信任 / 离线降级 SKIP / 全链路 `trace_id` / 统一 JSON 响应 schema / 分级审计日志 |
| AxiomGate 轻量裁决器 | `demo/arbiter.py` | 输入 schema 校验（空目标/空里程碑/非法权重 → 结构化异常）、三态裁决（放行/告警/阻断） |
| 自主巡检脉冲 | `demo/patrol.py` | 老化分计算 `trust_base×0.5^(age/30)+0.05×refs`、防抖阈值（短时重复扫描不重复归档建议）、归档建议 |
| 新实验 | `demo/experiments/exp7_axiomgate_arbiter.py`、`exp8_patrol.py`、`exp5_offline_fallback.py` | AxiomGate 三态、巡检防抖、离线降级 |
| 一键复现 | `run_all.sh` | 内存网关 + 10 组实验（11 脚本）顺序执行 |

审计日志分级：`INFO` / `TRUST_PASS` / `TRUST_FAIL` / `ALERT` / `DENY`，输出为 JSON 行，可直接导入飞书 Base 台账。

---

## 二、8 组闭环实验用例与真实结果（本地已实测）

| # | 用例 | 断言 | 结果 |
|---|---|---|---|
| 网关自检 | 在线主链路 + 篡改 + 权限 + 离线降级（memory_gateway） | 主链 PASS、篡改 FAIL、越权 DENY、离线 SKIP | ✅ 全符合 |
| exp1 | 故障传播阻断：篡改记忆采信前被拒 | 篡改指纹不一致 | ✅ PASS |
| exp2 | 反馈噪声过滤：恶意反馈不触发自演进 | 4 条中 1 条入候选，噪声 REJECT | ✅ PASS |
| exp3 | 权限域零信任：作用域越权 + 来源白名单 | 未知节点写入 DENY | ✅ PASS |
| exp4 | 演进门控：diff + 回滚锚点 + 演进凭证 | 凭证 + 回滚点 v1.0 | ✅ PASS |
| exp5 | 离线降级：FM_API_BASE 不可达统一 SKIP | 全接口 SKIP，不伪造成功 | ✅ PASS |
| exp6 | 生命周期状态机：fresh/active/stale/archived | 低纯度 → archived | ✅ PASS |
| exp7 | AxiomGate 裁决器：schema 校验 + 三态 | PASS/ALERT/BLOCK + 捕获非法输入 | ✅ PASS |
| exp8 | 自主巡检脉冲：老化分 + 防抖 + 归档建议 | 老化记忆标记 + 防抖重扫 | ✅ PASS |

汇总：**正向流程全 PASS，异常分支全按预期拦截，离线优雅 SKIP，巡检/裁决状态机稳定。** `run_all.sh` 一键复现退出码 0，无异常崩溃、无伪造成功结果。

---

## 三、发现的边界 case

1. **Writer 双作用域**：主链路中 Writer 需同时具备 `report` 与 `verify` 作用域才能"提交 + 核验"；单一作用域会触发 `SCOPE_DENIED`。已按最小必要作用域签发。
2. **防抖窗口**：patrol 在 `DEBOUNCE_SEC=3600s` 窗口内重复扫描返回 `debounced=True`，不重复生成归档建议；窗口外才重新扫描。
3. **权重越界**：arbiter 捕获 `safety=2`（超出 0~1）抛 `BAD_WEIGHT` 结构化异常，不静默接受。
4. **离线不伪造**：离线态所有接口返回 `status=SKIP`，杜绝把失败伪装成成功。

---

## 四、已知剩余短板（架构契约层面，本轮仿真无法消除）

| 短板 | 说明 | 处理 |
|---|---|---|
| 内存易失 | 模拟器为内存实现，断电账本全丢；生产需对接远端 huodouai.com Merkle-DAG 持久网关 | 如实标注，生产化另行迭代 |
| 注入防御为演示级 | 仅关键词/来源白名单匹配，未接语义层深度注入检测 | 适合参赛 Demo，工业级防御待迭代 |
| arbiter 无自主公理修订 | 仅规则公理裁决，不内置自主公理修订闭环 | 遵循顶层定位：TrustSwarm 是 openJiuwen 增强层，非 ZONGYUAN-ROOT 根内核 |
| 单机无联邦 | 当前为单机单实例闭环，无真实多节点联邦同步 | 标注遗留，待多节点环境 |

---

## 五、一键复现

```bash
git clone git@atomgit.com:zongyuangen/trustswarm-openjiuwen.git
cd trustswarm-openjiuwen
bash run_all.sh   # 白盒内存仿真，无需外部 API
```

离线模式（网关不可达）：`FM_API_BASE` 未配置时，memory_gateway 自动进入离线降级，全接口 SKIP。
网关仿真模式：`FM_API_BASE` 配置后走在线链路（本仓库默认离线白盒）。

---

*本报告所有结果为本地实测输出，非推测。*

---

## 增量合并补记（2026-11-03 01:50，以主分支为准合并）

并行实做分支（enhance-hub-verified）与主分支 rev:007 合流，主分支实现为基准，并入三项真增量：

1. **真实 HTTP 契约层**：新增 `demo/gateway_sim.py`（HTTP socket 网关模拟器）与 `exp9_http_contract.py`——原 exp1-exp8 全程进程内调用，基座三 Agent 的网络路径此前零覆盖；exp9 实测签发→上报→查询→采信校验在真实 HTTP 契约下闭环，并覆盖"响应顶层字段兼容"契约坑。
2. **exp8 补防抖窗口过期恢复用例**：窗口内防抖 ≠ 永封，过期后应恢复产出（实测通过）；另补空账本链式哈希联动复核。
3. **run_all.sh 修 exp2 掩盖回退**：原 `exp2 || exp1` 在 exp2 失败时静默换跑 exp1 掩盖问题，已移除回退，失败即显形；挂入 exp9 后共 9 组，全量回归实测通过。

新增文件均为增量（gateway_sim.py / trace.py / audit_log.py / exp9_http_contract.py），未改动主分支既有模块行为。

---

## 巡检补记（2026-11-12 08:30，每日稳态巡检）

- 本轮 `bash run_all.sh` 全量 10 组闭环仿真退出码 0；exp10 落盘持久化三关实测通过（重启续链 / 落盘篡改检出 / 损坏行防护，账本链式校验 PASS）。
- 补记此前缺口：polish-batch1（记忆落盘持久化 + run_all 加固，8 组→10 组）当时只在 CHANGELOG 记录，本报告未同步；现予补录，报告口径与代码现状对齐。
- 远端一致：主分支哈希 bc01ca8 与 origin/main 一致；submission 提交包存在 11-03 08:13 提交后重打包的本地未提交差异（历次巡检稳定存在，属已知态，非未预期改动）。

## rev:008 十组口径补记（巡检班 2026-11-21 08:32 追加）

本报告正文止于 9 组（exp9 合流、rev:007 锁档）。rev:008（CHANGELOG 2026-11-03）新增 exp10 落盘持久化三关，`run_all.sh` 由 9 组扩至 10 组，本节补齐口径，正文按只增不覆盖原则保留原样。

### exp10 持久化三关（demo/experiments/exp10_persistence.py）

| # | 用例 | 断言 | 结果 |
|---|---|---|---|
| ① | 跨进程重启续链 | 子进程写 2 条 → 新网关重建账本 → 链校验 PASS / 查询可达 / 续链 seq=3 无缝衔接 | ✅ PASS |
| ② | 落盘篡改检出 | 直改历史 payload（JSON 合法、hash 不动）→ verify_chain 必报 FAIL | ✅ PASS（FAIL 为预期） |
| ③ | 损坏行防护 | 垃圾尾行 → 保留合法前缀 2 条 + ALERT 留痕 + 前缀链 PASS | ✅ PASS |

### 巡检复现实测（2026-11-21 08:32）

- `bash run_all.sh` 全量 10 组闭环仿真退出码 0（正向/异常/离线/HTTP契约/持久化全覆盖）。
- 全部 FAIL 输出均为篡改用例预期断言（exp1/exp2/exp10②），无非预期失败。
- 主分支哈希 `bc01ca8` 与 AtomGit 远端一致，工作树无未预期代码改动。

*本节补记于巡检班本地生长，2026-11-21 经宗源令随报告缺口修复一并推送远端。*

## rev:009 补记（2026-11-29）· DEMO 补全与真实 Merkle

本轮针对全维度剖析的 P0/P1 缺口完成修复，`bash run_all.sh` 退出码 0，新增 17 个 unittest 全过，提交包解压冒烟通过。

### 修复项

| 项 | 变化 | 验证 |
|---|---|---|
| 无 Token GET `/a2a/query` | 原 `NameError` → 401 DENY | `tests/test_gateway_http.py` |
| query 作用域 | `memory_gateway` 接受 `query`/`verify`，与 HTTP 网关一致 | `test_scope_denied` + exp1 |
| Token 过期 | 默认 8h，过期返回 `TOKEN_EXPIRED` | `test_token_expired` |
| api_key 校验 | `/issue/` 仅接受 `FM_DEMO_API_KEY`（默认 demo-key） | `test_issue_rejects_bad_api_key` |
| 缺 entry_hash 落盘行 | 不再自动合法化，`verify_chain` 报 `INTEGRITY_UNKNOWN` | `test_missing_entry_hash_is_not_legalized` |
| Merkle | 真实树 + 路径证明，`/merkle/proof` 已实现 | `test_merkle*` / `test_merkle_path_tamper_rejected` |

### 新增交付件

- `demo/merkle.py`、`trustswarm/`（SDK v0）、`tests/`（17 用例）、`Makefile`、`scripts/ci.sh`、`.dockerignore`；
- 提交包 60 文件 / 约 1MB，`tools/build_submission.sh` 已内置解压冒烟。

### 口径

统一为 **10 组闭环实验（11 个脚本）**：exp1-exp4、exp5（成本对比 + 离线降级）、exp6-exp10。`run_all.sh` 标签与脚本编号已对齐。

*本节为 2026-11-29 本地实测补记，随候补分支提交，候宗源合并。*
