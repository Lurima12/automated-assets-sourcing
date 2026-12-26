# Download List — <project-name>

- **Kit folder:** `asset-kit/`
- **How to use:** save each file into the folder shown, using the filename shown (keep the `SLOT-ID_` prefix so `kit_tool.py ingest` can file it). If the site gives a different name, rename it to match.
- **Safety:** download only from the page links below, using the site's own button. Do not run installers, scripts, or "download manager" tools; do not accept browser-extension prompts. If a page looks wrong, skip it and tell me.

| Slot ID | Candidate page | What to click | Save to | Licence | Attribution? |
| --- | --- | --- | --- | --- | --- |
| IMG-01 | <https://...> | "Download free" | `asset-kit/inbox/IMG-01_<slug>.jpg` | Unsplash License | No |
| FONT-01 | <https://fonts.google.com/...> | "Get font" → download family | `asset-kit/inbox/FONT-01_<family>.zip` | OFL 1.1 | Ship OFL.txt |
| ICON-01 | <https://...> | SVG download | `asset-kit/inbox/ICON-01_<name>.svg` | MIT | Licence file |
| TEX-01 | <https://...> | "Download" | `asset-kit/inbox/TEX-01_<slug>.png` | CC0 | No |

## Blocked / alternatives

| Slot ID | Why | What you can do |
| --- | --- | --- |
| TPL-01 | <reason> | <download by hand / pick alternative / drop slot> |

## Note

This list was produced without downloading files (Tier B/C). After you save the files into `asset-kit/inbox/`, run:

```bash
python3 scripts/kit_tool.py ingest asset-kit
python3 scripts/kit_tool.py verify asset-kit
python3 scripts/kit_tool.py credits asset-kit
```
