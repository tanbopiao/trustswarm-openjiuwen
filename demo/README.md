# FedMemory DEMO 骨架（Phase 2 · 提前启动）

> 三Agent场景：Researcher（检索上报）→ Writer（联邦读取引用）→ Auditor（采信前校验 + 篡改对照）
> 对应《docs/05-演示主链路脚本-v1.md》，DEMO 评审核心交付。

## 运行（沙箱凭据，演示后即作废）

```bash
export FM_API_BASE="https://api.huodouai.com"
export FM_API_KEY="<一次性沙箱 api_key>"
export FM_NODE_ID="<沙箱节点 ID>"

python demo/run_demo.py          # 本地直跑（零依赖，仅标准库）

# 或容器一键：
docker compose -f demo/docker-compose.yml up --build
```

## 输出预期

```
[Researcher] Token 签发 OK（scope=report）→ 真值上报 OK（含凭证）
[Writer]     联邦查询 OK（含可信级别）→ 起草并引用凭证
[Auditor]    合法校验 PASS ✅ / 篡改实验 FAIL ❌ → 归档留证
```

## TODO（v1.1 待作者确认）

- [ ] `common.py` 中 P_REPORT / P_QUERY / P_VERIFY 真实路径
- [ ] 凭证返回体字段名（access_token / credential 结构）
- [ ] 容器化私有部署版：docker-compose 增加 fedmemory-server 服务（当前走托管网关）

## 验收指标（DEMO 评审口径）

- 端到端 < 3 分钟 ｜ 校验接口 P95 < 500ms（run_demo 输出已带延迟测量）｜ 一键部署
