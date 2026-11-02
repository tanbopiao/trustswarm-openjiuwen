# TrustSwarm-openJiuwen 仿真复测报告（第二轮·内存闭环）

- 日期：2026-11-03（实测驱动，非宣告）
- 模式：`bash run_all.sh`（内存网关仿真模式）与 `bash run_all.sh --offline`（离线降级模式）双模式实测
- 结论：**11 组步骤（主链路三 Agent + 8 组实验）在两种模式下全部通过**，无伪造成功项
- 关联文档：本文档与 docs/08、docs/09、docs/10 评估系列串联归档；基线契约不变（openJiuwen 基座零改动，全部增强为新增文件）

## 一、仿真用例与实测结果

| # | 用例 | 验证点 | 实测结果 |
|---|------|--------|----------|
| 1 | 基础主链路 | Researcher→Writer→Auditor 凭证签发-上报-查询-核验闭环 | PASS（上报 0.9ms、查询 0.9ms、合法记忆校验 PASS） |
| 2 | 篡改注入 | 改历史记忆 payload，链式哈希校验 + 审计者篡改检测 | PASS（篡改记忆校验 FAIL，指纹不匹配必然暴露；巡检断链检测同步报警） |
| 3 | 权限域 | 无 Token/越权 scope 查询与写入 | PASS（网关 DENY：无效 Token、scope 越权、白名单外来源全部拦截） |
| 4 | 演进门控 | exp3 输出 diff、回滚锚点、演进凭证 | PASS（凭证 sha256 可复算，回滚点 v1.0） |
| 5 | 生命周期状态机 | exp6 fresh/active/stale/archived 流转 | PASS（fresh→active、stale→archived、低可信→降级） |
| 6 | 裁决器三态 | exp7 语义冲突/目标偏移/一致三分支 | PASS（放行/告警/阻断全对位；空目标、空里程碑、非法权重抛结构化异常） |
| 7 | 巡检脉冲 | exp8 老化标记 + 归档建议防抖 + 断链检测 | PASS（老化 3 条标记；60 秒内重复扫描 0 重复建议、抑制 3 条；窗口过期恢复产出；篡改后 chain_ok=False） |
| 8 | 离线降级 | FM_API_BASE 不可达，全部接口统一 SKIP | PASS（主链路三 Agent 优雅 SKIP，不伪造成功，无异常崩溃） |

## 二、老化分公式（实测口径）

`purity = trust_base × 0.5^(age_days/30) + 0.05 × refs`，封顶 1.0。
实测：verified+1天+5引用 → 1.0（active）；observed+120天+2引用 → 建议归档；observed+365天+0引用 → 0.0002（archived）。

## 三、本轮新增模块（全部为增强层新增文件，不改基座）

- `demo/gateway_sim.py`：内存 A2A 网关模拟器（签发/上报/查询/核验 + 链式哈希账本 + 零信任 scope 闸门）
- `demo/arbiter.py`：AxiomGate 轻量裁决器（三态裁决 + 输入 schema 结构化异常 + 解释账本留痕）
- `demo/patrol.py`：巡检脉冲（老化标记 + 防抖窗口 + 断链检测）
- `demo/trace.py`：trace_id 全链路追踪 + 统一返回体信封
- `demo/audit_log.py`：分级审计日志（INFO/TRUST_PASS/TRUST_FAIL/ALERT/DENY，JSON Lines 可导入飞书 Base）
- `demo/experiments/exp7_arbiter_governance.py`、`demo/experiments/exp8_patrol_pulse.py`
- `run_all.sh`：一键复现（仿真/离线两模式）
- 本文档 + `CHANGELOG.md`

## 四、发现的边界 case（实测踩到并处理的）

1. 基座代理从响应**顶层**读 `access_token` 与凭证字段——增强层统一信封若只包 `payload` 会契约错位（首轮实测即暴露，已按"信封 + 顶层兼容字段"双写解决）；
2. 基座审计者的采信校验**不带 Token、只带凭证**——网关据此放行 `/a2a/verify` 的凭证直验路径（凭证本身即凭据），写/查路径仍严格零信任；
3. 巡检防抖按 memory_id 记账，防抖窗口过期后恢复产出（不永封）。

## 五、遗留边界（如实标注，本轮仿真不消除）

1. 模拟器为纯内存实现，**进程退出账本即失**；生产环境需对接远端 Merkle-DAG 持久网关；
2. 注入防御为演示级关键词匹配（exp2），未接语义层深度检测，适合参赛 Demo；
3. 轻量裁决器仅规则公理裁决，无自主公理修订闭环（TrustSwarm 定位为 openJiuwen 增强层，非根内核）；
4. 无真实多节点联邦同步，当前为单机单实例闭环。

## 六、复现方式

```bash
bash run_all.sh            # 内存网关仿真模式（主链路 + 8 组实验）
bash run_all.sh --offline  # 离线降级模式（验证 SKIP 分支）
```
