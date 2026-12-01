"""Checks for the Mac-authored base presentation after layout rules are applied."""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import yaml
from pptx import Presentation

from powerpoint.base_template import inches_to_emu, write_preview

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "corporate-minimal.pptx"
RULES = ROOT / "config" / "layout_rules.yaml"
TOKENS = ROOT / "config" / "design_tokens.yaml"

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"

PH = {
    "title": "title",
    "subtitle": "subTitle",
    "body": "body",
    "footer": "ftr",
    "slide_number": "sldNum",
}
ALIGN = {"left": "l", "right": "r"}


def _rules() -> dict:
    return yaml.safe_load(RULES.read_text(encoding="utf-8"))


def _tokens() -> dict:
    return yaml.safe_load(TOKENS.read_text(encoding="utf-8"))


def _package() -> zipfile.ZipFile:
    assert TEMPLATE.is_file(), "corporate-minimal.pptx is missing"
    package = zipfile.ZipFile(TEMPLATE)
    assert package.testzip() is None
    return package


def _xml(package: zipfile.ZipFile, name: str) -> ET.Element:
    return ET.fromstring(package.read(name))


def test_inches_round_the_two_non_integral_widths() -> None:
    rules = _rules()
    tokens = _tokens()
    assert inches_to_emu(11.993) == 10_966_399
    assert inches_to_emu(1.513) == 1_383_487
    assert inches_to_emu(0.67) == 612_648
    assert inches_to_emu(rules["canvas"]["width_in"]) == int(tokens["slide_size"]["width_emu"]) == 12_192_000
    assert inches_to_emu(rules["canvas"]["height_in"]) == int(tokens["slide_size"]["height_emu"]) == 6_858_000


def test_package_has_one_master_and_three_layouts() -> None:
    rules = _rules()
    tokens = _tokens()
    with _package() as package:
        names = package.namelist()
        assert "[Content_Types].xml" in names
        assert names.count("ppt/slideMasters/slideMaster1.xml") == 1
        assert not any(name.startswith("ppt/slideMasters/slideMaster2") for name in names)
        for number in range(4, 12):
            assert f"ppt/slideLayouts/slideLayout{number}.xml" not in names
        presentation = _xml(package, "ppt/presentation.xml")
        size = presentation.find(f"{P}sldSz")
        assert size is not None
        assert int(size.get("cx")) == inches_to_emu(rules["canvas"]["width_in"])
        assert int(size.get("cy")) == inches_to_emu(rules["canvas"]["height_in"])
        assert int(size.get("cx")) == int(tokens["slide_size"]["width_emu"]) == 12_192_000
        assert int(size.get("cy")) == int(tokens["slide_size"]["height_emu"]) == 6_858_000
        masters = presentation.find(f"{P}sldMasterIdLst")
        assert masters is not None and len(list(masters)) == 1
        master = _xml(package, "ppt/slideMasters/slideMaster1.xml")
        assert master.find(f"{P}cSld").get("name") == rules["identity"]["master_name"]
        layout_ids = master.find(f"{P}sldLayoutIdLst")
        assert layout_ids is not None and len(list(layout_ids)) == 3
        layouts = [
            _xml(package, f"ppt/slideLayouts/slideLayout{number}.xml")
            for number in (1, 2, 3)
        ]
        assert [layout.find(f"{P}cSld").get("name") for layout in layouts] == [
            item["name"] for item in rules["layouts"]
        ]


def test_theme_colors_and_fonts() -> None:
    tokens = _tokens()
    rules = _rules()
    slot = {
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
    with _package() as package:
        theme = _xml(package, "ppt/theme/theme1.xml")
        scheme = theme.find(f"{A}themeElements/{A}clrScheme")
        assert scheme is not None
        for token_name, element_name in slot.items():
            node = scheme.find(f"{A}{element_name}/{A}srgbClr")
            assert node is not None, element_name
            assert node.get("val").upper() == tokens["theme_colors"][token_name][1:].upper()
        fonts = theme.find(f"{A}themeElements/{A}fontScheme")
        assert fonts is not None
        major = fonts.find(f"{A}majorFont")
        minor = fonts.find(f"{A}minorFont")
        assert major.find(f"{A}latin").get("typeface") == rules["theme_fonts"]["heading_latin"]
        assert minor.find(f"{A}latin").get("typeface") == rules["theme_fonts"]["body_latin"]
        for block in (major, minor):
            assert block.find(f"{A}ea").get("typeface") == "Microsoft JhengHei"
            hant = [item for item in block.findall(f"{A}font") if item.get("script") == "Hant"]
            assert len(hant) == 1
            assert hant[0].get("typeface") == "Microsoft JhengHei"
        raw = package.read("ppt/theme/theme1.xml").decode("utf-8")
        assert "新細明體" not in raw


def test_layout_placeholders_geometry_and_type() -> None:
    rules = _rules()
    with _package() as package:
        master = _xml(package, "ppt/slideMasters/slideMaster1.xml")
        _assert_placeholders(master, rules["master"]["placeholders"], rules)
        assert _shape_names(master) == []
        _assert_background(master, rules["master"]["background"]["color"])
        for number, layout_rule in enumerate(rules["layouts"], start=1):
            layout = _xml(package, f"ppt/slideLayouts/slideLayout{number}.xml")
            _assert_placeholders(layout, layout_rule["placeholders"], rules)
            if layout_rule["background"]["follows_master"]:
                assert layout.find(f"{P}cSld/{P}bg") is None
            else:
                _assert_background(layout, layout_rule["background"]["color"])
        cover = _xml(package, "ppt/slideLayouts/slideLayout1.xml")
        section = _xml(package, "ppt/slideLayouts/slideLayout2.xml")
        standard = _xml(package, "ppt/slideLayouts/slideLayout3.xml")
        assert rules["master"]["shapes"] == []
        assert [shape["name"] for shape in rules["layouts"][0]["shapes"]] == ["gold_bar"]
        assert rules["layouts"][1]["shapes"] == []
        assert [shape["name"] for shape in rules["layouts"][2]["shapes"]] == ["gold_rule"]
        assert _shape_names(cover) == ["gold_bar"]
        assert _shape_names(section) == []
        assert _shape_names(standard) == ["gold_rule"]
        _assert_shape(cover, rules["layouts"][0]["shapes"][0])
        _assert_shape(standard, rules["layouts"][2]["shapes"][0])
        assert _shape_names(master) == []
        assert package.read("ppt/slideMasters/slideMaster1.xml").decode("utf-8").count('name="gold_rule"') == 0
        assert package.read("ppt/slideLayouts/slideLayout2.xml").decode("utf-8").count("gold_rule") == 0
        rule_parts = [
            name
            for name in package.namelist()
            if name.endswith(".xml") and b'name="gold_rule"' in package.read(name)
        ]
        assert rule_parts == ["ppt/slideLayouts/slideLayout3.xml"]
        for shape in cover.iter(f"{P}sp"):
            if _name(shape) == "gold_bar":
                assert shape.find(f".//{P}ph") is None
        for layout in (cover, section, standard):
            text_shapes = [shape for shape in layout.iter(f"{P}sp") if _name(shape) not in {"gold_bar", "gold_rule"}]
            assert text_shapes
            for shape in text_shapes:
                assert shape.find(f".//{P}ph") is not None


def test_python_pptx_reads_three_layout_names(tmp_path: Path) -> None:
    presentation = Presentation(str(TEMPLATE))
    assert len(presentation.slide_masters) == 1
    assert [layout.name for layout in presentation.slide_layouts] == [
        "01 Cover",
        "02 Section Divider",
        "03 Standard Content",
    ]
    preview = tmp_path / "layout-preview.pptx"
    write_preview(TEMPLATE, preview)
    preview_deck = Presentation(str(preview))
    assert len(preview_deck.slides) == 3
    assert [slide.slide_layout.name for slide in preview_deck.slides] == [
        "01 Cover",
        "02 Section Divider",
        "03 Standard Content",
    ]


def _assert_placeholders(root: ET.Element, expected: list[dict], rules: dict) -> None:
    found = {}
    for shape in root.iter(f"{P}sp"):
        ph = shape.find(f".//{P}ph")
        if ph is None:
            continue
        found[ph.get("type")] = shape
    assert set(found) == {PH[item["type"]] for item in expected}
    for item in expected:
        shape = found[PH[item["type"]]]
        xfrm = shape.find(f"{P}spPr/{A}xfrm")
        assert xfrm is not None
        off = xfrm.find(f"{A}off")
        ext = xfrm.find(f"{A}ext")
        assert abs(int(off.get("x")) - inches_to_emu(item["x_in"])) <= 1
        assert abs(int(off.get("y")) - inches_to_emu(item["y_in"])) <= 1
        assert abs(int(ext.get("cx")) - inches_to_emu(item["width_in"])) <= 1
        assert abs(int(ext.get("cy")) - inches_to_emu(item["height_in"])) <= 1
        body = shape.find(f"{P}txBody/{A}bodyPr")
        assert body is not None and body.get("anchor") == "t"
        paragraph = shape.find(f"{P}txBody/{A}lstStyle/{A}lvl1pPr")
        assert paragraph is not None and paragraph.get("algn") == ALIGN[item["align"]]
        run = paragraph.find(f"{A}defRPr")
        assert run is not None
        assert run.get("sz") == str(int(item["size_pt"]) * 100)
        assert run.get("b") == "0"
        assert run.get("i") == "0"
        assert item["bold"] is False and item["italic"] is False
        latin, east_asian, complex_script = _theme_refs(item, rules)
        assert run.find(f"{A}latin").get("typeface") == latin
        assert run.find(f"{A}ea").get("typeface") == east_asian
        assert run.find(f"{A}cs").get("typeface") == complex_script
        for node in shape.iter(f"{A}latin"):
            assert node.get("typeface") == latin
        for node in shape.iter(f"{A}ea"):
            assert node.get("typeface") == east_asian
        for node in shape.iter(f"{A}cs"):
            assert node.get("typeface") == complex_script
        fill = run.find(f"{A}solidFill/{A}srgbClr")
        assert fill is not None and fill.get("val").upper() == item["color"][1:].upper()
        if item["type"] == "slide_number":
            field = shape.find(f".//{A}fld")
            assert field is not None and field.get("type") == "slidenum"


def _theme_refs(item: dict, rules: dict) -> tuple[str, str, str]:
    role = item["font_role"]
    fonts = rules["theme_fonts"]
    if role == "theme_heading":
        assert item["font_family"] == fonts["heading_latin"] == "Aptos Display"
        return "+mj-lt", "+mj-ea", "+mj-cs"
    assert role == "theme_body"
    assert item["font_family"] == fonts["body_latin"] == "Aptos"
    return "+mn-lt", "+mn-ea", "+mn-cs"


def test_relationships_and_package_parts_resolve() -> None:
    rel_ns = "{http://schemas.openxmlformats.org/package/2006/relationships}"
    ct_ns = "{http://schemas.openxmlformats.org/package/2006/content-types}"
    with _package() as package:
        names = set(package.namelist())
        content_types = ET.fromstring(package.read("[Content_Types].xml"))
        overrides = [node.get("PartName") for node in content_types.findall(f"{ct_ns}Override")]
        layout_overrides = [part for part in overrides if part and "slideLayout" in part]
        assert layout_overrides == [
            "/ppt/slideLayouts/slideLayout1.xml",
            "/ppt/slideLayouts/slideLayout2.xml",
            "/ppt/slideLayouts/slideLayout3.xml",
        ]
        for part in overrides:
            assert part is not None
            assert part.lstrip("/") in names
        for rels_name in [name for name in names if name.endswith(".rels")]:
            root = ET.fromstring(package.read(rels_name))
            for relationship in root.findall(f"{rel_ns}Relationship"):
                target = relationship.get("Target")
                assert target and not target.startswith("http")
                resolved = _resolve_target(rels_name, target)
                assert resolved in names, f"{rels_name} -> {target}"
        master_rels = ET.fromstring(package.read("ppt/slideMasters/_rels/slideMaster1.xml.rels"))
        layout_targets = [
            relationship.get("Target")
            for relationship in master_rels.findall(f"{rel_ns}Relationship")
            if relationship.get("Type", "").endswith("/slideLayout")
        ]
        assert layout_targets == [
            "../slideLayouts/slideLayout1.xml",
            "../slideLayouts/slideLayout2.xml",
            "../slideLayouts/slideLayout3.xml",
        ]
        theme_targets = [
            relationship.get("Target")
            for relationship in master_rels.findall(f"{rel_ns}Relationship")
            if relationship.get("Type", "").endswith("/theme")
        ]
        assert theme_targets == ["../theme/theme1.xml"]
        for number in (1, 2, 3):
            layout_rels = ET.fromstring(package.read(f"ppt/slideLayouts/_rels/slideLayout{number}.xml.rels"))
            targets = [node.get("Target") for node in layout_rels.findall(f"{rel_ns}Relationship")]
            assert targets == ["../slideMasters/slideMaster1.xml"]
        slide_rels = ET.fromstring(package.read("ppt/slides/_rels/slide1.xml.rels"))
        slide_targets = [node.get("Target") for node in slide_rels.findall(f"{rel_ns}Relationship")]
        assert slide_targets == ["../slideLayouts/slideLayout3.xml"]


def _resolve_target(rels_name: str, target: str) -> str:
    source_dir = Path(rels_name).parent.parent
    parts = [part for part in source_dir.parts if part not in ("", ".")]
    for piece in target.split("/"):
        if piece in ("", "."):
            continue
        if piece == "..":
            parts.pop()
        else:
            parts.append(piece)
    return "/".join(parts)


def _assert_background(root: ET.Element, hex_color: str) -> None:
    fill = root.find(f"{P}cSld/{P}bg/{P}bgPr/{A}solidFill/{A}srgbClr")
    assert fill is not None
    assert fill.get("val").upper() == hex_color[1:].upper()


def _assert_shape(root: ET.Element, shape_rule: dict) -> None:
    for shape in root.iter(f"{P}sp"):
        if _name(shape) != shape_rule["name"]:
            continue
        xfrm = shape.find(f"{P}spPr/{A}xfrm")
        off = xfrm.find(f"{A}off")
        ext = xfrm.find(f"{A}ext")
        assert abs(int(off.get("x")) - inches_to_emu(shape_rule["x_in"])) <= 1
        assert abs(int(off.get("y")) - inches_to_emu(shape_rule["y_in"])) <= 1
        assert abs(int(ext.get("cx")) - inches_to_emu(shape_rule["width_in"])) <= 1
        assert abs(int(ext.get("cy")) - inches_to_emu(shape_rule["height_in"])) <= 1
        fill = shape.find(f"{P}spPr/{A}solidFill/{A}srgbClr")
        assert fill is not None and fill.get("val").upper() == shape_rule["fill"][1:].upper()
        assert shape.find(f"{P}spPr/{A}ln/{A}noFill") is not None
        return
    raise AssertionError(shape_rule["name"])


def _shape_names(root: ET.Element) -> list[str]:
    names = []
    for shape in root.iter(f"{P}sp"):
        if shape.find(f".//{P}ph") is None:
            names.append(_name(shape))
    return names


def _name(shape: ET.Element) -> str:
    node = shape.find(f"{P}nvSpPr/{P}cNvPr")
    return "" if node is None else node.get("name", "")
