#!/usr/bin/env bash
# checkpoint.sh "<label>" — verify, then write a timestamped snapshot of the project.
#
# Gate (aborts on failure, nothing is written):
#   1. python3 tests/test_kit_tool.py passes
#   2. installed copy (if present) is in sync with SKILL.md, references/, scripts/, templates/
#   3. python3 simulations/run_simulation.py prints ALL SCENARIOS PASSED
# Writes:
#   _checkpoints/<UTC timestamp>_<slug>.tar.gz (+ .sha256)
#   appends a row to CHECKPOINTS.md
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

LABEL="${1:-checkpoint}"
DEST="${AAS_SKILLS_DIR:-$HOME/.config/opencode/skills/automated-assets-sourcing}"

echo "== gate 1/3: tests =="
if ! python3 tests/test_kit_tool.py > /tmp/aas-test-output.$$ 2>&1; then
  echo "ABORT: tests failed — see output below"
  tail -30 /tmp/aas-test-output.$$
  rm -f /tmp/aas-test-output.$$
  exit 1
fi
if ! grep -q "ALL TESTS PASSED" /tmp/aas-test-output.$$; then
  echo "ABORT: tests did not print ALL TESTS PASSED"
  tail -30 /tmp/aas-test-output.$$
  rm -f /tmp/aas-test-output.$$
  exit 1
fi
rm -f /tmp/aas-test-output.$$
echo "   tests OK"

echo "== gate 2/3: installed copy in sync =="
if [ -d "$DEST" ]; then
  for x in SKILL.md references scripts templates; do
    if ! diff -r "$x" "$DEST/$x" > /dev/null 2>&1; then
      echo "ABORT: installed copy differs for '$x'. Run ./install.sh first."
      exit 1
    fi
  done
  echo "   install in sync ($DEST)"
else
  echo "   no installed copy at $DEST — skipped"
fi

echo "== gate 3/3: simulation =="
if ! python3 simulations/run_simulation.py > /tmp/aas-sim-output.$$ 2>&1; then
  echo "ABORT: simulation failed — see output below"
  tail -40 /tmp/aas-sim-output.$$
  rm -f /tmp/aas-sim-output.$$
  exit 1
fi
if ! grep -q "ALL SCENARIOS PASSED" /tmp/aas-sim-output.$$; then
  echo "ABORT: simulation did not print ALL SCENARIOS PASSED"
  tail -40 /tmp/aas-sim-output.$$
  rm -f /tmp/aas-sim-output.$$
  exit 1
fi
rm -f /tmp/aas-sim-output.$$
echo "   simulation OK (S1–S5)"

TS="$(date -u +%Y%m%dT%H%M%SZ)"
SLUG="$(printf '%s' "$LABEL" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | tr -cd 'a-z0-9_-' | cut -c1-40)"
[ -n "$SLUG" ] || SLUG="checkpoint"
mkdir -p _checkpoints
ARCHIVE="_checkpoints/${TS}_${SLUG}.tar.gz"

tar --exclude='./_checkpoints' --exclude='./.git' --exclude='./dist' --exclude='__pycache__' --exclude='*.pyc' -czf "$ARCHIVE" .
SHA="$(sha256sum "$ARCHIVE" | awk '{print $1}')"
printf '%s  %s\n' "$SHA" "$ARCHIVE" > "${ARCHIVE}.sha256"
FILES="$(tar -tzf "$ARCHIVE" | grep -vc '/$' || true)"

if [ ! -f CHECKPOINTS.md ]; then
  cat > CHECKPOINTS.md <<'HEADER'
# Checkpoints — Automated Assets Sourcing

Every row is a verified snapshot (`tests` passed + simulation passed + installed copy in sync). Archives live in `_checkpoints/`.
Do not delete old rows; append new ones with `./checkpoint.sh "<label>"`.

| # | Date (UTC) | Label | Archive | SHA-256 (first 12) | Files |
| --- | --- | --- | --- | --- | --- |
HEADER
fi

NUM=$(( $(grep -cE '^\| [0-9]+ ' CHECKPOINTS.md || true) + 1 ))
printf '| %s | %s | %s | `%s` | `%s` | %s |\n' "$NUM" "$TS" "$LABEL" "$ARCHIVE" "${SHA:0:12}" "$FILES" >> CHECKPOINTS.md

echo "== checkpoint #$NUM written =="
echo "archive : $ARCHIVE"
echo "sha256  : $SHA"
echo "files   : $FILES"
