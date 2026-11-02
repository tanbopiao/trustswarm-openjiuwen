#!/usr/bin/env bash
# TrustSwarm 合规打包与自检
# 用法：bash tools/build_submission.sh [队伍名] [输出目录]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TEAM="${1:-元极恒一队}"
OUTDIR="${2:-$ROOT/submission}"
NAME="【openJiuwen创新大赛创意作品】${TEAM}.zip"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

fail() { echo "❌ $*" >&2; exit 1; }
ok()   { echo "✅ $*"; }

# ---------- 1. 必需文件检查 ----------
REQUIRED=(
  "README.md"
  "docs/01-作品简介-终稿v2.md"
  "docs/02-创意说明-终稿v2.md"
  "docs/07-技术方案.md"
)
for f in "${REQUIRED[@]}"; do
  [[ -f "$ROOT/$f" ]] || fail "缺少必需文件：$f"
done
ok "必需文件齐全"

PPT="$(find "$ROOT/ppt" -maxdepth 1 -name '*.pptx' | head -n 1 || true)"
[[ -n "$PPT" ]] || fail "缺少创意 PPT（ppt/*.pptx）"
ok "创意 PPT：$(basename "$PPT")"

# ---------- 2. 白名单收集 ----------
mkdir -p "$STAGE/demo" "$STAGE/docs" "$STAGE/ppt" "$STAGE/tools"
cp "$ROOT/README.md" "$STAGE/"
cp "$PPT" "$STAGE/ppt/"

# docs：排除内部笔记
for f in "$ROOT"/docs/*.md; do
  base="$(basename "$f")"
  [[ "$base" == 04-* ]] && continue
  cp "$f" "$STAGE/docs/"
done

# demo：排除缓存/凭据
cp "$ROOT"/demo/run_demo.py "$ROOT"/demo/explanation_ledger.py "$ROOT"/demo/lifecycle.py "$ROOT"/demo/Dockerfile "$ROOT"/demo/docker-compose.yml "$ROOT"/demo/README.md "$STAGE/demo/"
mkdir -p "$STAGE/demo/agents" "$STAGE/demo/experiments"
cp "$ROOT"/demo/agents/*.py "$STAGE/demo/agents/"
cp "$ROOT"/demo/experiments/*.py "$STAGE/demo/experiments/" 2>/dev/null || true

# 工具脚本（便于复现）
cp "$ROOT/tools/build_submission.sh" "$STAGE/tools/" 2>/dev/null || true

# ---------- 3. 黑名单兜底 ----------
BAD=$(find "$STAGE" \( -name '__pycache__' -o -name '*.pyc' -o -name '.env' -o -name '*.token' -o -name '04-*' -o -name '.git' \) -print || true)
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
ok "回读自检通过"
echo "🎉 提交包就绪：$OUTDIR/$NAME"