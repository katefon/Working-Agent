# Base template spec — Corporate Minimal

Prep only. This file tells you how to build the base presentation in PowerPoint for Mac. It does not create the file.

`presentation-design-system/config/layout_rules.yaml` is the source of truth for layout geometry. The future writer and the QA agent read that file. The tables in this spec match it. If a number here and a number there ever disagree, the YAML wins, and this spec should be corrected.

`presentation-design-system/docs/` does not exist. The repo keeps documents in `docs/`, so this spec is `docs/base-template-spec.md`.

## 1. Where to save the file

Save one PowerPoint presentation here, relative to the repository root:

`presentation-design-system/templates/corporate-minimal.pptx`

That is the only templates folder. `system_config.yaml` and `layout_rules.yaml` both name the same file as `templates/corporate-minimal.pptx`, relative to `presentation-design-system/`. `templates/README.md` points at that same folder. Do not add a second templates directory.

Save as **PowerPoint Presentation (.pptx)**. Do not save as PowerPoint Template (.potx). v1 does not claim POTX.

Do not commit font files. Do not commit an Office theme-font XML file from your Mac.

## 2. What the YAML says

These files are in the repository.

### `presentation-design-system/config/design_tokens.yaml`

- Identity: Corporate Minimal — Navy & Gold
- Aspect ratio: `16:9`
- Slide size: width `13.3333333333` in, height `7.5` in
- EMUs: `12192000` × `6858000`
- Theme colors:

| PowerPoint slot | YAML name | Hex |
| --- | --- | --- |
| Dark 1 | `dark1` | `#161B22` |
| Light 1 | `light1` | `#FFFFFF` |
| Dark 2 | `dark2` | `#526579` |
| Light 2 | `light2` | `#F2F4F6` |
| Accent 1 | `accent1` | `#17324D` |
| Accent 2 | `accent2` | `#D7A85B` |
| Accent 3 | `accent3` | `#7890A4` |
| Accent 4 | `accent4` | `#66717D` |
| Accent 5 | `accent5` | `#D9DEE3` |
| Accent 6 | `accent6` | `#E9EEF2` |
| Hyperlink | `hyperlink` | `#245B8F` |
| Followed Hyperlink | `followed_hyperlink` | `#6B4E7D` |

Named tokens match those slots: Near Black `#161B22`, Light Grey `#F2F4F6`, Slate `#526579`, Navy `#17324D`, Muted Gold `#D7A85B`, Steel Blue `#7890A4`, Grey `#66717D`, Border Grey `#D9DEE3`, Pale Blue `#E9EEF2`.

Text roles: body is Near Black on white, headings are Navy on white, captions are Slate on white, hyperlinks are `#245B8F` on white, and gold is allowed on Navy. Gold is not body text on white or light grey. Body contrast minimum is 4.5:1.

### `presentation-design-system/config/typography.yaml`

Design fonts, which stay the theme names even when a Mac does not have them:

| Role | Family | Default size | Allowed range |
| --- | --- | --- | --- |
| English headings | Aptos Display | cover 36 pt, section 32 pt, slide title 28 pt | 34–38, 30–34, 28–30 |
| English body | Aptos | body 18 pt, caption 12 pt | 17–20, 10–13 |
| Chinese | Microsoft JhengHei | same size as the role | same ranges |

macOS fallbacks in that file (Avenir Next, Helvetica Neue, PingFang TC, PingFang HK, Heiti TC) are for the local font report only. Do not put them in the theme.

### `presentation-design-system/config/layout_rules.yaml`

This file is the geometry source of truth. It names the master **Corporate Minimal** and exactly three layouts: `01 Cover`, `02 Section Divider`, `03 Standard Content`. Sections 3 and 4 below repeat its inches, colors, fonts, alignment, and shapes. `layout_rules.yaml` does not define a second slide size. Its canvas is `13.3333333333` × `7.5` in, with a left margin of `0.67` in and a content right edge of `12.663` in.

Theme font roles in that file:

| Role | Latin family | East Asian and `Hant` |
| --- | --- | --- |
| `theme_heading` | Aptos Display | Microsoft JhengHei |
| `theme_body` | Aptos | Microsoft JhengHei |

### `presentation-design-system/config/system_config.yaml`

Phase 1. Writer library `python-pptx`. Template path `templates/corporate-minimal.pptx`. `potx: false`.

### Size check against 16:9 at 13.333 × 7.5 in

There is no second slide size in the YAML.

- `12192000 / 914400 = 13.333…` inches exactly (13 and 1/3).
- `6858000 / 914400 = 7.5` inches exactly.
- `12192000 / 6858000 = 16/9` exactly.

`width_in: 13.3333333333` in both `design_tokens.yaml` and `layout_rules.yaml` is that same width written as a decimal. PowerPoint widescreen stores `12192000` × `6858000` EMUs. In the custom size box, enter **13.333 in × 7.5 in**. Do not use 10 × 5.625 in. That size is also 16:9, and it is the wrong canvas for these type sizes.

## 3. Slide Master, and what layouts inherit

Values from `layout_rules.yaml` → `master`.

One slide master. Name it **Corporate Minimal**.

The master background is white, Light 1 `#FFFFFF`. Layouts 01 and 02 replace that with Navy. Layout 03 keeps the master background (`follows_master: true`).

Every layout inherits:

- The theme colors from section 2.
- The theme fonts: headings Aptos Display, body Aptos, East Asian and Traditional Chinese (`Hant`) Microsoft JhengHei. The East Asian section below is how those names get into the saved file. Placeholder text uses that theme role. It does not name a different Latin or East Asian face.
- Footer placeholder and slide-number placeholder. Layouts keep this position and size. Cover and Section change only the font color.
- Master title style and body style, so placeholder text can follow the theme fonts.

The master has no decorative shapes. Layouts do not inherit a gold rule.

- `01 Cover` draws its own `gold_bar`. No other layout has that bar.
- `02 Section Divider` has no gold bar and no gold rule.
- `03 Standard Content` owns one gold horizontal rule. It is a rectangle on that layout, not a placeholder and not a master shape: x `0.67` in, y `6.90` in, w `11.993` in, h `0.03` in. Fill Accent 2 `#D7A85B`. No line. No text.

Layouts do not inherit a Navy background. On the Cover and Section layouts, the footer and slide-number color is Pale Blue `#E9EEF2`. Slate `#526579` on Navy is the wrong caption color. Standard Content keeps Slate.

Do not color body, subtitle, or footer text with gold on the white layout. Gold is the rule and other marks, not paragraph text on white.

| Master object | Placeholder type | x | y | w | h | Font role | Family | Size | Color | Align | Bold | Italic | Anchor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Footer | Footer | 0.67 | 7.05 | 10.20 | 0.32 | theme_body | Aptos | 12 pt | Dark 2 `#526579` | left | false | false | top |
| Slide number | Slide Number | 11.15 | 7.05 | 1.513 | 0.32 | theme_body | Aptos | 12 pt | Dark 2 `#526579` | right | false | false | top |

Left margin `0.67` in. Right edge of the content column `12.663` in. Slide width `13.333` in, so the right margin is `0.67` in. East Asian text in these placeholders uses the theme East Asian face, Microsoft JhengHei, not a second box.

## 4. Three layouts

Build only these three. Delete the other layouts. Do not delete the master thumbnail (the larger one at the top).

Placeholder font means the theme heading or theme body, so Chinese uses Microsoft JhengHei once the theme part is correct. Then set the point size. Sizes are the defaults from `typography.yaml`, and they are the `size_pt` values in `layout_rules.yaml`. In the saved file, a heading placeholder references the major theme font and a body placeholder references the minor theme font. Do not type Aptos, Aptos Display, or another family into the placeholder if that would replace the theme font.

Title, subtitle, and body are left aligned on every layout. Footer is left aligned. Page number is right aligned. Every placeholder uses regular weight (`bold: false`), roman (`italic: false`), and top vertical alignment (`anchor: top`).

### 01 Cover

| Item | Value |
| --- | --- |
| Layout name | `01 Cover` |
| Background | Solid Accent 1 `#17324D`. Does not follow the master. |
| Decorative shape | `gold_bar` rectangle, this layout only: x `0.67`, y `1.85`, w `1.40`, h `0.045`, fill Accent 2 `#D7A85B`. No line. No text. |

| Placeholder | Type | x | y | w | h | Font role | Family | Size | Color | Align | Bold | Italic | Anchor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Title | Title | 0.67 | 2.10 | 11.993 | 1.30 | theme_heading | Aptos Display | 36 pt | Light 1 `#FFFFFF` | left | false | false | top |
| Subtitle | Subtitle | 0.67 | 3.55 | 10.00 | 0.60 | theme_body | Aptos | 18 pt | Accent 6 `#E9EEF2` | left | false | false | top |
| Body | Text (body) | 0.67 | 4.30 | 10.00 | 1.40 | theme_body | Aptos | 18 pt | Light 1 `#FFFFFF` | left | false | false | top |
| Footer | Footer, inherited | 0.67 | 7.05 | 10.20 | 0.32 | theme_body | Aptos | 12 pt | Accent 6 `#E9EEF2` | left | false | false | top |
| Page number | Slide Number, inherited | 11.15 | 7.05 | 1.513 | 0.32 | theme_body | Aptos | 12 pt | Accent 6 `#E9EEF2` | right | false | false | top |

Do not set title, subtitle, body, footer, or page-number font color to gold.

### 02 Section Divider

| Item | Value |
| --- | --- |
| Layout name | `02 Section Divider` |
| Background | Solid Accent 1 `#17324D`. Does not follow the master. |
| Decorative shapes | None. No gold bar and no gold rule. |

| Placeholder | Type | x | y | w | h | Font role | Family | Size | Color | Align | Bold | Italic | Anchor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Title | Title | 0.67 | 2.45 | 11.993 | 1.15 | theme_heading | Aptos Display | 32 pt | Light 1 `#FFFFFF` | left | false | false | top |
| Subtitle | Subtitle | 0.67 | 3.75 | 10.00 | 0.55 | theme_body | Aptos | 18 pt | Accent 6 `#E9EEF2` | left | false | false | top |
| Body | Text (body) | 0.67 | 4.45 | 10.00 | 1.20 | theme_body | Aptos | 18 pt | Light 1 `#FFFFFF` | left | false | false | top |
| Footer | Footer, inherited | 0.67 | 7.05 | 10.20 | 0.32 | theme_body | Aptos | 12 pt | Accent 6 `#E9EEF2` | left | false | false | top |
| Page number | Slide Number, inherited | 11.15 | 7.05 | 1.513 | 0.32 | theme_body | Aptos | 12 pt | Accent 6 `#E9EEF2` | right | false | false | top |

### 03 Standard Content

| Item | Value |
| --- | --- |
| Layout name | `03 Standard Content` |
| Background | Follow the master background: Light 1 `#FFFFFF`. |
| Decorative shape | `gold_rule` rectangle, this layout only. It is not on the master: x `0.67`, y `6.90`, w `11.993`, h `0.03`, fill Accent 2 `#D7A85B`. No line. No text. |

| Placeholder | Type | x | y | w | h | Font role | Family | Size | Color | Align | Bold | Italic | Anchor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Title | Title | 0.67 | 0.36 | 11.993 | 0.70 | theme_heading | Aptos Display | 28 pt | Accent 1 `#17324D` | left | false | false | top |
| Subtitle | Subtitle | 0.67 | 1.12 | 11.993 | 0.42 | theme_body | Aptos | 18 pt | Dark 2 `#526579` | left | false | false | top |
| Body | Text (body) | 0.67 | 1.68 | 11.993 | 4.95 | theme_body | Aptos | 18 pt | Dark 1 `#161B22` | left | false | false | top |
| Footer | Footer, inherited | 0.67 | 7.05 | 10.20 | 0.32 | theme_body | Aptos | 12 pt | Dark 2 `#526579` | left | false | false | top |
| Page number | Slide Number, inherited | 11.15 | 7.05 | 1.513 | 0.32 | theme_body | Aptos | 12 pt | Dark 2 `#526579` | right | false | false | top |

The body box ends at y `6.63` (`1.68` + `4.95`). The gold rule on this layout starts at y `6.90`.

## 5. Create the layouts in PowerPoint for Mac

Use PowerPoint Desktop on your Mac. Aptos Display, Aptos, and Microsoft JhengHei come with Microsoft 365. If the font menus do not list them, install or update Microsoft 365, quit PowerPoint, and open it again. Do not substitute Avenir, Helvetica, or PingFang in the file.

Set colors and layout geometry in PowerPoint. Section 6 is how the East Asian font and the `Hant` slot get into the saved file. Dropping a font-scheme XML into Office’s Theme Fonts folder is not a required step.

### 1. Start a blank deck

1. Open PowerPoint.
2. Create a blank presentation.
3. On the **Design** tab, open **Slide Size**, then **Custom Slide Size**. If that command is missing, use **File > Page Setup**.
4. Set the width to `13.333` in and the height to `7.5` in.
5. If PowerPoint asks about scaling content, choose the option that keeps the new size. The deck has no real content yet.

### 2. Set the theme colors

1. On **Design**, open the **Variants** gallery (the arrow at the right of the theme thumbnails).
2. Choose **Colors**, then **Customize Colors**.
3. For each row, open the color, choose **More Colors**, and enter the hex value. If the Mac color panel has no hex field, switch it to RGB sliders and type the red, green, and blue numbers.

| Slot | Hex | RGB |
| --- | --- | --- |
| Text/Background Dark 1 | `#161B22` | 22, 27, 34 |
| Text/Background Light 1 | `#FFFFFF` | 255, 255, 255 |
| Text/Background Dark 2 | `#526579` | 82, 101, 121 |
| Text/Background Light 2 | `#F2F4F6` | 242, 244, 246 |
| Accent 1 | `#17324D` | 23, 50, 77 |
| Accent 2 | `#D7A85B` | 215, 168, 91 |
| Accent 3 | `#7890A4` | 120, 144, 164 |
| Accent 4 | `#66717D` | 102, 113, 125 |
| Accent 5 | `#D9DEE3` | 217, 222, 227 |
| Accent 6 | `#E9EEF2` | 233, 238, 242 |
| Hyperlink | `#245B8F` | 36, 91, 143 |
| Followed Hyperlink | `#6B4E7D` | 107, 78, 125 |

4. Name the set `Corporate Minimal` and save it.

### 3. Confirm the fonts are installed

In Font Book, or in PowerPoint’s font menu, confirm **Aptos Display**, **Aptos**, and **Microsoft JhengHei**. If any name is missing, stop and install Microsoft 365 fonts before you continue.

The Mac font dialog, when it exists, sets the heading font and the body font only. It does not set East Asian or `Hant`. You can set the Latin theme fonts to Aptos Display and Aptos if PowerPoint shows **Customize Fonts**. Leave East Asian to section 6.

### 4. Build the master

1. Choose **View > Slide Master**.
2. Click the large thumbnail at the top. That is the master, not a layout.
3. Set its background to solid white `#FFFFFF` if it is not already white.
4. Delete sample text in the master’s title and body style boxes, or leave the style boxes if PowerPoint will not delete them. Do not leave “Click to edit Master title style” as real slide copy. The style boxes teach the theme font. They are not the Cover, Section, or Content placeholders.
5. Do not draw a gold bar or a gold rule on the master. Those shapes belong to layouts.
6. Choose **Insert > Header and Footer** (or the **Slide Master** tab’s header command). Turn on **Footer** and **Slide number**. Apply it to the master. Turn the date off.
7. Move and resize the footer and slide-number placeholders to the master table in section 3. Set them to the theme body font, 12 pt, Slate `#526579`. Footer is left aligned. Slide number is right aligned. Turn bold and italic off. Set the vertical alignment to top.
8. Leave the master background white.

### 5. Build the three layouts

Use the tables in section 4. Those numbers are `layout_rules.yaml`.

1. Still in Slide Master view, right-click the layout thumbnails under the master and delete every layout except three.
2. Rename the remaining three, in this order: `01 Cover`, `02 Section Divider`, `03 Standard Content`. Right-click a thumbnail and choose **Rename Layout**.
3. On each layout, select a placeholder and set its position and size from section 4. The size fields are in inches.
4. To add a missing placeholder, use **Slide Master > Insert Placeholder**. Choose **Title**, **Subtitle**, or **Text**. **Text** is the body placeholder. Do not use a picture, chart, or table placeholder.
5. If **Subtitle** is not in the Insert Placeholder menu, insert **Text**, then in the selection pane or the right-click menu set the placeholder type to Subtitle if PowerPoint offers it. The placeholder must be a real subtitle or body placeholder, not a normal text box drawn from **Insert > Text Box**. A normal text box does not inherit the layout.
6. Set each placeholder’s font role, size, color, horizontal alignment, bold, italic, and vertical anchor from section 4. Pick the theme heading or theme body entry, then the point size. Do not replace that theme font with a typed family name. Turn bold and italic off. Set the vertical alignment to top.
7. On `01 Cover` and `02 Section Divider`, set **Format Background** to solid Accent 1 `#17324D`. On `03 Standard Content`, choose the background option that follows the master.
8. On Cover and Section, select the inherited footer and slide number and set their font color to Pale Blue `#E9EEF2`. Do not move them.
9. On Cover only, draw the `gold_bar` from section 4. On Standard Content only, draw the `gold_rule` from section 4. Use **Insert > Shape > Rectangle**, set the size, fill it with Accent 2, and turn the outline off. Do not put the bar on Section or Standard Content. Do not put the rule on the master, Cover, or Section.
10. Close Slide Master view.

### Save the presentation

1. Delete extra slides until one slide is left. PowerPoint usually will not save a file with zero slides. That last slide should use the `03 Standard Content` layout and its placeholders should be empty. Do not type sample titles.
2. Choose **File > Save As**.
3. Format: **PowerPoint Presentation (.pptx)**. Not PowerPoint Template, not `.potx`, not `.ppt`.
4. File name: `corporate-minimal.pptx`.
5. Save it into your clone at `presentation-design-system/templates/`. Replace nothing else in that folder.
6. Quit PowerPoint so the file is fully written.
7. Do the East Asian section below before treating the file as finished. A save from the Mac font dialog does not by itself prove that `Hant` is Microsoft JhengHei.

## 6. East Asian font and the `Hant` slot

The committed file has to name Microsoft JhengHei in two places inside `ppt/theme/theme1.xml`, on both the heading scheme (`a:majorFont`) and the body scheme (`a:minorFont`):

- `a:ea` (East Asian)
- `a:font script="Hant"` (Traditional Chinese)

`a:ea` alone is not enough. Office’s usual theme already has a `Hant` entry, and that entry is often `新細明體`. A script entry is the face Office uses for that script. Leaving `Hant` as `新細明體` keeps Traditional Chinese on the old default even when `a:ea` says Microsoft JhengHei.

Latin faces in the same scheme: major `Aptos Display`, minor `Aptos`.

This was checked against Office’s font-scheme format and against published Mac procedures. PowerPoint for Mac was not run in this environment, so none of the menu or folder steps below were executed here.

### What the Theme Fonts folder drop is

A standalone font scheme is a small XML file. The smallest file Office’s readers accept is:

```xml
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:fontScheme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Corporate Minimal">
  <a:majorFont>
    <a:latin typeface="Aptos Display"/>
    <a:ea typeface="Microsoft JhengHei"/>
    <a:cs typeface=""/>
  </a:majorFont>
  <a:minorFont>
    <a:latin typeface="Aptos"/>
    <a:ea typeface="Microsoft JhengHei"/>
    <a:cs typeface=""/>
  </a:minorFont>
</a:fontScheme>
```

`majorFont` is the heading. `minorFont` is the body. `latin`, `ea`, and `cs` are required. `name` is required. Script entries such as `Hant` are optional. The sample above does not set `Hant`.

Published locations for Microsoft 365 for Mac, both under the same Office container:

| Reported for | Folder |
| --- | --- |
| Office 2016 through 2024 and Microsoft 365, and PowerPoint 16.90 (build 24101387) | `~/Library/Group Containers/UBF8T346G9.Office/User Content/Themes/Theme Fonts` |
| PowerPoint 16.105.2 (build 26012530) on macOS Tahoe, February 2026 | `~/Library/Group Containers/UBF8T346G9.Office/User Content.localized/Themes.localized/Theme Fonts` |

Finder often hides the `.localized` suffix, so the second folder can look like `User Content/Themes/Theme Fonts` in a window while Terminal shows `User Content.localized/Themes.localized`. On some installs those are one folder. On others both exist, and a file in the wrong one is ignored. The path depends on the Office build.

PowerPoint discovers a valid file by its file name, not by the `name` attribute. `Corporate Minimal.xml` is the menu label `Corporate Minimal`. It shows under **View > Slide Master > Fonts**, in a **Custom** group, usually after you quit and reopen PowerPoint. **Design > Variants > Fonts** is not a reliable place to look. Applying the item copies that scheme into `ppt/theme/theme1.xml`.

The file is easy to make invisible to PowerPoint: rich text from TextEdit, curly quotes, or non-breaking spaces. Office then skips the file with no error. Reports through 2017 and later also include cases where the file was in the documented folder and never appeared in the menu.

Because the folder depends on the build, the menu discovery fails quietly, and a minimal scheme does not set `Hant`, this folder drop is not a required step. Do not commit that XML file. It is a local Office preference, not part of the repo.

### Reproducible way to put the scheme in the PPTX

Build and save the presentation with section 5 first. Then edit the theme part inside that `.pptx`. A `.pptx` is a zip. This changes no font files and no Office theme folder.

1. Quit PowerPoint.
2. Unpack a copy of the file:

```bash
rm -rf /tmp/cm-unpacked
mkdir /tmp/cm-unpacked
unzip -q presentation-design-system/templates/corporate-minimal.pptx -d /tmp/cm-unpacked
```

3. Open `/tmp/cm-unpacked/ppt/theme/theme1.xml` in a plain-text editor. If more than one `ppt/theme/themeN.xml` exists, edit the theme the slide master uses.
4. In both `a:majorFont` and `a:minorFont`:
   - Set `a:latin` to `Aptos Display` on the major font and `Aptos` on the minor font.
   - Set `a:ea` to `typeface="Microsoft JhengHei"`.
   - If `a:font script="Hant"` is already there, change its `typeface` to `Microsoft JhengHei`.
   - If it is missing, add one element after `a:cs`: `<a:font script="Hant" typeface="Microsoft JhengHei"/>`.
   - Do not leave a second `Hant` element. Do not leave `新細明體` on `Hant`.
5. Pack it again from inside the unpacked folder so `[Content_Types].xml` stays at the root of the zip. Leave out Finder metadata:

```bash
cd /tmp/cm-unpacked
rm -f /tmp/corporate-minimal.pptx
zip -r -X /tmp/corporate-minimal.pptx . -x "*.DS_Store" -x "__MACOSX/*"
```

6. Replace `presentation-design-system/templates/corporate-minimal.pptx` with `/tmp/corporate-minimal.pptx` only after the check below passes.
7. Open that file once in PowerPoint and save it again, then run the check a second time. If the second save puts `新細明體` back on `Hant`, the file is not ready.

### How to verify

From the repo root:

```bash
unzip -p presentation-design-system/templates/corporate-minimal.pptx ppt/theme/theme1.xml
```

In both `a:majorFont` and `a:minorFont`, all of these must be true:

- Major `a:latin` typeface is `Aptos Display`. Minor `a:latin` typeface is `Aptos`.
- `a:ea` typeface is `Microsoft JhengHei`.
- There is one `a:font script="Hant"` and its typeface is `Microsoft JhengHei`.
- `Hant` is not `新細明體`.

That check is the acceptance test for the font scheme. A font name in the PowerPoint toolbar is not a substitute for it.
