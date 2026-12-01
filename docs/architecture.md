# Presentation Design System — architecture

Status: stack confirmed. Phase 0 is this document. Phase 1 is the Python foundation in `presentation-design-system/`. Later phases are not built.

The design identity is fixed: **Corporate Minimal — Navy & Gold**. This document does not change the colors, type, or aspect ratio.

The user confirmed the stack: **Python + python-pptx + YAML + a base `.pptx` committed to the repo**. PptxGenJS is not the writer. PowerPoint COM (`pywin32`, `win32com`) is not used.

GitHub is the single source of truth. Code, tokens, the base presentation (once Phase 2 adds it), layout specs, component specs, prompts, QA rules, docs, tests, and setup scripts live in this repository. A file that exists only on one computer is not part of the system. A clean clone, one setup, and `pytest` are enough to check Phase 1. No API key and no PowerPoint install are required for that check.

## 1. Revised architecture

The system builds editable PowerPoint files (`.pptx`) on macOS and Windows. It does not control the PowerPoint application. Linux, including GitHub Actions, runs the same Python tests because those tests read YAML and, from Phase 2, Office Open XML. They do not launch PowerPoint.

Five layers:

| Layer | Role | Lives in git | Phase 1 |
| --- | --- | --- | --- |
| Tokens | Colors, type sizes, font names, fallbacks, gold-on-white rule | YAML | Yes |
| Base presentation | Real theme, one slide master, reusable layouts | `templates/corporate-minimal.pptx` | No. Phase 2 |
| Writer | Fills placeholders and adds shapes with python-pptx | Python, behind a small interface | No |
| Agents | Five roles listed below. `NoModel` is the default | Python, later | Interfaces described here only |
| QA | Structural checks in code. Visual checks by a person | Rules in git, results not committed | Token checks only |

```text
tokens (YAML) ──validate──► design system
        │                      │
        │                      ├── font report (this OS; missing fonts are allowed)
        │
base.pptx (Phase 2: theme, master, layouts)
        │
        ▼
writer.fill(...) ──► output/*.pptx   (gitignored)
        │
agents, later, NoModel by default
        │
QA: structural checks are automatic; visual checks need a person
```

Rules for every phase:

- No `pywin32`, `win32com`, or PowerPoint COM. No PptxGenJS. No Node.
- No paid API is required. Phase 1 never calls a model.
- No hardcoded home directory, PowerPoint install path, or model vendor. Paths in the repo are relative to the project.
- Secrets stay in an untracked `.env`. `.env.example` lists names only.
- Generated decks (`output/`) and temp previews (`previews/`) stay untracked unless someone deliberately commits a specific file.
- v1 does not produce a POTX and does not claim template-file behavior.
- Gold `#D7A85B` is an accent. It is not body text on white `#FFFFFF` or light grey `#F2F4F6`.
- The theme font names stay Aptos Display, Aptos, and Microsoft JhengHei even when this machine does not have them.

### Why the tokens are centralized

The same hex values and type ranges feed the validator, the future base theme, the writer, the agents, and QA. A color change is one YAML edit plus a test. Later code reads the tokens. It does not copy hex values into Python.

### Future agents

These roles are the later agent set. Phase 1 does not implement them. There is no agent package, no model client, and no network call.

`NoModel` is the default. It does not call a service. Content roles use local fixture text. The builder and QA roles are deterministic code when they are built. They do not need a model. An optional HTTP adapter may read `MODEL_BASE_URL`, `MODEL_NAME`, and `MODEL_API_KEY`. Empty values keep `NoModel`.

| Role | Built in | What it will do |
| --- | --- | --- |
| Brief Analyst | Phase 5 | Read a brief and return audience, message, and constraints. |
| Content / Storyline | Phase 5 | Turn that brief into an ordered slide outline. |
| Design / Layout | Phase 5 | Pick a layout id from the spec. It does not draw slides. |
| PowerPoint Builder | Phase 3 | Call python-pptx to fill the base presentation. Not an LLM by default. |
| Presentation QA | Phase 6 | Run the structural checks below. It does not replace a visual review. |

### What "editable" means here

A shape is editable when the `.pptx` stores it as DrawingML (`p:sp`, a table, or a chart), with real text, so PowerPoint can move it and change its text. The writer, when it exists, must not flatten text into pictures.

A slide master is editable when the file contains a real `ppt/slideMasters/slideMasterN.xml`, layouts under it, and slides that point at those layouts. python-pptx keeps a master that is already in the file. It does not create one. Phase 2 adds that file. Phase 1 has no master.

### Design identity (unchanged)

Aspect ratio: 16:9. Canvas: **13.333 in × 7.5 in** (12,192,000 × 6,858,000 EMUs). That is current PowerPoint widescreen. A 10 in × 5.625 in slide is also 16:9, but these type sizes are for the larger canvas.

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

| Role | Design font | Size (pt) |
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

### Font availability

The design fonts stay Aptos Display, Aptos, and Microsoft JhengHei in the tokens and, in Phase 2, in the theme. The checker looks at the current machine and reports what is missing. It never treats a font as installed unless it found that family. It does not download fonts and does not commit font files.

Fallbacks are for the local report and for a person previewing on a machine that lacks the design fonts. They are not written into the theme in place of Aptos or JhengHei. A missing font does not fail Phase 1 tests or `scripts/setup_check.py`.

| Design font | macOS fallbacks | Windows fallbacks |
| --- | --- | --- |
| Aptos Display | Avenir Next, Helvetica Neue | Calibri Light, Calibri, Segoe UI |
| Aptos | Avenir Next, Helvetica Neue | Calibri, Segoe UI |
| Microsoft JhengHei | PingFang TC, PingFang HK, Heiti TC | Microsoft JhengHei UI, PMingLiU, MingLiU |

Linux CI has no design-font requirement. The report may mention Liberation Sans or Noto Sans CJK TC when those families are present. Those names are not the brand fonts.

Detection order:

1. `fc-list` when it is on `PATH` (typical on Linux, sometimes on macOS).
2. If fontconfig returns nothing, read the OpenType family name from `.ttf`, `.otf`, and `.ttc` files in the standard font directories for that OS. Those directories come from `sys.platform`, `Path.home()`, and `WINDIR`. The project does not store a user path.

`Aptos` does not count as `Aptos Display`. `Microsoft JhengHei UI` does not count as `Microsoft JhengHei`.

### QA plan

Two different checks. Phase 1 automates only the token and font-report checks.

**Structural checks** read files. They do not need PowerPoint. They can run in GitHub Actions.

| Check | When | Automated |
| --- | --- | --- |
| YAML colors, type ranges, gold-on-white rule | Phase 1 | Yes |
| Font report for this OS | Phase 1 | Yes. A missing font is a report, not a failure |
| Slide size 13.333 in × 7.5 in | Phase 2 | Yes, from `sldSz` |
| Theme color slots match the YAML | Phase 2 | Yes, from `theme1.xml` |
| Theme Latin and East Asian font names | Phase 2 | Yes. `a:ea` and the `Hant` script slot, not only `a:latin` |
| Layout and placeholder relationships | Phase 2–3 | Yes, from `p:ph` and layout parts |
| Overflow indicators | Phase 6 | Yes, as indicators only: shape extents outside the slide, or text over a character budget. This is not proof of visual overflow, because wrap depends on the installed font |
| Gold used as body text on white | Phase 1 in tokens; Phase 6 in the deck XML | Yes |

**Visual checks** need PowerPoint, or a person looking at a render. They are not automated in v1.

| Check | Who |
| --- | --- |
| Line wrap, real overflow, and spacing | A person, after opening the deck |
| Whether Aptos and JhengHei actually drew, or a substitute did | A person on a machine that should have the fonts |
| Slide Master view | A person. This environment cannot open that view |
| Contrast and gold as rendered | A person. The 4.5:1 rule is the automated stand-in |

A green structural test does not mean the slide looks right. A visual pass is not a substitute for the XML tests.

## 2. Technology stack (confirmed)

### Trade-off that led here

PptxGenJS is a fast way to place shapes and write a `.pptx`. It is a weak fit for a PowerPoint theme plus a master and layouts a person can edit later. python-pptx cannot author a master from scratch, but it can open a real `.pptx` and keep the theme, master, and layouts that PowerPoint already saved.

Checked sources (1 December 2026):

- [PptxGenJS 4.0.1](https://github.com/gitbrent/PptxGenJS/releases/tag/v4.0.1): `src/gen-xml.ts`, `src/pptxgen.ts`, `src/gen-objects.ts`, `types/index.d.ts`.
- [python-pptx 1.0.2](https://pypi.org/project/python-pptx/1.0.2/) wheel: `pptx/api.py`, `pptx/opc/constants.py`, `pptx/text/text.py`, `pptx/slide.py`, and `pptx/templates/default.pptx`.

| Need | PptxGenJS 4.0.1 | python-pptx 1.0.2 |
| --- | --- | --- |
| Runs on macOS and Windows with no PowerPoint install | Yes. Needs Node. | Yes. Python only. |
| Editable shapes and text | Yes. `fontFace` writes one name into Latin, East Asian, and complex-script. | Yes. `Font.name` sets the Latin typeface only. |
| 16:9 at 13.333 × 7.5 in | Not the default. `LAYOUT_WIDE` is that size. | Not the default. The built-in file is 4:3. Size is inherited from the file you open. |
| Theme colors set to Navy & Gold | No. `makeXmlTheme` hardcodes the Office scheme. `ThemeProps` is only two font faces. | No API. Open a `.pptx` that already has the scheme. |
| Theme fonts, including JhengHei | Latin faces only. East Asian is empty. `Hant` is hardcoded to 新細明體. | No API. A base file can already name Aptos, Aptos Display, and JhengHei, including `a:ea`. |
| Slide master and layouts | One generated master. `defineSlideMaster()` writes slide layouts. Master text styles stay at Office defaults. | Uses the masters and layouts already in the file. Cannot create a master or a layout. |
| Open an existing corporate file | No. | Yes. `Presentation("base.pptx")`. |
| POTX | No. Content type is a presentation. | No. The template content type is rejected on open and is not written on save. |

### Locked choice

Python is the only runtime. python-pptx is the writer, starting in Phase 3. YAML is the token source. The base file will be `presentation-design-system/templates/corporate-minimal.pptx`, committed in Phase 2, not a `.potx`.

Consequences, accepted:

- Someone with PowerPoint on macOS or Windows authors that base file once. This Linux environment cannot.
- After the file is in git, other machines generate decks without PowerPoint.
- Theme edits are edits to that file plus an XML test. There is no `set_theme_color()` API.
- The `.pptx` is binary. YAML is the readable copy. A test must fail if they disagree.
- `Font.name` does not set the East Asian typeface. The base theme must.

Do not use COM, Aspose, a paid conversion API, or PptxGenJS.

## 3. Repository structure

Phase 1 creates the foundation only. Empty packages for the writer, layouts, components, agents, and QA are not added, so those folders are not mistaken for working code.

```text
Working-Agent/
  README.md
  docs/
    architecture.md
    base-template-spec.md            # how to build the Phase 2 pptx on a Mac
  .github/workflows/
    test.yml                         # pytest for Phase 1
  presentation-design-system/
    README.md                        # macOS and Windows setup
    pyproject.toml                   # package metadata and pytest pythonpath
    requirements.txt                 # pyyaml, pytest, python-pptx (pinned, unused until Phase 3)
    .gitignore
    .env.example
    config/
      design_tokens.yaml
      typography.yaml
      system_config.yaml
      layout_rules.yaml              # geometry source of truth for the three layouts
    src/
      core/                          # project-relative paths
      design_system/                 # loader, validator, font report
    scripts/
      setup_check.py
    tests/
    templates/
      README.md                      # where the Phase 2 pptx will go
    output/                          # gitignored except .gitkeep
    previews/                        # gitignored except .gitkeep
```

Added in later phases, not now:

- `templates/corporate-minimal.pptx` (Phase 2). Geometry is already in `config/layout_rules.yaml`. Build steps are in `docs/base-template-spec.md`.
- `src/powerpoint/`, `src/layouts/`, `src/components/` (Phase 3–4)
- `src/agents/` with the five roles and `NoModel` (Phase 5)
- `src/qa/` structural deck checks (Phase 6)
- `library/` for shared fragments

`setup_check.py` reports the OS from `sys.platform`, checks Python and Git, loads the tokens, and prints the font report. It does not look for PowerPoint. The README shows both activate commands:

- macOS and Linux: `source .venv/bin/activate`
- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`

## 4. Cross-platform risks and limitations

### Masters, layouts, and the Phase 2 file

python-pptx will use a master that is already in the base file. It will not create one. `templates/corporate-minimal.pptx` has to be saved from PowerPoint on macOS or Windows with:

- slide size 13.333 in × 7.5 in (16:9)
- the twelve theme colors in section 1
- major Latin font Aptos Display, minor Latin font Aptos
- East Asian theme font Microsoft JhengHei, including the Traditional Chinese (`Hant`) script slot
- one slide master and the three layouts named in `config/layout_rules.yaml` (`01 Cover`, `02 Section Divider`, `03 Standard Content`)
- no dependence on a POTX content type

XML tests for that file come with the file (Phase 2), not in Phase 1. v1 does not claim POTX. python-pptx 1.0.2 rejects the template content type on open and does not write it on save. Renaming a `.pptx` to `.potx` does not change the content type.

This environment cannot open PowerPoint, so Slide Master view is not claimed. CI can check part names, `sldSz`, `clrScheme`, font typefaces, and placeholder links once the file exists.

### Fonts

Aptos, Aptos Display, and Microsoft JhengHei are Microsoft fonts. Do not commit the font files.

The `.pptx` stores the font name. PowerPoint uses it when that machine has it.

- Aptos and Aptos Display ship with Microsoft 365. A Mac or Windows PC without Microsoft 365 often does not have them. PowerPoint then substitutes another Latin face. The text stays editable.
- Microsoft JhengHei ships with Windows and with Microsoft 365 for Mac. A Mac without Office substitutes another Traditional Chinese face. The theme's `Hant` slot must name JhengHei so Office does not keep the library default 新細明體.

The Phase 1 checker reports the gap. It does not change the design font names.

### Other limits

- LibreOffice and Keynote can rewrite masters. They are not the QA target.
- A green token test does not prove a slide looks right.
- No local model is assumed. Phase 1 does not call one.

## 5. Implementation phases

Phase 0 is this document. Phase 1 is the foundation. Phases 2–7 are not started.

| Phase | What it is | Done when |
| --- | --- | --- |
| 0 | Architecture. No COM, no PptxGenJS. | This document. |
| 1 | Python package, YAML tokens, loader, validator, font report, pytest, GitHub Actions, README, `.gitignore`, `.env.example`, `setup_check.py`. | `pytest` passes on a clean clone with no API key and no PowerPoint. Missing design fonts are reported and do not fail the run. |
| 2 | Author `templates/corporate-minimal.pptx` in PowerPoint. Commit it. XML tests for size, theme colors, theme fonts, East Asian font, master, and layouts. | The file is in git and the XML tests pass on Linux CI. Still not a POTX. |
| 3 | PowerPoint Builder fills those layouts with editable placeholders and shapes. Decks go to `output/` and are not committed. | A person can edit the text in PowerPoint on macOS and Windows. |
| 4 | Components (cards, rules, footers) as shape recipes. | Each component is real DrawingML, covered by an XML test. |
| 5 | Brief Analyst, Content/Storyline, and Design/Layout, with `NoModel` as the default. | A sample deck still builds when no key is set. |
| 6 | Presentation QA: structural checks, including overflow indicators. Visual review stays manual. | Failing fixtures fail. The real tokens pass. |
| 7 | Out of v1. A POTX experiment only after a person opens the file in PowerPoint on macOS and on Windows. | Not scheduled. No POTX claim before that. |

Phase 2 still needs a person with PowerPoint. Phase 1 does not.
