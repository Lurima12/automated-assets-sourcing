# AGENTS.md — Automated Assets Sourcing (skill project)

## Role and goal

You maintain a portable AI-agent skill, **Automated Assets Sourcing** (`automated-assets-sourcing`), that sources free-for-commercial design assets into a verified asset kit. The deliverable is the skill folder itself: `SKILL.md` + `references/` + `scripts/` + `templates/`. Keep `SKILL.md` usable by any agent; keep `references/` accurate and tool-agnostic.

## Read order

1. `PROGRESS.md` — STATE block first.
2. `SPEC.md` — requirements `R1..R14`.
3. `CRITERIA.md` — how good enough is measured (`C1..C13`).
4. `SKILL.md` — the deliverable skill; then the `references/` file you are touching.

## Precedence

User's latest instruction > `SPEC.md` > `CRITERIA.md` > `SKILL.md` details. If two conflict, report the conflict and propose the resolution; never resolve silently.

## Rules

- Change one requirement at a time; smallest useful slice first.
- Run `python3 tests/test_kit_tool.py` after any `scripts/kit_tool.py` edit; it must print `ALL TESTS PASSED`.
- Run `python3 simulations/run_simulation.py` after any change to `SKILL.md`, `references/`, `scripts/`, `templates/`, or `simulations/`; it must print `ALL SCENARIOS PASSED` (offline, no network; it drives the installed copy of `kit_tool.py`, so run `./install.sh` first).
- The installed copy at `~/.config/opencode/skills/automated-assets-sourcing/` is a mirror — run `./install.sh` after editing `SKILL.md`, `references/`, `scripts/`, or `templates/`. Never edit only the installed copy.
- Never invent provider licence facts. Summaries in `references/` are dated and must tell the agent to verify on the asset page.
- Never weaken the safe-browsing rule, the downloaded-not-generated rule, or the licence gate.
- Before a risky/large edit, write the STATE block in `PROGRESS.md` first, then edit.

## Documentation & checkpoints (strict — nothing gets lost)

This project is **strictly documented and frequently checkpointed**. A change is not done until all of these are true:

1. **`CHANGELOG.md`** — entry under `[Unreleased]` or a dated version for every notable change.
2. **`PROGRESS.md`** — STATE block rewritten (milestone, updated date, done, in flight, next, blocked by), plus the verification log row for anything you ran.
3. **`DECISIONS.md`** — append a `D-n` row whenever a decision is made or changed (append-only; never delete history).
4. **`CHECKPOINTS.md` + `_checkpoints/`** — run `./checkpoint.sh "<short label>"`. The script gates on `tests` passing, the simulation passing, and the installed copy being in sync, then writes a timestamped `.tar.gz` + `.sha256` and appends a row. Never hand-edit a checkpoint archive or rewrite the log; never delete old checkpoints.
5. **Docs match behaviour** — if you change `SKILL.md`, `references/`, `scripts/`, or `templates/`, update `SPEC.md` / `CRITERIA.md` / `README.md` in the same change when facts changed. Drift is a bug.

Checkpoint cadence: after every completed task/milestone, before handing off, before any large or risky edit, and at least whenever `tests` + `install` are green. If the gate fails, fix the failure — never bypass it with `--force` or by editing the script to skip checks.

## Stop and ask when

- A request would allow generated assets by default, paid sources, bypassing a login/paywall, or loosening safety checks.
- A check fails twice for the same reason.
- A new requirement grows scope beyond the current milestone.

## Change control

New wish → `CR-n` with its cost → get explicit yes → log in `CHANGELOG.md` under Unreleased → implement → update `SPEC.md`/`CRITERIA.md` if the requirement changes.

## Drift

When `SKILL.md` and `SPEC.md` disagree, fix one and update the other in the same change. `tests/test_kit_tool.py` protects the script contract; `SPEC.md` acceptance checklist protects the skill text.
