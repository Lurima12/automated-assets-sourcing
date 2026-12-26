#!/usr/bin/env bash
# Mirror the skill files into a skills directory (default: OpenCode global skills).
# Usage: ./install.sh [destination_dir]
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${1:-$HOME/.config/opencode/skills/automated-assets-sourcing}"

mkdir -p "$DEST"
cp "$SRC/SKILL.md" "$DEST/SKILL.md"
for d in references scripts templates; do
  mkdir -p "$DEST/$d"
  cp -R "$SRC/$d/." "$DEST/$d/"
done
echo "installed: $DEST"
echo "files: $(find "$DEST" -type f | wc -l)"
