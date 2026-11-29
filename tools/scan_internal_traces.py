# -*- coding: utf-8 -*-
"""对外发布痕迹分级扫描

P0（必须移除）：内部锚点、裁决人口径、真值序号
P1（建议中性化）：内部体系代号
P2（可保留）：通用工程词（Merkle / 零信任 / 凭证 / 门控演进 / 稳态）

默认只扫“对外可见”文件；seeds/ 与 docs/08-10 等内部材料不在公开范围。
用法：
  python3 tools/scan_internal_traces.py --root . [--strict] [--json]
"""
import argparse
import json
import os
import re
import sys

RULES = {
    "P0": [
        "Ω₀⊂⊙∞⊂Ω",
        "DID-BR-000002",
        "ZONGYUAN-ROOT",
        "宗源令",
        "truth_count",
        "112342",
        "AXIOMGATE-ILOCK",
    ],
    "P1": [
        "元极恒一",
        "GASA",
        "AxiomGate",
        "AXIOMGATE",
        "ZONGYUAN",
        "宗源",
    ],
}

PUBLIC_PATHS = [
    "README.md",
    "CHANGELOG.md",
    "demo/",
    "trustswarm/",
    "sdk-ts/src/",
    "sdk-ts/dist/",
    "sdk-ts/test/",
    "tests/",
    "docs/01-作品简介-终稿v2.md",
    "docs/02-创意说明-终稿v2.md",
    "docs/03-进化路线图.md",
    "docs/05-演示主链路脚本-v1.md",
    "docs/06-OPC组复用包-大纲.md",
    "docs/07-技术方案.md",
    "docs/simulation_report.md",
    "docs/对外发布痕迹分级-20261129.md",
]
EXCLUDE_DIRS = {".git", "submission", "seeds", "__pycache__", "node_modules", "demo-video"}
EXCLUDE_PREFIX = ("docs/04-", "docs/08-", "docs/09-", "docs/10-", "docs/对外发布痕迹分级-")


def is_public(rel: str) -> bool:
    if rel.startswith(EXCLUDE_PREFIX):
        return False
    return any(rel == p or rel.startswith(p) for p in PUBLIC_PATHS)


def iter_text_files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if not is_public(rel):
                continue
            if not name.endswith((".md", ".py", ".ts", ".js", ".mjs", ".json", ".sh", ".yml", ".yaml", ".txt")):
                continue
            yield rel, path


def scan(root: str):
    hits = []
    for rel, path in iter_text_files(root):
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            hits.append({"level": "ALERT", "file": rel, "line": 0, "pattern": "", "message": str(exc)})
            continue
        for level, patterns in RULES.items():
            for pattern in patterns:
                for m in re.finditer(re.escape(pattern), text):
                    line = text.count("\n", 0, m.start()) + 1
                    hits.append({"level": level, "file": rel, "line": line, "pattern": pattern})
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description="对外发布痕迹分级扫描")
    ap.add_argument("--root", default=".")
    ap.add_argument("--strict", action="store_true", help="P0 命中时返回非零")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    hits = scan(os.path.abspath(args.root))
    p0 = [h for h in hits if h["level"] == "P0"]
    p1 = [h for h in hits if h["level"] == "P1"]

    if args.json:
        print(json.dumps({"p0": p0, "p1": p1}, ensure_ascii=False, indent=2))
    else:
        print(f"[trace-scan] 对外可见文件命中：P0={len(p0)} P1={len(p1)}")
        for level, items in (("P0", p0), ("P1", p1)):
            for h in items[:30]:
                print(f"  {level} {h['file']}:{h['line']}  {h['pattern']}")
            if len(items) > 30:
                print(f"  {level} ... 其余 {len(items) - 30} 条")
        print("[trace-scan] P0=必须移除；P1=建议中性化；P2（通用工程词）不在扫描范围")

    if args.strict and p0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())