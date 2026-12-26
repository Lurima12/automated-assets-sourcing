# Approved Sources

Only pull from sources in this file (or a source the user explicitly adds and that passes the licence gate). Prefer sources where the download is a real file, not a watermarked comp. Terms and licences change — confirm on the asset page and record the date seen.

## Photos & backgrounds

| Source | What to get | Access | Licence to verify | Quirks |
| --- | --- | --- | --- | --- |
| **Unsplash** — unsplash.com | Photos, backgrounds | Page + download button; free API key available | Unsplash License | Skip **Unsplash+** (paid). No login needed for standard downloads. |
| **Pexels** — pexels.com | Photos, some video/illustrations | Page + download button; free API key | Pexels License | No login needed for standard downloads. |
| **Pixabay** — pixabay.com | Photos, illustrations, vectors, video | Download button; free API key | Pixabay Content License | Some downloads may ask for login; skip sponsored/iStock results shown on the page. |
| **Wikimedia Commons** — commons.wikimedia.org | Photos, historical images, diagrams | Open API (`commons.wikimedia.org/w/api.php`) | Per file — CC0, CC BY, CC BY-SA, PD, occasionally non-free | Check each file's own licence; skip fair-use/non-free. |
| **Openverse** — openverse.org | Aggregated CC/PD images | Web + open API | Per item, filter by licence | Always open the original source page; record the original author. |
| **Smithsonian Open Access**, **The Met Open Access**, **Rijksmuseum**, **NYPL Digital Collections** | Art, objects, historical photos | Web/API | CC0 / public domain per item | Check each item; some museum sites have separate terms for logos. |
| **StockSnap**, **Burst (Shopify)**, **Kaboompics**, **Reshot** | Photos | Web | Site licence — free commercial use | Confirm on each page; avoid "premium" sections. |

## Fonts

| Source | What to get | Access | Licence to verify | Quirks |
| --- | --- | --- | --- | --- |
| **Google Fonts** — fonts.google.com | TTF/OTF/WOFF2 files | Page + download; open API / GitHub `google/fonts` | Most OFL 1.1, some Apache 2.0 | Always save the `OFL.txt` / `LICENSE.txt` with the font. Check the family page for the licence. |
| **Fontsource** — fontsource.org | WOFF2/WOFF/TTF via CDN/npm | Web/CDN | Each font keeps its own OFL/Apache/MIT | Good for web weights; record the original licence. |
| **Fontshare**, **Velvetyne**, **The League of Moveable Type** | Display and text fonts | Web | Per-foundry free licence (usually commercial OK) | Read the foundry's own licence text; keep it with the files. |
| **GitHub-hosted open font repos** | Source fonts + licence | Git/raw files | OFL / Apache / MIT per repo | Prefer official repositories; include the licence file. |

## Icons & illustrations

| Source | What to get | Access | Licence to verify | Quirks |
| --- | --- | --- | --- | --- |
| **Lucide**, **Heroicons**, **Feather**, **Tabler**, **Bootstrap Icons** | SVG icon sets | GitHub / web | MIT (Bootstrap: MIT) | Use one family across a design so stroke weights match. |
| **Material Symbols / Material Icons** | SVG, variable fonts | Google Fonts / GitHub | Apache 2.0 | Include the licence notice. |
| **Simple Icons** | Brand marks | simpleicons.org / GitHub | CC0 for the artwork | Trademark rights still apply — only use a brand mark where the user has the right to. |
| **OpenMoji** | Colour emoji-style icons | openmoji.org | CC BY-SA 4.0 | Share-alike: default `needs-review` unless the user accepts. |
| **unDraw** | Flat illustrations | undraw.co | unDraw licence (free commercial, no attribution) | No reselling/redistributing as a competing library; recolour inside your design. |
| **Open Peeps** | Hand-drawn people | GitHub / web | CC0 | — |
| **SVG Repo**, **Iconify** | Aggregators | Web | Per icon / per collection | Filter to free-commercial; record the original creator and licence. |

## Templates

| Source | What to get | Access | Licence to verify | Quirks |
| --- | --- | --- | --- | --- |
| **Figma Community** — figma.com/community | Free templates, frames, UI kits, social layouts | Duplicate into the user's own Figma account via logged-in browser | The file page's stated licence (often CC BY 4.0 or publisher's free-commercial terms) | Only files marked **free**; skip paid, "duplicate requires payment", or licence-unclear files. Record publisher, file URL, licence. |
| **Canva** — canva.com/templates | Free templates | Use inside the user's Canva account | Canva Content License + template's free/paid badge | Free templates only. Use inside Canva; do not extract elements as standalone files. The "kit" entry is the template link + slot, the real output is exported from Canva. |
| **Free printable/vector template sites** | PDFs, SVGs, blanks | Web | Per item, must state free commercial | Only with a stated free-commercial licence. |

## Excluded by default

Paid stock (Envato Elements, Adobe Stock, Shutterstock, Getty, iStock, Unsplash+, Freepik Premium, Vecteezy Premium), watermarked previews, "free for personal use" libraries, sites whose terms forbid automated download, and any source that cannot show a licence on the asset page.

**Unsafe or unreliable sources are always excluded — safe browsing is rule number one:** file-sharing/hosting links, mirrored or cracked/pirated asset packs, "all-in-one downloader" sites, search-ad redirects, sites that bundle an installer or browser extension, and anything offering executables, scripts, installers, or macro-enabled documents. Only use the official provider domains in the tables above; if a search result goes through a redirect or looks off-brand, do not open it.

A provider marked **"free with mandatory attribution"** (some freemium libraries) is allowed only when the user accepts attribution and the credit string is recorded in `attribution_text`. Prefer no-attribution sources first.

## Downloaded, not generated

Every file in the kit comes from a provider page listed above (or the user's own files). Do not substitute AI-generated or self-drawn images, icons, textures, or fonts for a real download. When a search fails, widen the query, accept a close alternative, or block the slot — generating a stand-in is not a fallback. Generated assets happen only when the user explicitly asks for them, and are labelled `origin: "generated"` in the manifest.

## Searching well

- Use the provider's own search and filters: orientation, colour, size, "free" only, vector/photo, licence filter (Openverse, Wikimedia, SVG Repo, Figma "Free").
- Query with subject + composition + mood + format words: `minimal desk overhead warm`, `portrait woman window light`, not just `poster background`.
- Search in the provider's language for non-English briefs when that improves results.
- Check the candidate's page, not just the thumbnail: resolution, author, licence, and whether the download button is free.
- Keep a candidate log while searching (slot, URL, licence, decision) so you do not re-open the same pages.
