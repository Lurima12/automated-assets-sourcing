# Curation — Filter to What the User Wants and Needs

Search gives you options; curation gives you a **kit**. The user's brief is the filter — not your own taste, not "popular", not "first result". Every downloaded asset must earn its slot before it is downloaded.

## Principle

1. **User's stated wants first.** The brief's style words, subject, must-avoid list, size/format, and reference cues are hard inputs. If the user said "warm, editorial, no faces", an editorial-looking photo with a face is rejected even if it is beautiful.
2. **Reject early, reject cheaply.** Filter on the thumbnail + page metadata before opening or downloading anything.
3. **One pick per slot, one alternate at most.** Everything else is logged as rejected and not downloaded.
4. **No silent compromise.** If the best candidate only partly fits, mark the slot `needs-review` and say what is off. Do not call it ready.
5. **No generated stand-ins.** A slot with no good match is `blocked`, not invented. (Generated assets only if the user explicitly asks — see SKILL.md Non-negotiables.)

## Hard filters — reject immediately

- Hits any **must-avoid** from the brief
- Wrong **subject/role** for the slot (e.g. a texture for a hero photo)
- **Watermark**, premium/pro/trial badge, or a paid-only download
- Licence fails the gate (see `licensing.md`)
- Unsafe or unreliable source (see "Safe browsing" in `SKILL.md`)
- Format/size that cannot meet a hard minimum even after cropping — unless the brief says a smaller image is acceptable
- Recognisable brand mark, character, or celebrity where the user does not own the rights

## Scorecard (per candidate, per slot)

Score each axis 0–2. Total out of 10.

| Axis | 0 | 1 | 2 |
| --- | --- | --- | --- |
| **Subject match** | wrong subject | loosely related | exactly the role in the slot |
| **Style match** | clashes with brief/reference cues | partly fits the mood | reads like it belongs to the reference direction |
| **Composition fit** | wrong orientation, no room for text/copy | usable with cropping | natural fit (e.g. negative space where the headline goes) |
| **Technical spec** | below minimum / poor quality | meets minimum, heavy crop needed | meets spec with headroom, clean file |
| **Licence cleanliness** | needs legal reading | attribution required or share-alike | no attribution, clear free-commercial terms |

Verdict:

- **8–10 → pick** (`ready` candidate)
- **6–7 → acceptable only if nothing scores 8+**; mark `needs-review` and note the weakness, or keep as alternate
- **0–5 → reject**, log the reason, keep searching

Ties: prefer no-login source → no-attribution licence → higher resolution → editable/vector. When the user said "quick" or "fine is fine", lower the bar to 6+ but say so in the brief's Assumptions.

## Using references in scoring

For each reference, `references/README.md` lists **Borrow** and **Do not copy**. Turn "Borrow" into concrete checks (e.g. "warm cream backgrounds", "big serif headline, sans body", "lots of negative space top-left") and make "Do not copy" rejection triggers (logos, licensed photos, characters, exact layouts). If a candidate matches the reference only because it copies the reference's licensed asset, reject it.

## Curation log

Write `asset-kit/00-brief/curation-log.md`:

```markdown
# Curation Log — <project>

Brief style words: <...>   Must-avoid: <...>

| Slot | Pick (URL) | Score /10 | Why it wins | Alternates reviewed | Rejected and why |
| --- | --- | --- | --- | --- | --- |
| IMG-01 | <page URL> | 9 | warm editorial photo, clean left side for headline, 4000 px | 6 | 4 off-palette; 1 has a face; 1 is 1200 px |
| FONT-01 | <page URL> | 10 | OFL display serif matching the reference | 3 | 2 are all-caps only |
| TPL-01 | — | — | — | 4 | 4 paid or licence-unclear → blocked |
```

## Manifest fields

On each slot add (or keep) a `curation` object:

```json
"curation": {
  "score": 9,
  "why": "warm editorial photo, clean left side for headline, 4000 px",
  "alternates_reviewed": 6,
  "alternates_kept": 1
}
```

`verify` does not score taste; it only checks the file, licence, and spec. The curation log is what lets the user audit *why* a file was chosen. Re-run curation when the user says "not this one" — swap to the alternate or search again, and update both the log and `curation.why`.
