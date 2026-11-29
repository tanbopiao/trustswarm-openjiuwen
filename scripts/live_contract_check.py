# -*- coding: utf-8 -*-
"""真实网关联调就绪检查

读取 FM_API_BASE / FM_API_KEY / FM_NODE_ID，按四步契约调用真实网关：
  issue_token → report → query → verify
无凭据时明确 SKIP，不伪造成功；不在输出中打印 api_key。

用法：
  python3 scripts/live_contract_check.py
  python3 scripts/live_contract_check.py --base ... --node-id ... --api-key ...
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


def call(method, url, payload=None, token=None, timeout=20):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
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


def main() -> int:
    ap = argparse.ArgumentParser(description="TrustSwarm 真实网关联调就绪检查")
    ap.add_argument("--base", default=os.environ.get("FM_API_BASE", ""))
    ap.add_argument("--api-key", default=os.environ.get("FM_API_KEY", ""))
    ap.add_argument("--node-id", default=os.environ.get("FM_NODE_ID", ""))
    args = ap.parse_args()

    missing = [k for k, v in (("FM_API_BASE", args.base), ("FM_API_KEY", args.api_key), ("FM_NODE_ID", args.node_id)) if not v]
    if missing:
        print(json.dumps({
            "result": "SKIP",
            "reason": "缺少一次性沙箱凭据：" + ", ".join(missing),
            "note": "本脚本不会伪造联调成功；配置凭据后重跑。",
        }, ensure_ascii=False, indent=2))
        return 0

    base = args.base.rstrip("/")
    results = {"result": "RUN", "base": base, "node_id": args.node_id, "steps": {}}

    issue = call("POST", base + PATHS["issue"],
                 {"api_key": args.api_key, "scope": "report", "node_id": args.node_id})
    results["steps"]["issue"] = issue
    token = pick(issue.get("body"), "access_token", "token")
    if issue["status"] != 200 or not token:
        results["result"] = "FAIL"
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 1

    memory = {"subject": "联调探针", "claim": "trustswarm live contract check", "source": args.node_id}
    report = call("POST", base + PATHS["report"], {"memory": memory}, token)
    results["steps"]["report"] = report
    mid = pick(report.get("body"), "memory_id")
    if report["status"] != 200 or mid is None:
        results["result"] = "FAIL"
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 1

    qtoken = pick(call("POST", base + PATHS["issue"],
                       {"api_key": args.api_key, "scope": "query", "node_id": args.node_id}).get("body"),
                  "access_token", "token")
    query = call("GET", base + PATHS["query"] + "?subject=" + urllib.parse.quote("联调探针", safe=""), None, qtoken)
    results["steps"]["query"] = query

    verify = call("POST", base + PATHS["verify"],
                  {"credential": report.get("body"), "memory": memory})
    results["steps"]["verify"] = verify
    results["valid"] = bool(pick(verify.get("body"), "valid"))
    results["result"] = "PASS" if results["valid"] else "FAIL"
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if results["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())