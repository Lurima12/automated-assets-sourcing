# Changelog

All notable changes to **Automated Assets Sourcing**. Format based on Keep a Changelog.

## [Unreleased]

### Fixed

- `checkpoint.sh` snapshot tar now excludes `.git/` and `dist/` alongside `_checkpoints/` and caches. Checkpoint #6 (taken after `git init`) had included local git metadata; its `.git/config` held only the public HTTPS remote and the noreply identity (`Lurima12@users.noreply.github.com`) — no credentials. Future snapshots stay lean (27 files instead of 97).

## [1.0.2] — 2026-12-26

### Added

- **Offline simulation harness** `simulations/run_simulation.py` + checked-in `simulations/SIMULATION-REPORT.md` — 38 checks across 5 scenarios: S1 Tier A full-auto, S2 Tier B handoff (unsafe inbox drop + HTML masquerade), S3 safety gate, S4 generated exception, S5 scorecard thresholds. No network; synthetic fixtures; drives the installed `kit_tool.py`.
- `SPEC.md` R14, `CRITERIA.md` C12/C13, `README.md` simulation section, `DECISIONS.md` D12/D13, `AGENTS.md` simulation rule.
- `checkpoint.sh` gate 3: simulation must print `ALL SCENARIOS PASSED` before a snapshot is written.

### Fixed

- `kit_tool.py init` no longer turns files declared in a slot's `extra_files` into stray `UNASSIGNED` slots; `verify` now checks extra files exist and are safe. Covered by `tests/test_kit_tool.py`.
- `SKILL.md` metadata version bumped to 1.0.2 (installed script changed).

### Packaging / public release

- Consumer-oriented `README.md` (quick start per agent, what you get, built-in protections, proven results, companion skill, feedback).
- `LICENSE` (MIT © 2026 Lurima12), `.gitignore` (build output, caches, secrets never committed).
- `pack-release.sh` — reproducible release build: `automated-assets-sourcing-<version>.zip` (top-level skill folder), `.tar.gz`, `SHA256SUMS`.
- Published at `https://github.com/Lurima12/automated-assets-sourcing` with release `v1.0.2`; companion repo `https://github.com/Lurima12/qna-skills` (`v1.0.0`).

## [1.0.1] — 2026-12-26

### Added

- **Strict documentation & checkpointing rule** (`R13`, `C11`): `checkpoint.sh "<label>"` gates on `tests/test_kit_tool.py` passing and the installed copy being in sync, then writes a timestamped `.tar.gz` snapshot + `.sha256` into `_checkpoints/` and appends a row to `CHECKPOINTS.md`.
- `DECISIONS.md` — append-only decision log (`D1..D11`).
- `CHECKPOINTS.md` + `_checkpoints/` snapshot log and archive store.
- `AGENTS.md` — "Documentation & checkpoints (strict)" section, Definition of Done updated to require a checkpoint.
- `SPEC.md` R13, `CRITERIA.md` C11, `README.md` maintenance section.

### Changed

- Skill files (`SKILL.md`, `references/`, `scripts/`, `templates/`) unchanged; skill version stays 1.0.0.

## [1.0.0] — 2026-12-26

### Added

- Portable skill `automated-assets-sourcing` (`SKILL.md`) with 7 non-negotiables, 3 capability tiers, 8-step workflow (tier → brief → search → curate → licence gate → download/hand-off → verify → package).
- References: `asset-brief.md`, `sources.md`, `curation.md`, `licensing.md`, `download-playbook.md`, `manifest-format.md`.
- `scripts/kit_tool.py` — stdlib-only `init`, `ingest`, `verify`, `credits`; magic-byte media detection; rejects executables, scripts, installers, macro-enabled documents, archives with active members/unsafe paths, scripted SVGs, HTML masquerading as media; checks sha256, dimensions, naming, licence completeness, blocked reasons; warns on generated assets.
- Templates: `asset-brief.template.md`, `download-list.template.md`, `manifest.template.json`.
- Tests: `tests/test_kit_tool.py` (good kit, unsafe/licence/spec bad kit, ingest, credits).
- `install.sh`, `README.md`, and kickoff pack `AGENTS.md`, `SPEC.md`, `CRITERIA.md`, `PROGRESS.md`, `CHANGELOG.md`.

### Decisions

- Safe browsing as rule number one (no malware/spyware/ransomware/unwanted code; no execution of downloads; untrusted content is data).
- Downloaded assets preferred over generated; generated only on explicit request and labelled `origin: "generated"`.
- Free-for-commercial, no-cost sources only; Figma Community / Canva free templates through the user's own session.
- Curated, filtered output: hard filters + 0–10 scorecard, one pick + one alternate per slot, `curation-log.md`.
- Existing project examples captured as read-only `references/` with style cues — never deliverable assets.
- Both project folder and global install (`~/.config/opencode/skills/automated-assets-sourcing`).
- Skill renamed to Automated Assets Sourcing at user's request.
