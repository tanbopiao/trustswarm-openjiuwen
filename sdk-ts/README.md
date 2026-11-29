# TrustSwarm TypeScript SDK v0

纯 `fetch` 实现，Node ≥ 18，无需构建即可运行；`src/` 为 TypeScript 源码，`dist/` 为预编译 ESM + 类型声明。

## 使用

```ts
import { connect } from "@trustswarm/sdk";

const mem = connect("researcher-01", {
  baseUrl: "http://127.0.0.1:8010", // 真实网关用 FM_API_BASE
  apiKey: "demo-key",              // 真实网关用一次性沙箱 api_key
});

const cred = await mem.report({ subject: "角色A", claim: "年龄29岁" });
const hits = await mem.query("角色A");
const ok = await mem.isValid(cred, cred.memory);
const proof = await mem.merkleProof(cred.memory_id);
```

## 测试

```bash
cd sdk-ts
npm test        # node --test；自动拉起 demo/gateway_sim.py
```

## 构建（可选）

若本机有 TypeScript：

```bash
npx tsc -p tsconfig.json
```

`dist/` 已随仓库提供，未安装 tsc 也可直接使用。

## 边界

- 与 Python SDK 对齐：`report / query / verify / merkleProof / isValid`，鉴权错误抛 `AuthError`，网络错误抛 `GatewayUnavailable`。
- 真实 huodouai 网关字段需在 DEMO 期联调确认；当前以本地 HTTP 契约网关验证。