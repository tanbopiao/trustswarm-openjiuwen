/**
 * TrustSwarm TypeScript SDK v0 · HTTP 客户端
 *
 * 四步主链路：issue_token → report → query → verify（+ merkleProof）。
 * 纯 fetch 实现，Node ≥ 18；鉴权错误与网络错误分开抛出。
 */
export class TrustSwarmError extends Error {}
export class GatewayUnavailable extends TrustSwarmError {}
export class AuthError extends TrustSwarmError {}

export interface ClientOptions {
  baseUrl?: string;
  apiKey?: string;
  timeout?: number;
}

export interface Credential {
  memory_id?: string;
  entry_hash?: string;
  merkle_root?: string;
  merkle_path?: Array<{ side: string; hash: string }>;
  leaf?: string;
  memory?: Record<string, unknown>;
  [k: string]: unknown;
}

const PATHS = {
  issue: process.env.FM_ISSUE_PATH ?? "/issue/",
  report: process.env.FM_REPORT_PATH ?? "/a2a/report",
  query: process.env.FM_QUERY_PATH ?? "/a2a/query",
  verify: process.env.FM_VERIFY_PATH ?? "/a2a/verify",
  merkle: process.env.FM_MERKLE_PATH ?? "/merkle/proof",
};

function pick(body: any, ...keys: string[]): any {
  for (const k of keys) if (body?.[k] !== undefined) return body[k];
  const payload = body?.payload ?? body?.data ?? {};
  for (const k of keys) if (payload?.[k] !== undefined) return payload[k];
  return undefined;
}

export class TrustSwarmClient {
  readonly nodeId: string;
  readonly baseUrl: string;
  readonly apiKey: string;
  readonly timeout: number;
  private tokens = new Map<string, string>();

  constructor(nodeId: string, opts: ClientOptions = {}) {
    this.nodeId = nodeId;
    this.baseUrl = (opts.baseUrl ?? process.env.FM_API_BASE ?? "https://api.huodouai.com").replace(/\/$/, "");
    this.apiKey = opts.apiKey ?? process.env.FM_API_KEY ?? "";
    this.timeout = opts.timeout ?? 15000;
  }

  private async request(method: string, path: string, payload?: unknown, token?: string): Promise<any> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeout);
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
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

  async token(scope: string): Promise<string> {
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

  async report(memory: Record<string, unknown>, trust = "observed"): Promise<any> {
    return this.request("POST", PATHS.report, { memory, trust_level: trust }, await this.token("report"));
  }

  async query(subject: string): Promise<any> {
    const path = `${PATHS.query}?subject=${encodeURIComponent(subject)}`;
    return this.request("GET", path, undefined, await this.token("query"));
  }

  async verify(credential: Credential, memory?: Record<string, unknown> | null): Promise<any> {
    return this.request("POST", PATHS.verify, { credential, memory: memory ?? null }, await this.token("verify"));
  }

  async merkleProof(memoryId: string | number): Promise<any> {
    const path = `${PATHS.merkle}?memory_id=${encodeURIComponent(String(memoryId))}`;
    return this.request("GET", path, undefined, await this.token("verify"));
  }

  async isValid(credential: Credential, memory?: Record<string, unknown> | null): Promise<boolean> {
    return Boolean((await this.verify(credential, memory)).valid);
  }
}

export function connect(nodeId: string, opts: ClientOptions = {}): TrustSwarmClient {
  return new TrustSwarmClient(nodeId, opts);
}