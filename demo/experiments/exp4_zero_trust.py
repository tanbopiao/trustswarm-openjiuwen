# -*- coding: utf-8 -*-
"""exp4 · 零信任：作用域越权与来源白名单拦截。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

WHITELIST_SOURCES = {"researcher-01", "researcher-02", "user-verified-01"}


def check_scope(token_scope: str, action: str) -> bool:
    required = {"report": "report", "query": "query", "verify": "verify"}
    return token_scope == required.get(action)


def check_source(source: str) -> bool:
    return source in WHITELIST_SOURCES


def main() -> None:
    print("[exp4] 零信任越权/来源拦截实验")

    # ① 作用域越权：query-only Token 尝试 report
    scope = "query"
    action = "report"
    allowed = check_scope(scope, action)
    print(f"[exp4] Token scope={scope} 请求 {action} → {'ALLOW' if allowed else 'DENY ✅（越权拒绝）'}")

    # ② 来源白名单
    for src in ("researcher-01", "unknown-node"):
        ok = check_source(src)
        print(f"[exp4] 来源 {src} 写入 → {'ALLOW' if ok else 'DENY ✅（白名单外拒绝）'}")

    if check_scope(scope, action):
        raise SystemExit("[exp4] 异常：越权未被拦截")
    print("[exp4] 结论：最小作用域 + 来源白名单双重门，越权与注入被拦截 ✅")


if __name__ == "__main__":
    main()