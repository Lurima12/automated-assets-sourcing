#!/usr/bin/env bash
# pack-release.sh [out_dir]
# Build universal release artifacts for Automated Assets Sourcing:
#   automated-assets-sourcing-<version>.zip      (installable skill folder inside)
#   automated-assets-sourcing-<version>.tar.gz
#   SHA256SUMS
# Version is read from SKILL.md metadata. Output defaults to ./dist (git-ignored).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

VERSION="$(grep -m1 '^  version:' SKILL.md | sed -E 's/.*"([^"]+)".*/\1/')"
if [ -z "$VERSION" ]; then
  echo "ERROR: version not found in SKILL.md metadata" >&2
  exit 1
fi
OUT="${1:-dist}"
mkdir -p "$OUT"
OUT_ABS="$(cd "$OUT" && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

NAME="automated-assets-sourcing-${VERSION}"
SRC="$STAGE/$NAME"
mkdir -p "$SRC"
cp SKILL.md README.md LICENSE install.sh "$SRC/"
for d in references scripts templates; do
  mkdir -p "$SRC/$d"
  cp -R "$d/." "$SRC/$d/"
done
find "$SRC" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
find "$SRC" -name '*.pyc' -delete 2>/dev/null || true
chmod +x "$SRC/install.sh" "$SRC/scripts/kit_tool.py"

tar -C "$STAGE" -czf "$OUT_ABS/$NAME.tar.gz" "$NAME"
python3 - "$STAGE" "$NAME" "$OUT_ABS/$NAME.zip" <<'PY'
import os, sys, zipfile
stage, name, out = sys.argv[1:4]
root = os.path.join(stage, name)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk(root):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(base, f)
            z.write(p, os.path.relpath(p, stage))
PY

( cd "$OUT_ABS" && sha256sum "$NAME.zip" "$NAME.tar.gz" > SHA256SUMS )
echo "built in $OUT_ABS:"
echo "  $NAME.zip"
echo "  $NAME.tar.gz"
echo "  SHA256SUMS"
cat "$OUT_ABS/SHA256SUMS"
