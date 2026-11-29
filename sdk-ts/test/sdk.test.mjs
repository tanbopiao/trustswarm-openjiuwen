import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { connect, AuthError } from "../dist/index.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const PORT = 18000 + Math.floor(Math.random() * 1000);
const BASE = `http://127.0.0.1:${PORT}`;
let proc;

async function waitReady() {
  const deadline = Date.now() + 8000;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(BASE + "/issue/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: "demo-key", node_id: "n1", scope: "report" }),
      });
      if (res.status === 200) return;
    } catch {
      /* 网关未起 */
    }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error("gateway_sim 未就绪");
}

before(async () => {
  proc = spawn("python3", ["demo/gateway_sim.py"], {
    cwd: repoRoot,
    env: { ...process.env, FM_SIM_PORT: String(PORT), PYTHONDONTWRITEBYTECODE: "1" },
    stdio: "ignore",
  });
  await waitReady();
});

after(() => {
  if (proc) proc.kill("SIGTERM");
});

test("一行接入四步闭环 + Merkle 证明", async () => {
  const mem = connect("researcher-01", { baseUrl: BASE, apiKey: "demo-key" });
  const cred = await mem.report({ subject: "角色A", claim: "年龄29岁" });
  assert.ok(cred.memory_id);
  const hits = await mem.query("角色A");
  assert.ok(hits.payload.hits.length >= 1);
  assert.equal(await mem.isValid(cred, cred.memory), true);
  const proof = await mem.merkleProof(cred.memory_id);
  assert.equal(proof.merkle_root, cred.merkle_root);
  assert.ok(Array.isArray(proof.merkle_path));
});

test("错误 api_key 抛 AuthError", async () => {
  const mem = connect("bad", { baseUrl: BASE, apiKey: "wrong" });
  await assert.rejects(() => mem.report({ subject: "x" }), AuthError);
});