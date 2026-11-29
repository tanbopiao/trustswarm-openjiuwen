# -*- coding: utf-8 -*-
"""真实网关联调检查

两种模式：
  --probe   匿名探测真实网关端点（不发送任何密钥），输出状态码与返回摘要
  默认      读取 FM_API_BASE / FM_API_KEY / FM_NODE_ID，按四步契约做认证联调

无凭据时明确 SKIP，不伪造成功；不在输出中打印 api_key。
支持真实网关的附加头（如 X-Directory-Tree-Version）与 X-API-Key 鉴权模式。

用法：
  python3 scripts/live_contract_check.py --probe
  python3 scripts/live_contract_check.py
  python3 scripts/live_contract_check.py --auth-mode x-api-key --header "X-Directory-Tree-Version: 2026-11-29"
"""
import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

PATHS = {
    "issue": os.environ.get("FM_ISSUE_PATH", "/issue/"),
    "report": os.environ.get("FM_REPORT_PATH", "/a2a/report"),
    "query": os.environ.get("FM_QUERY_PATH", "/a2a/query"),
    "verify": os.environ.get("FM_VERIFY_PATH", "/a2a/verify"),
}

PROBE_CASES = [
    ("POST", "/issue/", {"api_key": "", "node_id": "probe", "scope": "report"}),
    ("GET", "/a2a/query?subject=probe", None),
    ("POST", "/a2a/verify", {"credential": {}}),
    ("GET", "/merkle/proof?memory_id=m-0001", None),
    ("POST", "/a2a/register", {"name": "probe"}),
]


def call(method, url, payload=None, token=None, extra_headers=None, auth_mode="bearer", timeout=20):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        if auth_mode == "x-api-key":
            req.add_header("X-API-Key", token)
        else:
            req.add_header("Authorization", f"Bearer {token}")
    for k, v in (extra_headers or {}).items():
        req.add_header(k, v)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode())
            status = resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")[:300]
        status = exc.code
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        body = str(exc)
        status = 0
    return {"status": status, "latency_ms": round((time.perf_counter() - t0) * 1000, 1), "body": body}


def pick(body, *keys):
    if not isinstance(body, dict):
        return None
    for k in keys:
        if body.get(k) is not None:
            return body[k]
    payload = body.get("payload") or body.get("data") or {}
    if isinstance(payload, dict):
        for k in keys:
            if payload.get(k) is not None:
                return payload[k]
    return None


def probe(base):
    results = {"result": "PROBE", "base": base, "endpoints": {}}
    for method, path, payload in PROBE_CASES:
        results["endpoints"][f"{method} {path}"] = call(method, base + path, payload, timeout=12)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="TrustSwarm 真实网关联调检查")
    ap.add_argument("--base", default=os.environ.get("FM_API_BASE", "https://api.huodouai.com"))
    ap.add_argument("--api-key", default=os.environ.get("FM_API_KEY", ""))
    ap.add_argument("--node-id", default=os.environ.get("FM_NODE_ID", ""))
    ap.add_argument("--probe", action="store_true", help="匿名探测端点，不发送凭据")
    ap.add_argument("--auth-mode", choices=["bearer", "x-api-key"], default=os.environ.get("FM_AUTH_MODE", "bearer"))
    ap.add_argument("--header", action="append", default=[], help='附加头，如 "X-Directory-Tree-Version: 2026-11-29"')
    args = ap.parse_args()

    base = args.base.rstrip("/")
    if args.probe:
        return probe(base)

    extra = {}
    for h in args.header:
        if ":" in h:
            k, v = h.split(":", 1)
            extra[k.strip()] = v.strip()

    missing = [k for k, v in (("FM_API_KEY", args.api_key), ("FM_NODE_ID", args.node_id)) if not v]
    if missing:
        print(json.dumps({
            "result": "SKIP",
            "reason": "缺少一次性沙箱凭据：" + ", ".join(missing),
            "note": "本脚本不会伪造联调成功；可先用 --probe 做匿名契约探测。",
            "probe_hint": "python3 scripts/live_contract_check.py --probe",
        }, ensure_ascii=False, indent=2))
        return 0

    results = {"result": "RUN", "base": base, "node_id": args.node_id,
               "auth_mode": args.auth_mode, "steps": {}}

    issue = call("POST", base + PATHS["issue"],
                 {"api_key": args.api_key, "scope": "report", "node_id": args.node_id},
                 extra_headers=extra, auth_mode=args.auth_mode)
    results["steps"]["issue"] = issue
    token = pick(issue.get("body"), "access_token", "token", "api_key")
    if issue["status"] != 200 or not token:
        results["result"] = "FAIL"
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 1

    memory = {"subject": "联调探针", "claim": "trustswarm live contract check", "source": args.node_id}
    report = call("POST", base + PATHS["report"], {"memory": memory}, token,
                  extra_headers=extra, auth_mode=args.auth_mode)
    results["steps"]["report"] = report
    mid = pick(report.get("body"), "memory_id")
    if report["status"] != 200 or mid is None:
        results["result"] = "FAIL"
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 1

    query = call("GET", base + PATHS["query"] + "?subject=" + urllib.parse.quote("联调探针", safe=""),
                 None, token, extra_headers=extra, auth_mode=args.auth_mode)
    results["steps"]["query"] = query

    verify = call("POST", base + PATHS["verify"],
                  {"credential": report.get("body"), "memory": memory},
                  token, extra_headers=extra, auth_mode=args.auth_mode)
    results["steps"]["verify"] = verify
    results["valid"] = bool(pick(verify.get("body"), "valid"))
    results["result"] = "PASS" if results["valid"] else "FAIL"
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if results["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())