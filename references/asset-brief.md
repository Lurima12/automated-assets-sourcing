# Asset Brief & Reference Analysis

The brief is the contract between the user and the kit. Write it before downloading anything. Keep it to one page.

## 1. Intake fields

Ask only for what is missing. If the user says "up to you", choose a default and list it under **Assumptions**.

| Field | Why it matters | Example |
| --- | --- | --- |
| Project name | Kit title, manifest | `spring-launch-poster` |
| Deliverable type | Drives slot kinds and layout needs | poster / banner / carousel / other |
| Final size & placement | Sets minimum pixel dimensions and print vs digital | A2 print 300 dpi / 1080×1350 IG carousel / 1920×600 web banner |
| Platforms | Where the final piece will be published | Instagram, LinkedIn PDF, print |
| Style direction (3–5 words) | Search terms and reference notes | "bold, warm, editorial, high contrast" |
| Must-avoid | Keeps bad candidates out | "no stocky handshakes, no neon, no faces" |
| Brand constraints | Only if the user owns them | palette hexes, brand font, own logo file |
| Rights requirement | Default: free for commercial use, modification allowed | attribution acceptable? (default: prefer none) |
| Asset origin | Default: **downloaded only** — real files from provider pages; generated assets only on explicit request | downloaded (default) / downloaded + generated (user-approved) |
| References | Existing project examples to study | folder `natal-playful-ig/`, a URL, a screenshot |
| Slot list | What the kit must contain | see below |

## 2. Slot list

Every asset the kit needs gets a slot ID. Use the prefixes the helper script understands:

| Prefix | Kind | Folder | Typical spec |
| --- | --- | --- | --- |
| `IMG` | image / photo | `01-images/` | min width/height in px, JPG/PNG/WebP |
| `FONT` | font file | `02-fonts/` | TTF/OTF/WOFF2 + licence text, weights |
| `ICON` | icon / illustration | `03-icons/` | SVG preferred, count, style (line/solid) |
| `TEX` | texture / pattern | `04-textures/` | min px, seamless preferred |
| `TPL` | template / frame | `05-templates/` | exact WxH, file type, free-commercial licence |
| `MOCK` | mockup | `06-mockups/` | optional, PSD/PNG/blank template |

Priority: `must` (kit is incomplete without it) or `should`/`nice` (drop first when blocked).

Minimum sizes: take the final pixel size and add headroom for cropping — a 1080×1350 carousel slide wants images ≥ 1620×2025, a 300 dpi A2 poster wants ≥ 4961×7016 px for full-bleed photos. For overlays or small accents, 1.5–2× the placed size is enough. If the only candidates are smaller, flag `needs-review` rather than pretending it is print-ready.

## 3. Reference analysis (existing project examples)

References are the user's own existing projects — e.g. a completed poster folder, an Instagram set, a brand deck — that show the direction to continue. They are **study material**, not deliverable assets.

Procedure:

1. Copy the example unchanged into `asset-kit/references/<short-name>/` (or save the screenshot/URL capture). Never modify or delete the source.
2. Read any `README.md`, `DESIGN.md`, `PROGRESS.md` inside the example for stated decisions, palette and fonts.
3. Look at the visuals (open images if you can; otherwise read the design notes).
4. Write `asset-kit/references/README.md` with:

```markdown
# Style References

## <short-name>
- Source: <path or URL> (read-only copy; not a deliverable asset)
- What it is: <one line>
- Palette: <hex values or colour words>
- Typography: <pairing, weights, casing>
- Composition: <grid, density, focal point, negative space>
- Mood / texture: <words>
- Borrow: <what to carry into the new piece>
- Do not copy: <logos, licensed photos, characters, exact layout>
```

5. If the example contains licensed assets (stock photos, fonts, another brand's logo), do not assume the user may reuse them in a new piece. List them under **Do not copy** unless the user confirms they own them or can show the licence.

If the user gives no reference, write one line in the brief: "No reference supplied — direction based on written style words only", and proceed.

## 4. Assumptions block

Close the brief with:

```markdown
## Assumptions
- <default chosen, dated>
- <what the user should confirm before publishing>
```

Anything you assumed (size, attribution acceptable, "a poster" meaning A2) belongs here, not silently inside the slot list.
