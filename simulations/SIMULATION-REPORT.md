# Simulation Report — Automated Assets Sourcing

- **Run:** 2026-12-26 09:34 UTC
- **Tool under test:** `/home/amr/.config/opencode/skills/automated-assets-sourcing/scripts/kit_tool.py`
- **Mode:** offline replay on synthetic provider fixtures — no network, no live provider pages, no real licences claimed
- **Result:** **PASS** — 38/38 checks passed across 5 scenarios

| Scenario | Checks | Result |
| --- | --- | --- |
| S1 — Tier A full-auto: curate -> licence gate -> download -> verify -> credits | 17/17 | PASS |
| S2 — Tier B handoff: download-list -> inbox -> ingest (unsafe + HTML drop) -> verify | 8/8 | PASS |
| S3 — Safety gate: forbidden file types rejected | 6/6 | PASS |
| S4 — Generated exception: labelled, warned, approval required | 4/4 | PASS |
| S5 — Scorecard thresholds | 3/3 | PASS |

## What each scenario proves

- **S1 Tier A:** the scorer picks the highest-scoring candidate per slot, rejects must-avoid / premium / low-res / NC / personal-use candidates, logs one alternate without downloading it, blocks a slot with no eligible candidate instead of generating one, keeps the user's reference untouched, packages the kit, passes `verify`, and generates the CC BY attribution line in `credits.md`.
- **S2 Tier B:** a download list can be handed to the user; `ingest` files good downloads by slot prefix, leaves unsafe files in `inbox/`, `verify` catches an HTML login page saved as `.jpg`, and the kit passes only after the bad download is removed and the slots are recorded as blocked.
- **S3 Safety gate:** PE executable, shell script, HTML masquerade, zip with `payload.exe`, scripted SVG, macro-enabled document and ELF binary are all rejected by `init`/`verify`.
- **S4 Generated exception:** a generated asset is labelled, warned until approved, shown as GENERATED in credits, and cannot be relabelled `downloaded` without a real source.
- **S5 Scorecard:** low score blocks, mid score becomes needs-review, high score is picked with an alternate kept.

## Limits (honest scope)

- This simulation validates the workflow rules, decision gates, helper tooling, and package contract. It does **not** exercise live provider websites, real downloads, account login (Figma Community / Canva), or real provider terms — those are validated in a live Tier A/B run.
- Fixture files are synthetic (solid-colour PNGs, a stub TTF, minimal SVGs) and scaled down; they are not deliverables.
- Licence/provider facts remain summaries to verify at download time.
