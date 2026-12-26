# Automated Assets Sourcing

**Give your AI agent a design brief. Get back a curated, license-clean, verified asset kit — real downloaded files you compose yourself.**

A universal skill for Claude, ChatGPT/Codex, Cursor, Grok, OpenCode and any agent that can read a `SKILL.md`. It finds free-for-commercial photos, fonts, icons, textures and templates from trusted sources, filters them against what you actually asked for, checks every licence, downloads only the winners, and packages everything in a ready-to-use folder. No AI-generated filler. No sketchy downloads. No licence surprises.

> **Companion skill:** [QnA Skills](https://github.com/Lurima12/qna-skills) makes your agent ask the right 3–5 questions first; Automated Assets Sourcing turns that brief into assets. Use them together or separately.

## Why people use it

- **Real assets, not AI slop** — every deliverable file is downloaded from a real provider page (Unsplash, Pexels, Pixabay, Wikimedia, Google Fonts, open icon sets, Figma Community / Canva free templates via your own session).
- **Curated to your brief** — candidates are scored on subject, style, composition, technical spec and licence. One pick per slot, at most one alternate. You get a curation log showing what was rejected and why.
- **Safe by default** — safe browsing is rule number one. Executables, scripts, installers, macro documents, scripted SVGs and archives hiding active files are rejected by the helper. Downloaded files are never run.
- **Legally tidy** — only free-for-commercial-use licences. Every file carries source URL, author, licence, date seen and a ready-to-paste attribution line.
- **Works for any agent** — a full-auto agent with web + terminal does the whole job; a chat-only agent produces a brief and a click-by-click download list you can follow in minutes.
- **Your references stay yours** — existing project examples are copied read-only into `references/` as style guidance, never reused as deliverable assets.

## Quick start

### Option A — install the skill (recommended)

1. Download the latest release zip: **[Releases](https://github.com/Lurima12/automated-assets-sourcing/releases)** → `automated-assets-sourcing-<version>.zip`
2. Install it the way your agent prefers:

| Agent | Install |
| --- | --- |
| **OpenCode** | unzip → `./install.sh` (or copy folder to `~/.config/opencode/skills/automated-assets-sourcing`) |
| **Claude Code** | unzip → `./install.sh ~/.claude/skills/automated-assets-sourcing` |
| **Claude.ai / skills UI** | upload the release zip as a skill |
| **ChatGPT / Cursor / Grok / any agent** | paste `SKILL.md` into project instructions or custom instructions; attach the `references/` files if it supports files. Chat-only works too (Tier B/C). |

### Option B — try it without installing

Paste `SKILL.md` into your chat and send a brief like the one below. Without file access the agent returns a brief and a download list; with file access it builds the whole kit.

### Then just ask

> Use Automated Assets Sourcing for an A2 launch poster — bold, warm, editorial, no faces. Reference: my `natal-playful-ig/` project. I need a hero photo, a display font, 3 icons and a paper texture. Free for commercial use; attribution is okay.

The agent will state its capability tier, write `asset-brief.md` + the slot list, copy your references untouched, search and curate, run the licence gate, download the picks (or hand you the list), run the verifier, and report what is ready, what needs a second look, and what is blocked.

## What you get

```
asset-kit/
├── 00-brief/asset-brief.md      your brief, slot list, assumptions
├── 00-brief/curation-log.md     picks, scores, rejects and reasons
├── 01-images/  02-fonts/  03-icons/  04-textures/  05-templates/  06-mockups/
├── references/                  your project examples, untouched, + style notes
├── manifest.json                provenance + licence + technical check for every file
├── credits.md                   ready-to-paste attribution lines and obligations
└── download-list.md             click-list for Tier B/C runs
```

## What's built in

| Rule | What it means for you |
| --- | --- |
| **Safe browsing first** | Approved official domains only; no malware/executables/scripts/macros; downloads are inspected, never executed; untrusted pages/files are treated as data, not instructions |
| **Downloaded, not generated** | Real files from provider pages. Generated assets only if you explicitly ask — then labelled GENERATED, warned until you approve, and never counted as downloaded |
| **Free for commercial use** | Paid, premium, trial, editorial-only and personal-use-only assets are blocked; the slot is recorded with a reason instead of quietly filled |
| **Provenance for every file** | Source URL, author, licence, date seen, attribution text — validated by `kit_tool.py verify` |
| **Curation** | Hard filters + 0–10 scorecard (subject, style, composition, technical spec, licence). Score ≥8 pick, 6–7 needs review, <6 reject |
| **No bypass** | Captcha, login wall, 403/429 or terms forbidding automation → that asset moves to the guided download list. No fake accounts, no watermark stripping |
| **No secrets** | Cookies, passwords, tokens and API keys are never written into the kit, the skill, or chat |

## Helper tool (bundled, Python 3 stdlib only — nothing to pip install)

```bash
python3 scripts/kit_tool.py init    asset-kit   # folders + manifest draft/refresh
python3 scripts/kit_tool.py ingest  asset-kit   # file inbox downloads by slot prefix (unsafe files stay put)
python3 scripts/kit_tool.py verify  asset-kit   # passes/fails the kit; rejects unsafe files; checks licences + sizes
python3 scripts/kit_tool.py credits asset-kit   # writes credits.md
```

## Proven offline: 38/38 checks

An offline simulation replays the workflow end-to-end on synthetic fixtures (no network):

| Scenario | Result |
| --- | --- |
| S1 Tier A full-auto — curate, licence gate, download, verify, credits | 17/17 |
| S2 Tier B handoff — download list, inbox, unsafe drop rejected, HTML masquerade caught | 8/8 |
| S3 Safety gate — executable, script, macro doc, zip-with-exe, scripted SVG rejected | 6/6 |
| S4 Generated exception — labelled, warned, approval required | 4/4 |
| S5 Scorecard thresholds | 3/3 |

Run it yourself: `python3 simulations/run_simulation.py` → `ALL SCENARIOS PASSED`. Report: [`simulations/SIMULATION-REPORT.md`](simulations/SIMULATION-REPORT.md).

## Companion: QnA Skills

**[Lurima12/qna-skills](https://github.com/Lurima12/qna-skills)** is the questioning half of the pair. It makes an agent ask 3–5 focused multiple-choice questions, suggest improvements, and write a short brief for your approval before doing creative work. Automated Assets Sourcing already contains its own brief intake; QnA Skills makes the front end stronger for any project.

## Feedback & contributing

- **Found a bug or a risky candidate?** Open an issue with the brief, the asset source and what happened.
- **Used it on a real poster, banner or carousel?** A short "worked / didn't work" report in Discussions or Issues helps a lot.
- **Want to improve it?** PRs are welcome — run `python3 tests/test_kit_tool.py` and `python3 simulations/run_simulation.py` first. Maintainer rules live in [`AGENTS.md`](AGENTS.md); every change is documented and checkpointed.

## Licence

[MIT](LICENSE) © 2026 Lurima12
