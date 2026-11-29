#!/usr/bin/env bash
# TrustSwarm 合规打包与自检（含解压冒烟）
# 用法：bash tools/build_submission.sh [队伍名] [输出目录]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TEAM="${1:-元极恒一队}"
OUTDIR="${2:-$ROOT/submission}"
NAME="【openJiuwen创新大赛创意作品】${TEAM}.zip"
STAGE="$(mktemp -d)"
SMOKE="$(mktemp -d)"
trap 'rm -rf "$STAGE" "$SMOKE"' EXIT

fail() { echo "❌ $*" >&2; exit 1; }
ok()   { echo "✅ $*"; }

# ---------- 1. 必需文件检查 ----------
REQUIRED=(
  "README.md"
  "run_all.sh"
  "docs/01-作品简介-终稿v2.md"
  "docs/02-创意说明-终稿v2.md"
  "docs/07-技术方案.md"
  "demo/memory_gateway.py"
  "demo/gateway_sim.py"
  "demo/merkle.py"
  "trustswarm/__init__.py"
)
for f in "${REQUIRED[@]}"; do
  [[ -f "$ROOT/$f" ]] || fail "缺少必需文件：$f"
done
ok "必需文件齐全"

PPT="$(find "$ROOT/ppt" -maxdepth 1 -name '*.pptx' | head -n 1 || true)"
[[ -n "$PPT" ]] || fail "缺少创意 PPT（ppt/*.pptx）"
ok "创意 PPT：$(basename "$PPT")"

# ---------- 2. 白名单收集 ----------
mkdir -p "$STAGE/demo/agents" "$STAGE/demo/experiments" "$STAGE/docs" "$STAGE/ppt" \
         "$STAGE/tools" "$STAGE/trustswarm" "$STAGE/tests"
cp "$ROOT/README.md" "$ROOT/run_all.sh" "$ROOT/Makefile" "$ROOT/requirements-dev.txt" "$STAGE/"
cp "$PPT" "$STAGE/ppt/"

# docs：排除内部笔记/内部评估（不进对外包）
for f in "$ROOT"/docs/*.md; do
  base="$(basename "$f")"
  case "$base" in 04-*|08-*|09-*|10-*) continue;; esac
  cp "$f" "$STAGE/docs/"
done

# demo：核心模块 + Agent + 实验 + 容器件（排除缓存/凭据）
cp "$ROOT"/demo/*.py "$STAGE/demo/"
cp "$ROOT"/demo/agents/*.py "$STAGE/demo/agents/"
cp "$ROOT"/demo/experiments/*.py "$STAGE/demo/experiments/"
cp "$ROOT"/demo/Dockerfile "$ROOT"/demo/docker-compose.yml "$ROOT"/demo/README.md "$STAGE/demo/"

# SDK 与测试（便于评审复现）
cp "$ROOT"/trustswarm/*.py "$STAGE/trustswarm/"
cp "$ROOT"/tests/*.py "$STAGE/tests/"

# 工具脚本（便于复现）
cp "$ROOT/tools/build_submission.sh" "$STAGE/tools/" 2>/dev/null || true

# ---------- 3. 黑名单兜底 ----------
BAD=$(find "$STAGE" \( -name '__pycache__' -o -name '*.pyc' -o -name '.env' -o -name '*.token' \
      -o -name '04-*' -o -name '.git' -o -name 'seeds' \) -print || true)
[[ -z "$BAD" ]] || { echo "$BAD"; fail "提交包混入禁止文件"; }
ok "黑名单检查通过"

# ---------- 4. 生成清单 ----------
(
  cd "$STAGE"
  find . -type f ! -name 'submission-manifest.txt' -print0 \
    | sort -z | xargs -0 sha256sum > submission-manifest.txt
)
ok "已生成 submission-manifest.txt"

# ---------- 5. 体积与打包 ----------
SIZE_MB=$(du -sm "$STAGE" | awk '{print $1}')
[[ "$SIZE_MB" -le 500 ]] || fail "体积 ${SIZE_MB}MB 超过 500MB 限制"
mkdir -p "$OUTDIR"
rm -f "$OUTDIR/$NAME"
( cd "$STAGE" && zip -Xrq "$OUTDIR/$NAME" . )
ok "已打包：$OUTDIR/$NAME（${SIZE_MB}MB）"

# ---------- 6. 回读自检 ----------
unzip -l "$OUTDIR/$NAME" | grep -qi "创意PPT\|\.pptx" || fail "zip 内未发现 PPT"
unzip -l "$OUTDIR/$NAME" | grep -qi "04-" && fail "zip 内混入内部笔记"
for f in demo/memory_gateway.py demo/gateway_sim.py demo/merkle.py run_all.sh trustswarm/client.py; do
  unzip -l "$OUTDIR/$NAME" | grep -q " $f$" || fail "zip 内缺少核心文件：$f"
done
ok "回读自检通过"

# ---------- 7. 解压冒烟（提交包必须可运行）----------
unzip -q "$OUTDIR/$NAME" -d "$SMOKE"
( cd "$SMOKE" && bash run_all.sh >/tmp/trustswarm-submission-smoke.log 2>&1 ) \
  || { tail -30 /tmp/trustswarm-submission-smoke.log >&2; fail "提交包解压冒烟失败"; }
ok "解压冒烟通过（bash run_all.sh）"

echo "🎉 提交包就绪：$OUTDIR/$NAME"