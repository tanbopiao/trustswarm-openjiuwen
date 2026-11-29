#!/usr/bin/env bash
# 平台无关 CI：编译 → 单测/闭环 → 痕迹扫描 → TypeScript SDK（有 Node 时）
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m py_compile demo/*.py demo/agents/*.py demo/experiments/*.py trustswarm/*.py tests/*.py
python3 -m unittest discover -s tests -v
python3 tools/scan_internal_traces.py --root . --strict
bash run_all.sh

if command -v node >/dev/null 2>&1; then
  ( cd sdk-ts && npm test )
else
  echo "[ci] node 不可用，跳过 TypeScript SDK 测试"
fi