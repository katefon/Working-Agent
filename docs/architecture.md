# Presentation Design System — architecture

Status: proposal only. Phase 0 is this document. No application code, templates, or decks are in the repo yet.

The design identity is fixed: **Corporate Minimal — Navy & Gold**. This document does not change the colors, type, or aspect ratio.

The earlier Windows-only PowerPoint COM plan (pywin32 / win32com) is dropped. Nothing from that plan was committed. `katefon/Working-Agent` on the `main` branch contained only the initial README when this revision started.

GitHub is the single source of truth. Code, tokens, layout specs, components, prompts, QA rules, docs, tests, and setup scripts all live in this repository. A file that exists only on one computer is not part of the system.

## 1. Revised architecture

The system builds editable PowerPoint files (`.pptx`) on macOS and Windows. It does not control the PowerPoint application. Linux, including GitHub Actions and this cloud environment, can run the same Python tests because those tests read Office Open XML inside the file. They do not launch PowerPoint.

Five layers, each replaceable without rewriting the others:

| Layer | Role | Lives in git |
| --- | --- | --- |
| Tokens | Colors, type sizes, spacing, and the gold-on-white rule | YAML (and JSON only if a tool needs it) |
| Base presentation | Real theme, one slide master, and reusable layouts | One `.pptx` committed after Phase 2 |
| Writer | Fills placeholders and adds shapes | Python, behind a small interface |
| Agents | Optional outline and copy help | Python. A no-model implementation is the default |
| QA | Checks the file against the tokens | Python tests over the package XML |

```text
tokens (YAML) ──validate──► design system
                                │
base.pptx (theme, master, layouts)
                                │
                                ▼
                    writer.fill(layout, content) ──► deck.pptx
                                │
                    agents (optional; off by default)
                                │
                    QA reads deck.pptx XML against tokens
```

Rules for every later phase:

- No `pywin32`, `win32com`, or PowerPoint COM.
- No paid API is required. The deck path runs with no model key.
- No hardcoded home directory, PowerPoint install path, operating system, or model vendor.
- Secrets stay in an untracked `.env`. `.env.example` lists names only.
- Generated decks and previews stay untracked.
- Shapes and text in the output are Office Open XML objects a person can edit in PowerPoint. The writer does not flatten slides into pictures.
- Gold `#D7A85B` is an accent. It is not body text on white `#FFFFFF` or light grey `#F2F4F6`.

### Why the tokens are centralized

The same hex values and type ranges feed the base theme, the writer, the agents, and the QA checks. A color change is one YAML edit plus a test that the base file still matches. Later code reads the tokens. It does not copy hex values into Python or JavaScript.

### Model interface

Agents call a small Python interface, not a vendor SDK.

- `NoModel` is the default. It does not make a network call. Callers use local fixture text.
- A later adapter may read optional environment variables (`MODEL_BASE_URL`, `MODEL_NAME`, `MODEL_API_KEY`). Empty values mean "stay on `NoModel`".
- The core and the writer never import that adapter.

### What "editable" means here

A shape is editable when the `.pptx` stores it as DrawingML (`p:sp`, a table, or a chart), with real text, so PowerPoint can move it and change its text after the file is opened. Both libraries reviewed below do that for normal shapes.

A slide master is editable when the file contains a real `ppt/slideMasters/slideMasterN.xml` part, layouts under it, and slides that point at those layouts. Changing the master in PowerPoint then changes slides that inherit from it. Section 4 records what each library actually writes.

### Design identity (unchanged)

Aspect ratio: 16:9. The canvas to use is PowerPoint widescreen: **13.333 in × 7.5 in** (12,192,000 × 6,858,000 EMUs). That is the size current PowerPoint uses for a 16:9 slide. A 10 in × 5.625 in slide is also 16:9, but the type sizes below were chosen for the larger canvas.

Theme color slots:

| Slot | Hex | Token name |
| --- | --- | --- |
| Dark 1 | `#161B22` | Near Black |
| Light 1 | `#FFFFFF` | White |
| Dark 2 | `#526579` | Slate |
| Light 2 | `#F2F4F6` | Light Grey |
| Accent 1 | `#17324D` | Navy |
| Accent 2 | `#D7A85B` | Muted Gold |
| Accent 3 | `#7890A4` | Steel Blue |
| Accent 4 | `#66717D` | Grey |
| Accent 5 | `#D9DEE3` | Border Grey |
| Accent 6 | `#E9EEF2` | Pale Blue |
| Hyperlink | `#245B8F` | — |
| Followed Hyperlink | `#6B4E7D` | — |

Type:

| Role | Font | Size (pt) |
| --- | --- | --- |
| English headings | Aptos Display | cover title 34–38, section 30–34, slide title 28–30 |
| English body | Aptos | body 17–20, caption 10–13 |
| Chinese | Microsoft JhengHei | same sizes as the role |

Contrast of muted gold, using the WCAG relative-luminance formula (not a PowerPoint screenshot):

| Pair | Ratio | Use |
| --- | --- | --- |
| `#D7A85B` on `#FFFFFF` | 2.18:1 | Forbidden for body text |
| `#D7A85B` on `#F2F4F6` | 1.98:1 | Forbidden for body text |
| `#D7A85B` on `#17324D` | 6.03:1 | Allowed as accent on navy |
| `#161B22` on `#FFFFFF` | 17.30:1 | Body text |
| `#17324D` on `#FFFFFF` | 13.13:1 | Headings |
| `#526579` on `#FFFFFF` | 6.01:1 | Captions |

Body text must meet 4.5:1. Gold on white does not.

## 2. Recommended technology stack

### Trade-off first

The preferred stack was Python for the core and the agents, PptxGenJS for the `.pptx`, YAML tokens, pytest, and Node only where PptxGenJS needs it. That split is reasonable when the goal is "draw shapes at x/y and download a file." It is a weak fit for this system, because the identity is a PowerPoint **theme** (those twelve color slots) plus a **master** and **layouts** that a person can edit later.

Checked sources (1 December 2026):

- [PptxGenJS 4.0.1](https://github.com/gitbrent/PptxGenJS/releases/tag/v4.0.1): `src/gen-xml.ts` (`makeXmlTheme`, `makeXmlLayout`, `makeXmlMaster`, `makeXmlContTypes`), `src/pptxgen.ts` (`defineSlideMaster`, layout table), `src/gen-objects.ts` (`createSlideMaster`, `addPlaceholdersToSlideLayouts`), `types/index.d.ts` (`ThemeProps`).
- [python-pptx 1.0.2](https://pypi.org/project/python-pptx/1.0.2/) wheel: `pptx/api.py`, `pptx/opc/constants.py`, `pptx/text/text.py` (`Font.name`), `pptx/slide.py`, and the built-in `pptx/templates/default.pptx`.

| Need | PptxGenJS 4.0.1 | python-pptx 1.0.2 |
| --- | --- | --- |
| Runs on macOS and Windows with no PowerPoint install | Yes. Node. | Yes. Python only. |
| Editable shapes and text | Yes. DrawingML, not pictures. `fontFace` writes the same name into Latin, East Asian, and complex-script typefaces. | Yes. `add_shape` / `add_textbox`. `Font.name` sets the Latin typeface only. |
| 16:9 at 13.333 × 7.5 in | Not the default. Default `LAYOUT_16x9` is 10 × 5.625 in. `LAYOUT_WIDE` is 13.333 × 7.5 in (12,192,000 × 6,858,000 EMUs). `defineLayout` can set a custom size. | Not the default. The built-in file is 10 × 7.5 in, 4:3 (`sldSz` type `screen4x3`). Slide size can be set, or inherited from a file you open. |
| Theme color slots set to Navy & Gold | No API. `makeXmlTheme` hardcodes the Office scheme (`accent1` `4472C4`, and the rest of the Office defaults). `ThemeProps` has only `headFontFace` and `bodyFontFace`. `SchemeColor.accent1` points at that Office slot. A third-party docs page mentions `theme.colorScheme`; that method is not in 4.0.1. | No API to edit the scheme. The theme part can be read. The supported path is to open a `.pptx` that already has the right scheme. |
| Theme fonts | Latin major/minor can be set with `theme.headFontFace` and `theme.bodyFontFace`. East Asian is left empty. The Traditional Chinese script slot is hardcoded to 新細明體 (PMingLiU), not Microsoft JhengHei. | No API for the font scheme. `Font.name` does not set East Asian. A base file can already contain Aptos, Aptos Display, and JhengHei in the theme. |
| Slide master and layouts | Writes **one** `slideMaster1.xml`. `defineSlideMaster()` stores a **slide layout** (`slideLayoutN.xml`) and the code comment calls it a master. Layout chrome (rectangles, lines, non-placeholder text) is stored on that layout. Placeholder objects are real `<p:ph>` elements. On export, empty placeholders are also copied onto the slide. The master text styles stay at the Office defaults (title 44 pt, body 32 pt). The library docs say these layouts show up in Slide Master view. This environment has no PowerPoint, so that screen was not opened. | Opens the masters and layouts already in a `.pptx`. `slides.add_slide(layout)` creates a slide that inherits that layout, with real placeholders. There is no `add_slide_master` or `add_slide_layout`. New masters are not created in code. |
| Start from an existing corporate file | No. The package is built from scratch. | Yes. `Presentation("base.pptx")`. |
| POTX | No. The content type written for `/ppt/presentation.xml` is `presentationml.presentation.main+xml`. There is no template content type and no `.potx` writer. | No. `PML_TEMPLATE_MAIN` exists as a constant, but `_is_pptx_package` accepts only a presentation (and a macro-enabled presentation). Opening a `.potx` raises `ValueError`. `save` does not switch the package to the template content type. |

PptxGenJS is the faster way to place shapes in code. python-pptx is the way to keep a real theme and real layouts that were authored once in PowerPoint. Neither library writes a POTX, and neither sets this brand's theme colors through a supported API. The brand colors get into the file either by editing theme XML ourselves, or by committing a base `.pptx` that already has them.

### Recommendation

Use **Python and python-pptx** as the only runtime and the PPTX writer. Commit a **base `.pptx`** (not a `.potx`) that holds the theme, the slide master, and the layouts. YAML tokens remain the values the tests check. Do not add Node or `package.json` unless this recommendation is rejected.

Why this stack:

- One language for tokens, writer, agents, QA, and pytest. Setup on macOS and Windows is the same `venv` and `pip` flow, with only the activate command changing.
- The twelve theme slots, JhengHei as the East Asian theme font, and native layouts can exist in a file PowerPoint authored. python-pptx keeps those parts when it adds slides. PptxGenJS 4.0.1 cannot write the color scheme or the East Asian theme font.
- GitHub Actions can run on Linux. No PowerPoint, no Node, no COM.
- The writer stays behind a small Python interface, so a PptxGenJS writer can be added later without rewriting agents or tokens.

What this gives up:

- Masters and layouts are not built from YAML alone. Someone with PowerPoint on macOS or Windows authors `templates/corporate-minimal.pptx` once and commits it (Phase 2). After that commit, other machines do not need PowerPoint to generate decks.
- Theme edits are edits to that base file, plus a test. python-pptx will not offer a `set_theme_color()` method.
- Shape-heavy slides are more verbose than PptxGenJS.
- The base `.pptx` is binary. Git will not show a useful color diff. The YAML file is the readable copy, and a test fails if the two disagree.

What would change the choice: if the base file must not be binary, and every layout must be generated from code, use PptxGenJS `LAYOUT_WIDE` plus a **Python post-step** that rewrites `ppt/theme/theme1.xml` (color scheme, Latin faces, East Asian face, and the `Hant` script slot). Shapes that should follow the theme must use `SchemeColor`, not raw hex. That path needs Node and Python, and the master text styles would still be the Office defaults unless the post-step edits them too. It is the fallback, not the recommendation.

Do not use COM, Aspose, or a paid conversion API.

## 3. Proposed repository structure

Create this only after the stack in section 2 is confirmed. This pull request does not add these folders.

```text
Working-Agent/
  docs/
    architecture.md              # this file
  .github/workflows/
    test.yml                     # pytest on Linux; same job is valid on macOS and Windows
  presentation-design-system/
    README.md                    # clone, setup, run, troubleshooting (macOS and Windows)
    pyproject.toml               # Python package metadata and pytest config
    requirements.txt             # python-pptx, pyyaml, pytest
    .gitignore                   # .venv, .env, output/, previews/, __pycache__/, *.pyc
    .env.example                 # optional MODEL_* names, empty values, no secrets
    config/
      design_tokens.yaml
      typography.yaml
      layout_rules.yaml
      system_config.yaml
    src/
      core/                      # paths, settings, no OS-specific paths
      design_system/             # load YAML, validate colors and the gold rule
      powerpoint/                # writer interface and the python-pptx implementation
      layouts/                   # layout specs; filling them comes after the base file
      components/                # reusable shapes, later
      agents/                    # ModelClient and NoModel
      qa/                        # XML checks against tokens
      utils/
    templates/
      corporate-minimal.pptx     # Phase 2. Real theme, master, and layouts. Not a POTX.
    library/                     # shared content fragments, later
    output/                      # generated decks, gitignored
    previews/                    # gitignored
    tests/
    docs/
      setup_guide.md
      design_guide.md
      development_roadmap.md
    scripts/
      setup_check.py             # Python version, Git, OS name. No PowerPoint check.
```

`package.json` is omitted on purpose. Add it only if the confirmed writer is PptxGenJS.

`setup_check.py` prints the OS from `sys.platform` and checks that `python` and `git` run. It does not look for PowerPoint, a font folder, or a model server. The README shows both activate commands:

- macOS and Linux: `source .venv/bin/activate`
- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`

Paths in code are relative to the package or passed in. Nothing points at a user profile or at `C:\Program Files\Microsoft Office`.

## 4. Cross-platform risks and limitations

### Masters and layouts

python-pptx will use a master that is already in the base file. It will not create one. The base file has to be saved from PowerPoint (macOS or Windows) with:

- slide size 13.333 in × 7.5 in
- the twelve theme colors above
- major Latin font Aptos Display, minor Latin font Aptos
- East Asian theme font Microsoft JhengHei, including the Traditional Chinese (`Hant`) script slot
- one slide master and the named layouts the YAML spec lists

Until that file is in git, the system has no master. PptxGenJS `defineSlideMaster()` is not a substitute: in 4.0.1 it writes layouts under a single master and leaves the Office color scheme and Office text styles in place.

This environment cannot open PowerPoint, so "it shows correctly in Slide Master view" is not claimed for either library. The claim we can check in CI is the XML: part names, `sldSz`, `clrScheme` values, font typefaces, and `p:ph` links from slides to layouts.

### Fonts (Aptos, Aptos Display, Microsoft JhengHei)

These are Microsoft fonts. Do not commit the font files. Licensing aside, a font that is only installed on one computer breaks the "repo is the source of truth" rule, and it still would not install itself on the next machine.

The `.pptx` stores the font **name**. PowerPoint uses the font when that machine has it.

- Aptos and Aptos Display ship with Microsoft 365. A Mac or Windows PC without Microsoft 365 usually does not have them. PowerPoint then substitutes another Latin face, often Calibri. The text remains editable.
- Microsoft JhengHei ships with Windows and with Microsoft 365 for Mac. A Mac without Office will substitute a different Traditional Chinese face. The theme's `Hant` slot must name JhengHei so Office does not keep the library default 新細明體.

`Font.name` in python-pptx sets only the Latin typeface. Chinese text inherits the theme East Asian font only when the run does not override it. The Phase 2 test should read `a:ea` and the `Hant` script entry from the theme, not only `a:latin`.

### POTX

A `.potx` is a presentation package whose main part content type is `application/vnd.openxmlformats-officedocument.presentationml.template.main+xml`. Renaming a `.pptx` to `.potx` does not change that content type.

Verified gaps:

- PptxGenJS 4.0.1 writes the presentation content type only.
- python-pptx 1.0.2 refuses to open the template content type and does not save it.

The project will ship a `.pptx` base file. That file can contain a master and layouts and zero content slides. PowerPoint can still use it as a starting deck. Calling it a POTX, or claiming native template behavior, waits until a later experiment changes the content type and a person opens the result in PowerPoint on macOS and on Windows. Phase 7 is that experiment. It is not part of the recommendation.

### Other limits

- LibreOffice and Keynote can open `.pptx` files and sometimes rewrite masters. They are not the QA target.
- Charts and pictures are editable as objects, but a picture of text is not editable text. The writer must not bake text into images.
- CI on Linux proves the XML. It does not prove pixel-perfect rendering. A human spot-check on macOS and Windows happens after Phase 2, when the base file exists.
- No local model is assumed. `NoModel` is enough to build and test decks.

## 5. Implementation phases

Phase 0 is done when this document is merged. Phases 1–7 are not started. **Phase 1 starts only after you confirm the stack in section 2** (or explicitly choose the PptxGenJS-plus-theme-patch fallback).

| Phase | What it is | Done when |
| --- | --- | --- |
| 0 | Inspect the repo and publish this architecture. No scaffold, no decks, no COM. | This pull request. |
| 1 | Foundation only, after confirmation. Python package, YAML tokens for the identity above, loader, validator (required colors, gold-on-white rule), pytest, GitHub Actions, README, `.gitignore`, `.env.example`, `setup_check.py`. | `pytest` passes on a clean clone on macOS and Windows with no API key and no PowerPoint. |
| 2 | Author `templates/corporate-minimal.pptx` in PowerPoint on macOS or Windows. Commit it. Tests unzip it and assert slide size, theme hex values, Latin and East Asian fonts, and layout names. | The base file is in git and the XML tests pass on Linux CI. |
| 3 | Writer fills those layouts with editable placeholders and shapes. Output goes to an ignored `output/` directory. | A sample `.pptx` opens in PowerPoint on macOS and Windows and the text can be edited. |
| 4 | Components (cards, rules, footers) as shape recipes on top of the writer. | Each component is a real shape, covered by an XML test. |
| 5 | Agents behind `ModelClient`, with `NoModel` as the default and an optional HTTP adapter. | The sample deck still builds when no key is set. |
| 6 | QA rules: contrast, type-size ranges, gold-not-body, theme slots match the YAML. | Failing fixtures fail the tests; the real tokens pass. |
| 7 | Optional POTX content-type experiment, and a PptxGenJS writer only if section 2's fallback was chosen. | Not scheduled. No POTX claim until PowerPoint on both operating systems has opened the file. |

Before Phase 1, the confirmation needed is:

1. Accept Python + python-pptx + a committed base `.pptx`, or choose the PptxGenJS fallback.
2. Name who will build the base file in PowerPoint during Phase 2. This Linux environment cannot do that step.

Until that confirmation, do not scaffold `presentation-design-system/`, do not add dependencies, and do not generate decks.
