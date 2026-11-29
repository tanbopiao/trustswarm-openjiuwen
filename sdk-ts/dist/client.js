/**
 * TrustSwarm TypeScript SDK v0 · HTTP 客户端（预编译 ESM，无需 tsc 即可运行）
 * 与小写 src/client.ts 对应；纯 fetch，Node ≥ 18。
 */
export class TrustSwarmError extends Error {}
export class GatewayUnavailable extends TrustSwarmError {}
export class AuthError extends TrustSwarmError {}

const PATHS = {
  issue: process.env.FM_ISSUE_PATH ?? "/issue/",
  report: process.env.FM_REPORT_PATH ?? "/a2a/report",
  query: process.env.FM_QUERY_PATH ?? "/a2a/query",
  verify: process.env.FM_VERIFY_PATH ?? "/a2a/verify",
  merkle: process.env.FM_MERKLE_PATH ?? "/merkle/proof",
};

function pick(body, ...keys) {
  for (const k of keys) if (body?.[k] !== undefined) return body[k];
  const payload = body?.payload ?? body?.data ?? {};
  for (const k of keys) if (payload?.[k] !== undefined) return payload[k];
  return undefined;
}

export class TrustSwarmClient {
  constructor(nodeId, opts = {}) {
    this.nodeId = nodeId;
    this.baseUrl = (opts.baseUrl ?? process.env.FM_API_BASE ?? "https://api.huodouai.com").replace(/\/$/, "");
    this.apiKey = opts.apiKey ?? process.env.FM_API_KEY ?? "";
    this.timeout = opts.timeout ?? 15000;
    this.tokens = new Map();
  }

  async request(method, path, payload, token) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeout);
    try {
      const headers = { "Content-Type": "application/json" };
      if (token) headers["Authorization"] = `Bearer ${token}`;
      const res = await fetch(this.baseUrl + path, {
        method,
        headers,
        body: payload === undefined ? undefined : JSON.stringify(payload),
        signal: controller.signal,
      });
      const text = await res.text();
      if (!res.ok) {
        const detail = text.slice(0, 200);
        if (res.status === 401 || res.status === 403) throw new AuthError(`HTTP ${res.status}: ${detail}`);
        throw new TrustSwarmError(`HTTP ${res.status}: ${detail}`);
      }
      return text ? JSON.parse(text) : {};
    } catch (err) {
      if (err instanceof TrustSwarmError) throw err;
      throw new GatewayUnavailable(String(err));
    } finally {
      clearTimeout(timer);
    }
  }

  async token(scope) {
    const cached = this.tokens.get(scope);
    if (cached) return cached;
    const body = await this.request("POST", PATHS.issue, {
      api_key: this.apiKey,
      scope,
      node_id: this.nodeId,
    });
    const tk = pick(body, "access_token", "token");
    if (!tk) throw new AuthError("签发接口未返回 access_token/token");
    this.tokens.set(scope, tk);
    return tk;
  }

  async report(memory, trust = "observed") {
    return this.request("POST", PATHS.report, { memory, trust_level: trust }, await this.token("report"));
  }

  async query(subject) {
    const path = `${PATHS.query}?subject=${encodeURIComponent(subject)}`;
    return this.request("GET", path, undefined, await this.token("query"));
  }

  async verify(credential, memory = null) {
    return this.request("POST", PATHS.verify, { credential, memory }, await this.token("verify"));
  }

  async merkleProof(memoryId) {
    const path = `${PATHS.merkle}?memory_id=${encodeURIComponent(String(memoryId))}`;
    return this.request("GET", path, undefined, await this.token("verify"));
  }

  async isValid(credential, memory = null) {
    return Boolean((await this.verify(credential, memory)).valid);
  }
}

export function connect(nodeId, opts = {}) {
  return new TrustSwarmClient(nodeId, opts);
}