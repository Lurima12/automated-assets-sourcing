# Licence Gate

Default policy: **free for commercial use, at no cost, modifications allowed**. When in doubt, exclude the asset. Licence summaries below are a field guide, not legal advice — always confirm the licence on the asset's own page and record the date seen.

## Decision table

| Licence / source | Commercial use | Modify / adapt | Attribution | Verdict |
| --- | --- | --- | --- | --- |
| CC0 1.0 / Public Domain | Yes | Yes | Not required | **ALLOW** |
| CC BY 4.0 / 3.0 / 2.0 | Yes | Yes | Required: author, title, licence, link, changes noted | **ALLOW** with credit |
| CC BY-SA | Yes | Yes | Required + share-alike on the adaptation | **ALLOW only if user accepts share-alike** — default flag `needs-review` |
| CC BY-ND | Yes | No | Required | **BLOCK** for any remix/crop/overlay |
| CC BY-NC, NC-SA, NC-ND | No | — | — | **BLOCK** |
| Unsplash License | Yes | Yes | Not required (appreciated) | **ALLOW** — no selling unmodified copies, no compiling into a competing stock service |
| Pexels License | Yes | Yes | Not required | **ALLOW** — no selling unaltered copies, no implying endorsement, no offensive use of identifiable people |
| Pixabay Content License | Yes | Yes | Not required | **ALLOW** — no selling/distributing unaltered copies, no offensive use of people or trademarks |
| SIL OFL 1.1 (most Google Fonts) | Yes | Yes (reserved font names respected) | Ship the OFL text with the font | **ALLOW** |
| Apache 2.0 / MIT (fonts, icons) | Yes | Yes | Include licence / NOTICE text | **ALLOW** |
| Figma Community file | Per file — read the published licence | Per file | Per file | **ALLOW only if the file page says free for commercial use**; record publisher and licence, duplicate through the user's own Figma account |
| Canva free template / element | Yes, inside Canva | Only inside Canva | Not required | **Use inside Canva only** — do not extract elements as standalone files |
| "Free for personal use", editorial-only, "all rights reserved", unclear/custom, watermarked comps, paid previews, trials | — | — | — | **BLOCK** |

Provider summaries are as of 2026-12; verify at download time.

## Red flags → BLOCK

- Watermark, "preview", "comp", or a download that asks for a card
- Licence page missing, or terms that say "contact us"
- Editorial / press / news use only
- "No modifications", "no resale", "non-commercial"
- Recognisable brand logo, trademarked character, or celebrity likeness
- AI-generated people shown in sensitive or endorsement contexts
- Anything behind a paid plan, trial, or "premium" label

## Record per asset (goes into `manifest.json`)

```json
"license": {
  "name": "CC BY 4.0",
  "url": "https://creativecommons.org/licenses/by/4.0/",
  "seen": "2026-12-26",
  "commercial": true,
  "modify": true,
  "attribution_required": true,
  "attribution_text": "\"Dawn Ridge\" by Jane Doe, CC BY 4.0, via Wikimedia Commons (source URL). Cropped and colour-adjusted."
}
```

`commercial` and `modify` must be `true` for a slot to be `ready`. `attribution_text` is mandatory when `attribution_required` is `true`.

## Attribution string formats

- **CC BY:** `"<Title>" by <Author>, licensed under CC BY 4.0 (<licence URL>). Source: <page URL>. Changes: <cropped/resized/recoloured>.`
- **CC BY-SA:** same as CC BY, plus `Adapted work shared under CC BY-SA 4.0.`
- **Unsplash / Pexels / Pixabay (optional credit):** `Photo: <Author> on <Provider> — <page URL>`
- **Fonts (OFL):** keep the `OFL.txt` beside the font; if you redistribute the font, ship the licence text. Credit line: `<Family> by <Foundry>, SIL Open Font License 1.1.`
- **Icons (MIT):** keep the project's `LICENSE` file next to the icons.

## Licence gate procedure

1. Open the asset's own page (not the search results page).
2. Find the licence name and link; read whether it allows commercial use and modification.
3. Record: licence name, licence URL, date seen, provider, author, page URL.
4. Decide: `allowed` / `allowed-with-credit` / `blocked` (+ reason).
5. If the page states attribution, pre-fill `attribution_text` now — not at the end.

Special cases:

- **People:** provider licences allow commercial use, but identifiable people must not be used in a way that implies endorsement or is offensive. Prefer no recognisable faces for ads/testimonials unless the user has a model release.
- **Logos / brand marks:** only the user's own logo (they supplied it), or a mark the licence explicitly permits. Simple Icons and similar sets are CC0 for the artwork but trademark rights still apply.
- **Figma Community:** free files are published by their authors under whatever licence they chose. If the page does not clearly state free commercial use, block it.
- **Canva:** free templates/elements are licensed for use within Canva. The kit records the template link and slot; the user works in Canva; no raw element extraction.
