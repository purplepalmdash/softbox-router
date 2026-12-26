#!/bin/bash
# 构建面向新用户的交付包（tar.gz）
# 用法：bash scripts/build-release.sh [输出路径]
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${VERSION:-1.0.1}"
OUT="${1:-dist/softbox-router-v${VERSION}.tar.gz}"
mkdir -p "$(dirname "$OUT")"
tar --sort=name --mtime='2026-12-26 00:00:00 UTC' --owner=0 --group=0 --numeric-owner \
  --exclude='__pycache__' --exclude='*.pyc' --exclude='.temp' --exclude='dist' \
  -cf - README.md ROADMAP.md CHANGELOG.md RELEASE_NOTES.md LICENSE \
  CONTRIBUTING.md SECURITY.md CODE_OF_CONDUCT.md \
  install.sh docs configs dashboard scripts vendor | gzip -n > "$OUT"
( cd "$(dirname "$OUT")" && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256" )
echo "built:   $OUT"
echo "sha256:  $(cut -d' ' -f1 "$OUT.sha256")"
echo "size:    $(du -h "$OUT" | cut -f1)"
echo "files:   $(tar -tzf "$OUT" | wc -l)"
