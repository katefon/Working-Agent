# Presentation Design System

Phase 1 of **Corporate Minimal — Navy & Gold**. This folder holds the design tokens, checks them, and reports whether Aptos, Aptos Display, and Microsoft JhengHei are installed on the computer you are using.

It does not build slides, layouts, or agents. It does not need PowerPoint, a model API key, or those fonts. A missing font is a report, not a failed setup.

The readable copy of every color and type size is in `config/`. Later phases (the base PowerPoint file, the writer, the agents, and QA) read those files. They do not keep a second copy of the hex values. Change a color once, and the validator fails until the rest of the system matches.

Architecture: [../docs/architecture.md](../docs/architecture.md).

## What you need

- Python 3.11 or newer
- Git
- macOS or Windows for day-to-day use. Linux can run the same tests. This project does not control PowerPoint.

## Setup on macOS

```bash
git clone https://github.com/katefon/Working-Agent.git
cd Working-Agent/presentation-design-system
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest
python scripts/setup_check.py
```

## Setup on Windows (PowerShell)

```powershell
git clone https://github.com/katefon/Working-Agent.git
cd Working-Agent\presentation-design-system
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -3 -m pip install -r requirements.txt
py -3 -m pytest
py -3 scripts\setup_check.py
```

If PowerShell will not run `Activate.ps1`, run this once for your user, then try the activate command again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## What the commands do

`pytest` checks the token files: the twelve theme colors, the gold-on-white rule, the type-size ranges, and the font names. It also checks that macOS and Windows fallbacks are defined.

`setup_check.py` checks Python, Git, and the same token files. It then prints which design fonts this computer has. Aptos and Microsoft JhengHei are often missing. The script still exits successfully. The design names stay Aptos Display, Aptos, and Microsoft JhengHei. Fallbacks are only for a local preview. They are not written into the theme.

You do not need a `.env` file. `.env.example` lists optional model settings for a later phase. Leave them empty. Do not commit a `.env` file.

## Tokens

| File | What it holds |
| --- | --- |
| `config/design_tokens.yaml` | Identity, 16:9 size, theme colors, named colors, text roles, gold rule |
| `config/typography.yaml` | Aptos Display, Aptos, Microsoft JhengHei, size ranges, per-OS fallbacks |
| `config/system_config.yaml` | Phase, relative paths, `python-pptx`, and `potx: false` |

Gold `#D7A85B` on white is about 2.2:1. Body text must be at least 4.5:1, so gold is not body text on white or light grey. It can sit on navy.

## Fonts

The checker does not assume a font is installed.

| Design font | macOS fallbacks | Windows fallbacks |
| --- | --- | --- |
| Aptos Display | Avenir Next, Helvetica Neue | Calibri Light, Calibri, Segoe UI |
| Aptos | Avenir Next, Helvetica Neue | Calibri, Segoe UI |
| Microsoft JhengHei | PingFang TC, PingFang HK, Heiti TC | Microsoft JhengHei UI, PMingLiU, MingLiU |

Font files are not in this repo. Do not add them.

## What this phase does not do

- No slide layouts, no slide master, and no `.pptx` generator
- No agents
- No POTX. The future base file is `templates/corporate-minimal.pptx`, a normal PowerPoint file, added in Phase 2 by someone using PowerPoint
- `python-pptx` is installed because it is the approved writer. Phase 1 code does not call it

Generated decks belong in `output/`. Temp previews belong in `previews/`. Both are gitignored.

## Troubleshooting

**`pytest` cannot import `design_system`.** Run the commands from `presentation-design-system`, not from the repository root. `pyproject.toml` adds `src` to the pytest path.

**Setup says a design font is MISSING.** That is expected on many Macs, Windows PCs, and on Linux CI. Phase 1 still passes. PowerPoint will substitute a font when you open a deck until Aptos and JhengHei are installed (they ship with Microsoft 365).

**PowerShell says running scripts is disabled.** Use the `Set-ExecutionPolicy` command above, or run `.venv\Scripts\python.exe -m pytest` without activating the virtual environment.

**No PowerPoint on this computer.** You can still run Phase 1. Building the base presentation is Phase 2 and needs PowerPoint on macOS or Windows. Nothing in this project uses PowerPoint COM.

**`pip` cannot install `python-pptx`.** Check the network, then run `python -m pip install -r requirements.txt` again. Phase 1 tests do not open PowerPoint.
