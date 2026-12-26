# PROGRESS — Automated Assets Sourcing skill

```
STATE
milestone:      M4 — public release v1.0.2 + companion qna-skills v1.0.0   updated: 2026-12-26   by: opencode agent
done:           LICENSE, consumer README, .gitignore, pack-release.sh, qna-skills repo prepared
in flight:      packaging, secret scan, GitHub push + releases
next:           verify GitHub repo/release URLs; record them in the verification log; final checkpoint
blocked by:     none
```

## Summary

Built per approved brief: free-for-commercial sources only; browser + API hybrid; both local folder and global install; stops at the asset kit; three capability tiers; downloaded assets preferred over generated; assets curated/filtered to the user's brief; safe browsing as rule number one. Renamed to **Automated Assets Sourcing** (`automated-assets-sourcing`) at the user's request.

## Milestones

| Milestone | Scope | Status |
| --- | --- | --- |
| M0 | Brief approval (5 decisions + brief) | done |
| M1 | Skill v1.0.0: docs, references, templates, script, tests, install | done |

## File map

| Path | Role |
| --- | --- |
| `SKILL.md` | deliverable skill entry (Agent Skills format) |
| `references/asset-brief.md` | intake, slots, reference analysis |
| `references/sources.md` | approved providers, exclusions, search tips |
| `references/curation.md` | curation hard filters, scorecard, log |
| `references/licensing.md` | licence gate + attribution |
| `references/download-playbook.md` | safe browsing + Tier A/B/C protocols |
| `references/manifest-format.md` | manifest schema + helper commands |
| `scripts/kit_tool.py` | stdlib helper: init/ingest/verify/credits |
| `templates/` | asset-brief, download-list, manifest templates |
| `tests/test_kit_tool.py` | good-kit / bad-kit / ingest tests (incl. `extra_files`) |
| `simulations/run_simulation.py` | offline end-to-end replay S1–S5 (no network) |
| `simulations/SIMULATION-REPORT.md` | checked-in latest simulation report (38/38 PASS) |
| `install.sh` | mirror skill files into skills dir |
| `pack-release.sh` | build release zip/tar.gz/SHA256SUMS from the skill files |
| `LICENSE` / `.gitignore` | MIT © 2026 Lurima12; build/cache/secret ignores |
| `checkpoint.sh` | gate (tests + simulation + install sync) → timestamped snapshot + sha256 |
| `CHECKPOINTS.md` | append-only checkpoint log |
| `DECISIONS.md` | append-only decision log D1.. |
| `_checkpoints/` | snapshot archives + .sha256 |
| `README.md` | human-facing overview + install/use + maintenance |

## Key decisions

- Name: display **Automated Assets Sourcing**, slug `automated-assets-sourcing` (Agent Skills require lowercase-hyphen name matching folder).
- Sources: free-for-commercial only — open/free-license providers + Figma Community / Canva free templates via the user's own session; no paid providers, no trials.
- Download method: browser + API hybrid; own logged-in session only; no credential entry; no bypass; per-asset fallback to Tier B.
- Scope: stops at the asset kit; does not compose the design.
- Capability tiers: A full-auto / B semi-auto / C manual.
- Origin: downloaded only; generated exception requires explicit user request + `origin: "generated"` + approval label.
- Curation: hard filters + 0–10 scorecard (subject, style, composition, technical, licence); one pick + one alternate; `curation-log.md`.
- Safety: safe browsing is non-negotiable #1; script rejects executables/scripts/macros/archives-with-active-members/scripted SVGs/HTML masquerade.
- References: user's existing project examples copied untouched to `references/`, style cues in `references/README.md`; never deliverable assets.
- Strict documentation & checkpoints (D11, R13, C11): every change updates CHANGELOG/PROGRESS/DECISIONS and is snapshotted via `./checkpoint.sh`, gated on tests passing + simulation passing + installed copy in sync.
- Offline simulation (D12, R14, C12): `simulations/run_simulation.py` replays S1 Tier A, S2 Tier B (unsafe inbox + HTML masquerade), S3 safety gate, S4 generated exception, S5 scorecard on synthetic fixtures against the installed tool; report checked in.
- Multi-file slots (D13, C13): `extra_files` skipped by `init`, validated for existence + safety by `verify`.

## Verification log

| Date | Check | Result |
| --- | --- | --- |
| 2026-12-26 | `python3 tests/test_kit_tool.py` | ALL TESTS PASSED (good kit, bad/safety kit, ingest, credits) |
| 2026-12-26 | frontmatter parse + description length | name `automated-assets-sourcing`, description 602 chars, title `# Automated Assets Sourcing` |
| 2026-12-26 | `./install.sh` + `diff -r` source vs installed | 11 files installed; `same` for SKILL.md, references, scripts, templates; no stale `asset-scout` strings |
| 2026-12-26 | smoke kit via installed script incl. `references/natal-playful-ig/` | init → fill licence/curation → verify PASS (0 errors, 1 pre-credits warning) → credits.md written |
| 2026-12-26 | checkpoint #1 `./checkpoint.sh "strict-documentation-and-checkpointing"` | PASS — tests OK, install in sync, archive `_checkpoints/20261226T092825Z_strict-documentation-and-checkpointing.tar.gz`, 22 files, sha256 `354dbd5d5598…b031e` |
| 2026-12-26 | checkpoint #2 `./checkpoint.sh "record-checkpoint-verification"` | PASS — archive `_checkpoints/20261226T092836Z_record-checkpoint-verification.tar.gz`, sha256 `341c398641dd…485d` |
| 2026-12-26 | `python3 tests/test_kit_tool.py` after extra_files fix | ALL TESTS PASSED |
| 2026-12-26 | `python3 simulations/run_simulation.py --out /tmp/opencode/aas-sim --report simulations/SIMULATION-REPORT.md` | ALL SCENARIOS PASSED — S1 17/17, S2 8/8, S3 6/6, S4 4/4, S5 3/3 = 38/38; tool = installed kit_tool.py |
| 2026-12-26 | checkpoint #3 `./checkpoint.sh "offline-simulation-and-extra-files"` | PASS — tests OK, install in sync, simulation OK; archive `_checkpoints/20261226T093433Z_offline-simulation-and-extra-files.tar.gz`, 24 files, sha256 `c48932c7bc63…2f52` |
| 2026-12-26 | checkpoint #4 `./checkpoint.sh "record-simulation-verification"` | recorded in `CHECKPOINTS.md` after this docs update |

## Assumptions

- 2026-12-26: Provider licence summaries dated 2026-12 and marked "verify at download time".
- 2026-12-26: Example references in README use the user's project folders (`natal-playful-ig/`, `coke-poster/`) as illustrative names only; nothing was copied from them.
- 2026-12-26: Python 3 assumed available wherever Tier A/B file operations run; shell fallback documented.

## Open questions / next

- Run a real sourcing pass on a live brief to test curation + a login-gated provider (Figma Community) in practice.
- Optional: small sample `asset-kit/` fixture shipped for demos (currently tests generate fixtures in temp).

## Known issues / limits

- Licence/provider facts are summaries, not legal advice.
- `kit_tool.py` is a consistency/safety gate, not antivirus; zip inspection checks member names/paths only, no deep content scan.
- Visual taste is judged by the agent/user via the scorecard; the script cannot score aesthetics.

## Build / run / review

```bash
cd automated-assets-sourcing
python3 tests/test_kit_tool.py
./install.sh
python3 scripts/kit_tool.py --help
```
