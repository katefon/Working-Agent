"""Deck spec validation and generation through python-pptx placeholders."""

from __future__ import annotations

import os
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
import yaml
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER

from design_system.errors import ValidationError
from powerpoint.writer import (
    ALLOWED_LAYOUTS,
    generate_deck,
    load_deck_spec,
    validate_deck,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "corporate-minimal-briefing.yaml"
TEMPLATE = ROOT / "templates" / "corporate-minimal.pptx"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
FIELD_INDEX = {"title": 0, "subtitle": 1, "body": 2, "footer": 3}
FIELD_TYPE = {
    "title": PP_PLACEHOLDER.TITLE,
    "subtitle": PP_PLACEHOLDER.SUBTITLE,
    "body": PP_PLACEHOLDER.BODY,
    "footer": PP_PLACEHOLDER.FOOTER,
}


def test_fixture_schema_has_cover_section_and_standard_slides() -> None:
    spec = load_deck_spec(FIXTURE)
    validate_deck(spec)
    assert spec["metadata"]["theme"] == "corporate-minimal"
    assert spec["metadata"]["title"] == "季度簡報 Quarterly briefing"
    layouts = [slide["layout"] for slide in spec["slides"]]
    assert layouts[0] == "01 Cover"
    assert layouts[1] == "02 Section Divider"
    assert layouts[2:] == ["03 Standard Content", "03 Standard Content", "03 Standard Content"]
    assert layouts == [slide["layout"] for slide in spec["slides"]]
    combined = "\n".join(
        slide["title"] + slide.get("subtitle", "") + slide["body"] + slide["footer"] for slide in spec["slides"]
    )
    assert "Quarterly briefing" in combined
    assert "季度簡報" in combined
    for slide in spec["slides"]:
        assert set(slide) <= {"layout", "title", "subtitle", "body", "footer"}
        assert slide["layout"] in ALLOWED_LAYOUTS


def test_missing_required_field_is_rejected() -> None:
    spec = load_deck_spec(FIXTURE)
    del spec["slides"][2]["body"]
    with pytest.raises(ValidationError) as caught:
        validate_deck(spec)
    assert any("missing body" in error for error in caught.value.errors)


def test_unknown_layout_id_is_rejected() -> None:
    spec = load_deck_spec(FIXTURE)
    spec["slides"][0]["layout"] = "04 Blank"
    with pytest.raises(ValidationError) as caught:
        validate_deck(spec)
    assert any("04 Blank" in error for error in caught.value.errors)


def test_generate_fills_placeholders_in_spec_order(tmp_path: Path) -> None:
    spec = load_deck_spec(FIXTURE)
    before = TEMPLATE.read_bytes()
    destination = tmp_path / "briefing.pptx"
    written = generate_deck(FIXTURE, destination)
    assert written == destination
    assert destination.is_file()
    assert TEMPLATE.read_bytes() == before
    presentation = Presentation(str(destination))
    assert len(presentation.slides) == len(spec["slides"])
    assert [slide.slide_layout.name for slide in presentation.slides] == [
        slide["layout"] for slide in spec["slides"]
    ]
    assert [layout.name for layout in presentation.slide_layouts] == list(ALLOWED_LAYOUTS)
    assert presentation.slide_width == 12_192_000
    assert presentation.slide_height == 6_858_000
    for slide, expected in zip(presentation.slides, spec["slides"], strict=True):
        for field, index in FIELD_INDEX.items():
            placeholder = slide.placeholders[index]
            assert placeholder.has_text_frame
            assert placeholder.placeholder_format.type == FIELD_TYPE[field]
            assert placeholder.text == expected[field]
            assert placeholder.text_frame.paragraphs[0].runs
    _assert_theme_matches_template(destination)


def test_generated_text_stays_editable_and_does_not_override_theme_fonts(tmp_path: Path) -> None:
    destination = tmp_path / "editable.pptx"
    generate_deck(FIXTURE, destination)
    presentation = Presentation(str(destination))
    for slide in presentation.slides:
        text_shapes = [shape for shape in slide.shapes if shape.has_text_frame]
        assert text_shapes
        for shape in text_shapes:
            assert shape.shape_type is not None
            assert not _is_picture(shape)
        for run in slide.placeholders[0].text_frame.paragraphs[0].runs:
            assert run.font.name is None
    with zipfile.ZipFile(destination) as package:
        for name in package.namelist():
            if name.startswith("ppt/slides/slide") and name.endswith(".xml"):
                xml = package.read(name).decode("utf-8")
                assert "a:blip" not in xml
                assert 'typeface="Aptos' not in xml
                assert "新細明體" not in xml


def test_cli_writes_the_default_output() -> None:
    destination = ROOT / "output" / "corporate-minimal-briefing.pptx"
    if destination.exists():
        destination.unlink()
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    completed = subprocess.run(
        [sys.executable, "-m", "powerpoint", "generate", "--spec", str(FIXTURE)],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert destination.is_file()
    assert str(destination) in completed.stdout
    spec = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
    presentation = Presentation(str(destination))
    assert len(presentation.slides) == len(spec["slides"])
    assert presentation.slides[0].placeholders[0].text == "季度簡報"


def test_writer_does_not_import_the_theme_repair_tool() -> None:
    source = (ROOT / "src" / "powerpoint" / "writer.py").read_text(encoding="utf-8")
    assert "base_template" not in source
    main = (ROOT / "src" / "powerpoint" / "__main__.py").read_text(encoding="utf-8")
    assert "base_template" not in main


def _assert_theme_matches_template(generated: Path) -> None:
    with zipfile.ZipFile(TEMPLATE) as original, zipfile.ZipFile(generated) as deck:
        assert deck.read("ppt/theme/theme1.xml") == original.read("ppt/theme/theme1.xml")
        assert _xml_body(deck.read("ppt/slideMasters/slideMaster1.xml")) == _xml_body(
            original.read("ppt/slideMasters/slideMaster1.xml")
        )
        for number in (1, 2, 3):
            name = f"ppt/slideLayouts/slideLayout{number}.xml"
            assert _xml_body(deck.read(name)) == _xml_body(original.read(name))
        generated_size = ET.fromstring(deck.read("ppt/presentation.xml")).find(f"{P}sldSz")
        original_size = ET.fromstring(original.read("ppt/presentation.xml")).find(f"{P}sldSz")
        assert generated_size is not None and original_size is not None
        assert generated_size.get("cx") == original_size.get("cx") == "12192000"
        assert generated_size.get("cy") == original_size.get("cy") == "6858000"


def _xml_body(data: bytes) -> str:
    text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    marker = "?>"
    start = text.find(marker)
    body = text[start + len(marker):] if start >= 0 else text
    return body.lstrip("\n")


def _is_picture(shape: object) -> bool:
    element = getattr(shape, "_element", None)
    if element is None:
        return False
    return element.find(f".//{A}blip") is not None
