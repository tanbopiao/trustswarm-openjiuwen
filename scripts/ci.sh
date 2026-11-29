#!/usr/bin/env bash
# 平台无关 CI：编译 → 单元测试 → 全量闭环。可挂 GitHub/AtomGit/本地 cron。
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m py_compile demo/*.py demo/agents/*.py demo/experiments/*.py trustswarm/*.py tests/*.py
python3 -m unittest discover -s tests -v
bash run_all.sh