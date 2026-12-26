# CRITERIA — how "good enough" is measured

## Quality bar

- `C1` **Frontmatter valid:** `SKILL.md` starts with `---`, has `name: automated-assets-sourcing`, a description ≤1024 characters mentioning sourcing/downloading design assets and free commercial use.
- `C2` **Tests pass:** `python3 tests/test_kit_tool.py` exits 0 and prints `ALL TESTS PASSED`.
- `C3` **Safe browsing enforced:** the bad-kit test proves `verify` exits 1 with errors for: PE executable by magic, `#!/bin/sh` masquerading as `.png`, zip containing `.exe`, SVG with script/event handler, HTML saved as `.jpg`; `ingest` leaves unsafe files in `inbox/`.
- `C4` **Licence gate enforced:** `verify` exits 1 when a `ready` slot lacks commercial/modify permission, attribution text (when required), source page, or author; passes when all are filled.
- `C5` **Dimensions enforced:** `verify` fails a `ready` slot whose real pixel size is below `spec.min_width/min_height`.
- `C6` **Generated assets are an exception:** `verify` warns when a `generated` asset is `ready` without `approved_by_user`; `SKILL.md` states downloaded-not-generated as a non-negotiable.
- `C7` **Installed copy in sync:** `diff -r` between project `SKILL.md`, `references/`, `scripts/`, `templates/` and `~/.config/opencode/skills/automated-assets-sourcing/` shows no differences.
- `C8` **No third-party dependencies:** `kit_tool.py` imports only the Python standard library; `python3 -c "import ast..."` or manual import review confirms.
- `C9` **Curation is explicit:** `references/curation.md` defines hard filters, a 0–10 scorecard with thresholds, a log template; `SKILL.md` Step 3 requires the log before downloads; `templates/manifest.template.json` includes `curation`.
- `C10` **Cold-start read:** a new agent reading only `SKILL.md` can name the tier, produce the brief and slot list, curate, gate, download/hand off, run the four helper commands, and state handoff counts.
- `C11` **Strict documentation & checkpoints:** for every change, `CHANGELOG.md` has an entry, `PROGRESS.md` STATE block is current, `DECISIONS.md` has a `D-n` row for any new/changed decision, and `./checkpoint.sh "<label>"` succeeded — the latest `CHECKPOINTS.md` row's archive exists in `_checkpoints/` and its `.sha256` matches. The checkpoint gate must refuse to run when tests fail, the simulation fails, or the installed copy is out of sync. Snapshot archives must exclude `.git/`, `_checkpoints/`, `dist/`, and caches.
- `C12` **Simulation passes:** `python3 simulations/run_simulation.py` exits 0, prints `ALL SCENARIOS PASSED`, and reports `S1 17/17`, `S2 8/8`, `S3 6/6`, `S4 4/4`, `S5 3/3`; `simulations/SIMULATION-REPORT.md` shows **PASS — 38/38 checks**. Simulation must stay offline (no network calls, synthetic fixtures only) and run the installed `kit_tool.py`.
- `C13` **Multi-file slots:** `init` skips files declared in a slot's `extra_files` (no stray `UNASSIGNED` slots); `verify` errors if an extra file is missing or unsafe.
- `C14` **Release package:** `./pack-release.sh <dir>` builds `automated-assets-sourcing-<version>.zip` and `.tar.gz` whose top-level folder contains `SKILL.md`, `README.md`, `LICENSE`, `install.sh`, `references/`, `scripts/`, `templates/` only; `sha256sum -c SHA256SUMS` passes; extracting the zip and running `python3 scripts/kit_tool.py --help` and `./install.sh` works.
- `C15` **Credential-free repository:** no API keys, tokens, passwords, cookies, private keys or `.env` files in tracked files, commit history, release assets, or remote URLs (secret-pattern scan on `git ls-files` and `git log -p` returns nothing).

## Limits

- Licence and provider facts are summaries dated 2026-12; the skill must always say "verify at download time" — never present them as legal advice.
- Helper script is a safety smoke detector, not antivirus; it never opens/extracts/executes downloads.
- No paid sources, no purchases, no account creation, no credential storage.

## Definition of Ready (before a sourcing run)

- User brief has: deliverable type, size/placement (or explicitly "up to you"), style words, must-avoids, references or "no reference", origin preference (default downloaded).
- Slot list agreed or inferable; target kit path known.

## Definition of Done (each change)

- Relevant `SPEC.md` requirement and `CRITERIA.md` item updated together.
- `python3 tests/test_kit_tool.py` → `ALL TESTS PASSED`.
- `python3 simulations/run_simulation.py` → `ALL SCENARIOS PASSED` (re-run with `--report simulations/SIMULATION-REPORT.md` when skill files changed).
- `./install.sh` run; installed copy matches (`C7`).
- `PROGRESS.md` STATE block, `CHANGELOG.md`, and `DECISIONS.md` (if a decision changed) updated.
- `./checkpoint.sh "<label>"` run successfully; new row in `CHECKPOINTS.md` (`C11`).
