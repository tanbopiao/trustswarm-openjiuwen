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

export declare class TrustSwarmError extends Error {}
export declare class GatewayUnavailable extends TrustSwarmError {}
export declare class AuthError extends TrustSwarmError {}

export declare class TrustSwarmClient {
  readonly nodeId: string;
  readonly baseUrl: string;
  readonly apiKey: string;
  readonly timeout: number;
  constructor(nodeId: string, opts?: ClientOptions);
  token(scope: string): Promise<string>;
  report(memory: Record<string, unknown>, trust?: string): Promise<any>;
  query(subject: string): Promise<any>;
  verify(credential: Credential, memory?: Record<string, unknown> | null): Promise<any>;
  merkleProof(memoryId: string | number): Promise<any>;
  isValid(credential: Credential, memory?: Record<string, unknown> | null): Promise<boolean>;
}

export declare function connect(nodeId: string, opts?: ClientOptions): TrustSwarmClient;