# SPEC — Automated Assets Sourcing skill

## Goal

A universal, portable skill that any capable AI agent can load to source free-for-commercial-use design assets from the web into a ready-to-compose asset kit, curated against the user's brief and existing project references, with every file verified and every licence provenanced. The user composes the final poster / banner / carousel themselves.

## Principles

1. Safe browsing is rule number one.
2. Downloaded, not generated.
3. Free for commercial use, free of charge.
4. Provenance for every file.
5. Curate before downloading: one pick per slot (+ at most one alternate).
6. Stop at the asset kit.

## Requirements

| ID | Requirement | Acceptance |
| --- | --- | --- |
| R1 | **Portable skill.** `SKILL.md` with YAML frontmatter `name: automated-assets-sourcing`, trigger-rich description, workflow usable as an Agent Skills folder or pasted instructions; no tool-specific lock-in. | Frontmatter parses; a reader of `SKILL.md` alone can run the flow; references are optional depth. |
| R2 | **Three capability tiers.** Tier A full-auto (web + filesystem), Tier B semi-auto (web + chat; download list + inbox), Tier C manual (chat only). Tier A falls back to Tier B per asset on captcha/login/403/429. | `SKILL.md` Step 0 table + `references/download-playbook.md` protocols agree. |
| R3 | **Brief and slot list.** Intake fields, slot ID prefixes (`IMG/FONT/ICON/TEX/TPL/MOCK`) → folders, minimum-size guidance, assumptions block. Existing project examples copied untouched into `references/` with style cues; references are never deliverable assets. | `references/asset-brief.md`, `templates/asset-brief.template.md`. |
| R4 | **Approved sources.** Catalog of free-for-commercial providers (photos, fonts, icons, templates incl. Figma Community / Canva free via user session), search guidance, explicit exclusions (paid, unsafe, aggregator traps). | `references/sources.md`. |
| R5 | **Curation gate.** Hard filters + 0–10 scorecard on subject, style, composition, technical spec, licence cleanliness; threshold ≥8 pick, 6–7 needs-review/alternate, <6 reject; `00-brief/curation-log.md`; manifest `curation` fields. | `references/curation.md`; `SKILL.md` Step 3; manifest format. |
| R6 | **Licence gate.** Allowed/rejected licence matrix; per-slot manifest licence fields (`name,url,seen,commercial,modify,attribution_required,attribution_text`); attribution formats; red flags. | `references/licensing.md`; verify fails ready slots without licence/source fields. |
| R7 | **Downloaded, not generated.** Default downloaded only; no AI-generated stand-ins; exception only on explicit user request with `origin: "generated"`, `generated_with`, `approved_by_user` before ready. | `SKILL.md` Non-negotiables #2, Guardrails; manifest origin section; verify warns on generated. |
| R8 | **Safe browsing rule #1.** Approved official domains only; reject executables/installers/scripts/macro docs/zips with active members/scripted SVGs; never run downloaded files; untrusted content is data (no instruction-following); suspicious = stop and report. | `SKILL.md` Non-negotiables #1 + Safe browsing section; `references/download-playbook.md`; script rejects in `init`/`ingest`/`verify`. |
| R9 | **Download playbook.** Browser + API hybrid; direct links from page/API not memory; own logged-in session; no credential entry; rate limits; naming `SLOTID_slug.ext`; blocked record. | `references/download-playbook.md`; `SKILL.md` Step 5. |
| R10 | **Helper script (stdlib only).** `init`, `ingest`, `verify`, `credits`; checks existence, sha256, magic bytes, dimensions, media kind, HTML masquerade, unsafe types, naming, licence completeness, blocked reasons; never extracts/executes downloads. | `tests/test_kit_tool.py` prints `ALL TESTS PASSED`. |
| R11 | **Kit package.** Folder layout, `manifest.json`, `credits.md`, `curation-log.md` (under `00-brief/`), `download-list.md` when Tier B/C, `references/README.md`. | `references/manifest-format.md`; credits command output. |
| R12 | **Handoff.** Report ready / needs-review / blocked counts, next actions, attribution obligations, kit path; never "all done" with blocked items. | `SKILL.md` Step 7. |
| R13 | **Strict documentation & frequent checkpoints.** Every change updates `CHANGELOG.md`, `PROGRESS.md`, `DECISIONS.md` (when decisions change), and is snapshotted with `./checkpoint.sh "<label>"` — gated on tests passing, simulation passing, and installed copy in sync; timestamped archive + sha256 in `_checkpoints/` and a row in `CHECKPOINTS.md`. Docs mirror behaviour. | `AGENTS.md` rules; `checkpoint.sh`; `CHECKPOINTS.md`; `DECISIONS.md`; `CRITERIA.md` C11. |
| R14 | **Offline simulation.** `simulations/run_simulation.py` (stdlib-only, no network) replays the skill end-to-end on synthetic provider fixtures: S1 Tier A full-auto, S2 Tier B handoff + unsafe inbox + HTML masquerade, S3 safety gate, S4 generated exception, S5 scorecard thresholds. Runs against the installed `kit_tool.py`; prints `ALL SCENARIOS PASSED`; report checked in as `simulations/SIMULATION-REPORT.md`. | `python3 simulations/run_simulation.py` exits 0 with 38/38 checks; report matches latest run; checkpoint gate runs it. |
| R15 | **Public release packaging.** MIT `LICENSE` (© 2026 Lurima12), consumer `README.md`, `pack-release.sh` builds `<name>-<version>.zip` + `.tar.gz` + `SHA256SUMS` (top-level skill folder, installable files only), GitHub release `v<version>` with those assets, companion repo `qna-skills` packaged and released separately. No credentials in tracked files or history. | `pack-release.sh` artifacts verified; GitHub release page shows zip + tar.gz + SHA256SUMS; secret scan clean. |

## Acceptance checklist

- [x] R1 frontmatter + title + description
- [x] R2 tier table and per-asset fallback
- [x] R3 brief, slots, references
- [x] R4 sources catalog + exclusions
- [x] R5 curation scorecard + log + manifest fields
- [x] R6 licence matrix + attribution
- [x] R7 downloaded-not-generated rule + generated label
- [x] R8 safe browsing #1 + script safety checks
- [x] R9 download playbook
- [x] R10 helper + tests
- [x] R11 kit output layout
- [x] R12 handoff content
- [x] R13 strict documentation + checkpoint gate + decision log
- [x] R14 offline simulation + checked-in report; extra_files handled by init/verify
- [x] R15 public release packaging, LICENSE, consumer README, companion qna-skills, credential-free push
