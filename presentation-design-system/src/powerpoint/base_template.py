"""Apply layout_rules.yaml to the base presentation.

Slide size is taken from the design tokens and checked against the canvas
inches in layout_rules.yaml. Placeholder positions stay on those inches.
They are not scaled when the slide width changes.

Latin theme faces stay Aptos Display and Aptos. East Asian and Traditional
Chinese (Hant) are Microsoft JhengHei. Placeholder runs reference those
theme slots (+mj-lt / +mn-lt and +mj-ea / +mn-ea). They do not store a
second concrete typeface.

Each layout draws only the shapes listed on that layout. The gold bar is
on 01 Cover. The gold rule is on 03 Standard Content. The master has no
decorative shape, so Section Divider does not inherit one.
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from pathlib import Path
from typing import Any

import yaml

EMU_PER_INCH = 914400

NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_LAYOUT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout"
REL_THEME = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme"

PH_TYPE = {
    "title": ("title", None),
    "subtitle": ("subTitle", "1"),
    "body": ("body", "2"),
    "footer": ("ftr", "3"),
    "slide_number": ("sldNum", "4"),
}

ALIGN = {"left": "l", "right": "r"}
ANCHOR = {"top": "t"}
THEME_FONT_REFS = {
    "theme_heading": ("+mj-lt", "+mj-ea", "+mj-cs"),
    "theme_body": ("+mn-lt", "+mn-ea", "+mn-cs"),
}

THEME_SLOTS = (
    "dk1",
    "lt1",
    "dk2",
    "lt2",
    "accent1",
    "accent2",
    "accent3",
    "accent4",
    "accent5",
    "accent6",
    "hlink",
    "folHlink",
)

TOKEN_TO_SLOT = {
    "dark1": "dk1",
    "light1": "lt1",
    "dark2": "dk2",
    "light2": "lt2",
    "accent1": "accent1",
    "accent2": "accent2",
    "accent3": "accent3",
    "accent4": "accent4",
    "accent5": "accent5",
    "accent6": "accent6",
    "hyperlink": "hlink",
    "followed_hyperlink": "folHlink",
}


def inches_to_emu(value: float) -> int:
    """Convert inches to the nearest whole EMU.

    11.993 inches and 1.513 inches are not whole EMUs. They round to
    10966399 and 1383487.
    """

    return int(round(float(value) * EMU_PER_INCH))


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} did not contain a mapping")
    return data


def apply_base_template(source: Path, destination: Path, config_dir: Path) -> dict[str, Any]:
    """Write destination from source. Source is not modified."""

    rules = load_yaml(config_dir / "layout_rules.yaml")
    tokens = load_yaml(config_dir / "design_tokens.yaml")
    _check_rule_colors(rules, tokens)
    notes = _inspect_source(source)
    with zipfile.ZipFile(source) as package:
        files = {name: package.read(name) for name in package.namelist()}
    width, height = _approved_slide_size(tokens, rules)
    _set_slide_size(files, width, height)
    _apply_theme(files, tokens, rules)
    _apply_master_and_layouts(files, rules)
    _drop_extra_layouts(files)
    destination.parent.mkdir(parents=True, exist_ok=True)
    _write_package(destination, files)
    notes["hant_corrected_to"] = rules["theme_fonts"]["hant"]
    notes["width_emu"] = width
    notes["height_emu"] = height
    return notes


def _approved_slide_size(tokens: dict[str, Any], rules: dict[str, Any]) -> tuple[int, int]:
    width = int(tokens["slide_size"]["width_emu"])
    height = int(tokens["slide_size"]["height_emu"])
    canvas = rules["canvas"]
    if inches_to_emu(canvas["width_in"]) != width or inches_to_emu(canvas["height_in"]) != height:
        raise ValueError("layout_rules canvas inches do not match design token EMUs")
    return width, height


def _set_slide_size(files: dict[str, bytes], width: int, height: int) -> None:
    presentation = files["ppt/presentation.xml"].decode("utf-8")
    updated, count = re.subn(
        r"<p:sldSz\b[^>]*/>",
        f'<p:sldSz cx="{width}" cy="{height}"/>',
        presentation,
        count=1,
    )
    if count != 1:
        raise ValueError("presentation.xml has no single slide size")
    files["ppt/presentation.xml"] = updated.encode("utf-8")


def _check_rule_colors(rules: dict[str, Any], tokens: dict[str, Any]) -> None:
    theme = tokens["theme_colors"]
    for shape in rules["master"]["shapes"]:
        _same_color(shape["fill"], theme[shape["token"]], shape["name"])
    for placeholder in rules["master"]["placeholders"]:
        _same_color(placeholder["color"], theme[placeholder["color_token"]], placeholder["name"])
        _require_style(placeholder)
    for layout in rules["layouts"]:
        background = layout["background"]
        _same_color(background["color"], theme[background["token"]], layout["name"])
        for shape in layout["shapes"]:
            _same_color(shape["fill"], theme[shape["token"]], shape["name"])
        for placeholder in layout["placeholders"]:
            _same_color(placeholder["color"], theme[placeholder["color_token"]], placeholder["name"])
            _require_style(placeholder)


def _same_color(hex_value: str, token_value: str, label: str) -> None:
    if hex_value.upper() != token_value.upper():
        raise ValueError(f"{label} color {hex_value} does not match token {token_value}")


def _require_style(placeholder: dict[str, Any]) -> None:
    for key in ("bold", "italic", "anchor", "align", "font_family", "font_role", "size_pt"):
        if key not in placeholder:
            raise ValueError(f"{placeholder.get('name')} is missing {key}")
    if placeholder["anchor"] not in ANCHOR:
        raise ValueError(f"Unsupported anchor {placeholder['anchor']}")
    if placeholder["align"] not in ALIGN:
        raise ValueError(f"Unsupported align {placeholder['align']}")


def _inspect_source(source: Path) -> dict[str, Any]:
    with zipfile.ZipFile(source) as package:
        presentation = package.read("ppt/presentation.xml").decode("utf-8")
        theme = package.read("ppt/theme/theme1.xml").decode("utf-8")
    found = re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"', presentation)
    if found is None:
        raise ValueError("Source presentation has no slide size")
    return {
        "source_width_emu": int(found.group(1)),
        "source_height_emu": int(found.group(2)),
        "source_hant": "新細明體" if "新細明體" in theme else "absent",
        "source_ea_empty": '<a:ea typeface=""/>' in theme,
    }


def _apply_theme(files: dict[str, bytes], tokens: dict[str, Any], rules: dict[str, Any]) -> None:
    theme = files["ppt/theme/theme1.xml"].decode("utf-8")
    start = theme.find("<a:clrScheme")
    end = theme.find("</a:clrScheme>") + len("</a:clrScheme>")
    scheme = theme[start:end]
    colors = tokens["theme_colors"]
    scheme = scheme.replace(
        '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>',
        f'<a:dk1><a:srgbClr val="{colors["dark1"][1:]}"/></a:dk1>',
    )
    scheme = scheme.replace(
        '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>',
        f'<a:lt1><a:srgbClr val="{colors["light1"][1:]}"/></a:lt1>',
    )
    for token_name, slot in TOKEN_TO_SLOT.items():
        if slot in ("dk1", "lt1"):
            continue
        old_values = ("0E2841", "E8E8E8", "156082", "E97132", "196B24", "0F9ED5", "A02B93", "4EA72E", "467886", "96607D")
        hex_value = colors[token_name][1:].upper()
        for old in old_values:
            needle = f"<a:{slot}><a:srgbClr val=\"{old}\"/></a:{slot}>"
            if needle in scheme:
                scheme = scheme.replace(needle, f'<a:{slot}><a:srgbClr val="{hex_value}"/></a:{slot}>', 1)
                break
        else:
            if f'<a:{slot}><a:srgbClr val="{hex_value}"/></a:{slot}>' not in scheme:
                raise ValueError(f"Could not update theme slot {slot}")
    for token_name, slot in TOKEN_TO_SLOT.items():
        hex_value = colors[token_name][1:].upper()
        if f'<a:{slot}><a:srgbClr val="{hex_value}"/></a:{slot}>' not in scheme:
            raise ValueError(f"Theme slot {slot} is not {hex_value}")
    theme = theme[:start] + scheme + theme[end:]
    font_start = theme.find("<a:fontScheme")
    font_end = theme.find("</a:fontScheme>") + len("</a:fontScheme>")
    fonts = theme[font_start:font_end]
    fonts = _ensure_theme_fonts(fonts, rules["theme_fonts"])
    theme = theme[:font_start] + fonts + theme[font_end:]
    files["ppt/theme/theme1.xml"] = theme.encode("utf-8")


def _ensure_theme_fonts(fonts: str, theme_fonts: dict[str, Any]) -> str:
    heading = theme_fonts["heading_latin"]
    body = theme_fonts["body_latin"]
    east_asian = theme_fonts["east_asian"]
    hant = theme_fonts["hant"]
    if f'typeface="{heading}"' not in fonts or f'typeface="{body}"' not in fonts:
        raise ValueError(f"Latin theme faces are not {heading} and {body}")
    ready = (
        fonts.count(f'<a:ea typeface="{east_asian}"/>') == 2
        and fonts.count(f'<a:font script="Hant" typeface="{hant}"/>') == 2
        and "新細明體" not in fonts
    )
    if ready:
        return fonts
    ea_count = fonts.count('<a:ea typeface=""/>')
    hant_count = fonts.count('<a:font script="Hant" typeface="新細明體"/>')
    if ea_count != 2 or hant_count != 2:
        raise ValueError(
            f"Expected 2 empty East Asian faces and 2 Hant faces, found {ea_count} and {hant_count}"
        )
    fonts = fonts.replace('<a:ea typeface=""/>', f'<a:ea typeface="{east_asian}"/>')
    fonts = fonts.replace(
        '<a:font script="Hant" typeface="新細明體"/>',
        f'<a:font script="Hant" typeface="{hant}"/>',
    )
    return fonts


def _apply_master_and_layouts(files: dict[str, bytes], rules: dict[str, Any]) -> None:
    master = files["ppt/slideMasters/slideMaster1.xml"].decode("utf-8")
    master = master.replace("<p:cSld>", '<p:cSld name="Corporate Minimal">', 1)
    master = _replace_block(master, "p:bg", _solid_background(rules["master"]["background"]["color"]))
    master_parts = [
        _placeholder_xml(item, 2 + index, rules, field_id_suffix=f"master-{item['name']}")
        for index, item in enumerate(rules["master"]["placeholders"])
    ]
    master = _replace_block(master, "p:spTree", _sp_tree(master_parts))
    master = _replace_block(master, "p:sldLayoutIdLst", _first_three_layout_ids(master))
    files["ppt/slideMasters/slideMaster1.xml"] = master.encode("utf-8")

    layouts = rules["layouts"]
    if [item["name"] for item in layouts] != ["01 Cover", "02 Section Divider", "03 Standard Content"]:
        raise ValueError("YAML layouts are not the three approved names")
    if rules["master"]["shapes"]:
        raise ValueError("The master does not own a decorative shape")
    for number, layout in enumerate(layouts, start=1):
        xml = _layout_xml(layout, layout["shapes"], rules)
        files[f"ppt/slideLayouts/slideLayout{number}.xml"] = xml.encode("utf-8")
    files["ppt/slides/slide1.xml"] = _blank_standard_slide(layouts[2], rules).encode("utf-8")
    files["ppt/slides/_rels/slide1.xml.rels"] = _slide_rels().encode("utf-8")
    files["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = _master_rels().encode("utf-8")


def _first_three_layout_ids(master_xml: str) -> str:
    block = _block(master_xml, "p:sldLayoutIdLst")
    ids = []
    cursor = 0
    while True:
        found = block.find("<p:sldLayoutId ", cursor)
        if found < 0:
            break
        end = block.find("/>", found)
        ids.append(block[found : end + 2])
        cursor = end + 2
    if len(ids) < 3:
        raise ValueError("Master does not have three layout ids to keep")
    return "<p:sldLayoutIdLst>" + "".join(ids[:3]) + "</p:sldLayoutIdLst>"


def _drop_extra_layouts(files: dict[str, bytes]) -> None:
    for number in range(4, 12):
        files.pop(f"ppt/slideLayouts/slideLayout{number}.xml", None)
        files.pop(f"ppt/slideLayouts/_rels/slideLayout{number}.xml.rels", None)
    content_types = files["[Content_Types].xml"].decode("utf-8")
    for number in range(4, 12):
        needle = (
            f'<Override PartName="/ppt/slideLayouts/slideLayout{number}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        )
        content_types = content_types.replace(needle, "")
    files["[Content_Types].xml"] = content_types.encode("utf-8")


def _layout_xml(layout: dict[str, Any], shapes: list[dict[str, Any]], rules: dict[str, Any]) -> str:
    parts: list[str] = []
    next_id = 2
    for shape in shapes:
        parts.append(_shape_xml(shape, next_id))
        next_id += 1
    for placeholder in layout["placeholders"]:
        parts.append(_placeholder_xml(placeholder, next_id, rules, field_id_suffix=f"{layout['name']}-{placeholder['name']}"))
        next_id += 1
    background = ""
    if not layout["background"]["follows_master"]:
        background = _solid_background(layout["background"]["color"])
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'type="cust" preserve="1">'
        f'<p:cSld name="{layout["name"]}">'
        f"{background}{_sp_tree(parts)}</p:cSld>"
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        '<p:hf hdr="0" ftr="1" dt="0" sldNum="1"/>'
        "</p:sldLayout>"
    )


def _blank_standard_slide(layout: dict[str, Any], rules: dict[str, Any]) -> str:
    parts = []
    for index, placeholder in enumerate(layout["placeholders"]):
        parts.append(
            _placeholder_xml(
                placeholder,
                2 + index,
                rules,
                field_id_suffix=f"slide-{placeholder['name']}",
            )
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        f'<p:cSld>{_sp_tree(parts)}</p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        "</p:sld>"
    )


def _sp_tree(parts: list[str]) -> str:
    return (
        "<p:spTree>"
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        "<p:grpSpPr><a:xfrm><a:off x=\"0\" y=\"0\"/><a:ext cx=\"0\" cy=\"0\"/>"
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        + "".join(parts)
        + "</p:spTree>"
    )


def _solid_background(hex_color: str) -> str:
    return (
        "<p:bg><p:bgPr>"
        f'<a:solidFill><a:srgbClr val="{hex_color[1:].upper()}"/></a:solidFill>'
        "<a:effectLst/>"
        "</p:bgPr></p:bg>"
    )


def _shape_xml(shape: dict[str, Any], shape_id: int) -> str:
    return (
        "<p:sp>"
        "<p:nvSpPr>"
        f'<p:cNvPr id="{shape_id}" name="{shape["name"]}"/>'
        "<p:cNvSpPr/>"
        '<p:nvPr userDrawn="1"/>'
        "</p:nvSpPr>"
        "<p:spPr>"
        "<a:xfrm>"
        f'<a:off x="{inches_to_emu(shape["x_in"])}" y="{inches_to_emu(shape["y_in"])}"/>'
        f'<a:ext cx="{inches_to_emu(shape["width_in"])}" cy="{inches_to_emu(shape["height_in"])}"/>'
        "</a:xfrm>"
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        f'<a:solidFill><a:srgbClr val="{shape["fill"][1:].upper()}"/></a:solidFill>'
        "<a:ln><a:noFill/></a:ln>"
        "</p:spPr>"
        "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang=\"en-US\"/></a:p></p:txBody>"
        "</p:sp>"
    )


def _placeholder_xml(placeholder: dict[str, Any], shape_id: int, rules: dict[str, Any], field_id_suffix: str) -> str:
    ooxml_type, idx = PH_TYPE[placeholder["type"]]
    idx_attr = "" if idx is None else f' idx="{idx}"'
    align = ALIGN[placeholder["align"]]
    anchor = ANCHOR[placeholder["anchor"]]
    bold = "1" if placeholder["bold"] else "0"
    italic = "1" if placeholder["italic"] else "0"
    size = int(placeholder["size_pt"]) * 100
    color = placeholder["color"][1:].upper()
    faces = _theme_font_elements(placeholder, rules)
    run = (
        f'<a:defRPr sz="{size}" b="{bold}" i="{italic}">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f"{faces}"
        "</a:defRPr>"
    )
    if placeholder["type"] == "slide_number":
        field_id = _field_id(field_id_suffix)
        text = (
            f'<a:fld id="{field_id}" type="slidenum">'
            f'<a:rPr lang="en-US" sz="{size}" b="{bold}" i="{italic}">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f"{faces}"
            "</a:rPr><a:t>1</a:t></a:fld>"
        )
    else:
        text = ""
    return (
        "<p:sp>"
        "<p:nvSpPr>"
        f'<p:cNvPr id="{shape_id}" name="{placeholder["name"]}"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        f"<p:nvPr><p:ph type=\"{ooxml_type}\"{idx_attr}/></p:nvPr>"
        "</p:nvSpPr>"
        "<p:spPr>"
        "<a:xfrm>"
        f'<a:off x="{inches_to_emu(placeholder["x_in"])}" y="{inches_to_emu(placeholder["y_in"])}"/>'
        f'<a:ext cx="{inches_to_emu(placeholder["width_in"])}" cy="{inches_to_emu(placeholder["height_in"])}"/>'
        "</a:xfrm>"
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        "</p:spPr>"
        "<p:txBody>"
        f'<a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="{anchor}"/>'
        "<a:lstStyle>"
        f'<a:lvl1pPr algn="{align}"><a:buNone/>{run}</a:lvl1pPr>'
        "</a:lstStyle>"
        f'<a:p><a:pPr algn="{align}"/>{text}'
        f'<a:endParaRPr lang="en-US" sz="{size}" b="{bold}" i="{italic}">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f"{faces}"
        "</a:endParaRPr></a:p>"
        "</p:txBody>"
        "</p:sp>"
    )


def _theme_font_elements(placeholder: dict[str, Any], rules: dict[str, Any]) -> str:
    role = placeholder["font_role"]
    if role not in THEME_FONT_REFS:
        raise ValueError(f"Unsupported font role {role}")
    fonts = rules["theme_fonts"]
    expected = fonts["heading_latin"] if role == "theme_heading" else fonts["body_latin"]
    if placeholder["font_family"] != expected:
        raise ValueError(f"{placeholder['name']} family {placeholder['font_family']} does not match {expected}")
    latin, east_asian, complex_script = THEME_FONT_REFS[role]
    return (
        f'<a:latin typeface="{latin}"/>'
        f'<a:ea typeface="{east_asian}"/>'
        f'<a:cs typeface="{complex_script}"/>'
    )


def _field_id(seed: str) -> str:
    padded = hashlib.sha1(seed.encode("utf-8")).hexdigest()[:32]
    return "{" + padded[:8] + "-" + padded[8:12] + "-" + padded[12:16] + "-" + padded[16:20] + "-" + padded[20:32] + "}"


def _master_rels() -> str:
    rows = [
        f'<Relationship Id="rId1" Type="{REL_LAYOUT}" Target="../slideLayouts/slideLayout1.xml"/>',
        f'<Relationship Id="rId2" Type="{REL_LAYOUT}" Target="../slideLayouts/slideLayout2.xml"/>',
        f'<Relationship Id="rId3" Type="{REL_LAYOUT}" Target="../slideLayouts/slideLayout3.xml"/>',
        f'<Relationship Id="rId12" Type="{REL_THEME}" Target="../theme/theme1.xml"/>',
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">' + "".join(rows) + "</Relationships>"
    )


def _slide_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">'
        f'<Relationship Id="rId1" Type="{REL_LAYOUT}" Target="../slideLayouts/slideLayout3.xml"/>'
        "</Relationships>"
    )


def _block(xml: str, tag: str) -> str:
    start = xml.find(f"<{tag}")
    if start < 0:
        start = xml.find(f"<{tag}>")
    end_tag = f"</{tag}>"
    end = xml.find(end_tag, start)
    if start < 0 or end < 0:
        raise ValueError(f"Missing {tag}")
    return xml[start : end + len(end_tag)]


def _replace_block(xml: str, tag: str, replacement: str) -> str:
    current = _block(xml, tag)
    return xml.replace(current, replacement, 1)


def _write_package(destination: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as package:
        names = ["[Content_Types].xml"] + [name for name in files if name != "[Content_Types].xml"]
        for name in names:
            package.writestr(name, files[name])


def write_preview(template: Path, preview: Path) -> None:
    """Save one extra slide of each layout. The preview is not the template."""

    from pptx import Presentation

    presentation = Presentation(str(template))
    for layout in presentation.slide_layouts:
        presentation.slides.add_slide(layout)
    # Drop the template's original blank slide so the preview is one slide per layout.
    slide_id = presentation.slides._sldIdLst[0]
    relationship_id = slide_id.get(
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    )
    presentation.part.drop_rel(relationship_id)
    presentation.slides._sldIdLst.remove(slide_id)
    preview.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(str(preview))
