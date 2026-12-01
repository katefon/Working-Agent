"""Sample brief, text checks, and the generated insurance deck."""

from __future__ import annotations

import copy
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pptx import Presentation

from design_system.errors import DesignSystemError, ValidationError
from powerpoint.checks import check_deck, field_capacity, load_layout_rules, prepare_deck
from powerpoint.planner import (
    EXAMPLE_BRIEF,
    BRIEF_OUTPUT_NAME,
    generate_from_brief,
    plan_brief,
)
from powerpoint.writer import ALLOWED_LAYOUTS

ROOT = Path(__file__).resolve().parents[1]


def _has_picture(slide: object) -> bool:
    element = getattr(slide, "_element", None)
    if element is None:
        return False
    return element.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip") is not None


def test_sample_brief_plans_ten_english_slides() -> None:
    spec = plan_brief(EXAMPLE_BRIEF)
    assert spec["metadata"]["theme"] == "corporate-minimal"
    assert len(spec["slides"]) == 10
    assert spec["slides"][0]["layout"] == "01 Cover"
    layouts = [slide["layout"] for slide in spec["slides"]]
    assert set(layouts) <= set(ALLOWED_LAYOUTS)
    text = " ".join(slide["title"] + " " + slide["body"] for slide in spec["slides"])
    assert "insurance" in text.lower()
    assert "contact centre" in text.lower()
    assert check_deck(spec) == []


def test_sample_brief_does_not_need_a_repair() -> None:
    spec = plan_brief(EXAMPLE_BRIEF)
    prepared = prepare_deck(spec)
    assert len(prepared["slides"]) == 10
    assert [slide["body"] for slide in prepared["slides"]] == [slide["body"] for slide in spec["slides"]]


def test_a_long_standard_body_is_split_once_then_accepted() -> None:
    spec = plan_brief(EXAMPLE_BRIEF)
    rules = load_layout_rules()
    capacity = field_capacity(rules, "03 Standard Content", "body")
    assert capacity is not None
    spec["slides"][2]["body"] = "claim status " * (capacity // 2)
    assert check_deck(spec)
    prepared = prepare_deck(spec)
    assert len(prepared["slides"]) == 11
    assert prepared["slides"][3]["layout"] == "03 Standard Content"
    assert prepared["slides"][3]["title"].endswith("(continued)") or prepared["slides"][3]["title"] == "Continued"
    assert check_deck(prepared) == []
    assert len(prepared["slides"][2]["body"]) <= capacity
    assert len(prepared["slides"][3]["body"]) <= capacity


def test_a_bad_layout_is_not_replaced() -> None:
    spec = plan_brief(EXAMPLE_BRIEF)
    spec["slides"][4]["layout"] = "04 Chart"
    with pytest.raises(ValidationError) as caught:
        prepare_deck(spec)
    assert any("04 Chart" in error for error in caught.value.errors)


def test_a_model_setting_does_not_call_out(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODEL_API_KEY", "not-a-real-key")
    with pytest.raises(DesignSystemError, match="does not call a model"):
        plan_brief(EXAMPLE_BRIEF)
    source = (ROOT / "src" / "powerpoint" / "planner.py").read_text(encoding="utf-8")
    for blocked in ("import urllib", "import requests", "import http.client", "import socket"):
        assert blocked not in source
    assert "not-a-real-key" not in source


def test_generate_example_brief_opens_as_ten_editable_slides(tmp_path: Path) -> None:
    destination = tmp_path / "insurance.pptx"
    written = generate_from_brief(EXAMPLE_BRIEF, destination)
    assert written == destination
    presentation = Presentation(str(destination))
    assert len(presentation.slides) == 10
    assert presentation.slide_width == 12_192_000
    assert presentation.slide_height == 6_858_000
    names = [slide.slide_layout.name for slide in presentation.slides]
    assert set(names) <= set(ALLOWED_LAYOUTS)
    assert names[0] == "01 Cover"
    tables = []
    for number, slide in enumerate(presentation.slides, start=1):
        assert slide.placeholders[0].text.strip()
        assert slide.placeholders[2].text.strip()
        assert slide.placeholders[3].text.strip()
        found = [shape for shape in slide.shapes if getattr(shape, "has_table", False)]
        assert len(found) <= 1
        if slide.slide_layout.name != "03 Standard Content":
            assert found == []
        if found:
            table_shape = found[0]
            title = slide.placeholders[0]
            assert int(table_shape.top) >= int(title.top) + int(title.height)
            body = slide.placeholders[2]
            assert int(table_shape.top) >= int(body.top)
            assert int(table_shape.top) + int(table_shape.height) <= int(body.top) + int(body.height)
            assert table_shape.table.cell(0, 0).text.strip()
            tables.append((number, slide.placeholders[0].text, table_shape.table.cell(1, 0).text))
        assert _has_picture(slide) is False
    assert [title for _, title, _ in tables] == ["The calls that repeat", "Insurance scenarios"]
    assert tables[0][2] == "Open a claim"
    assert tables[1][2] == "Claim status"


def test_cli_brief_writes_the_gitignored_output() -> None:
    destination = ROOT / "output" / BRIEF_OUTPUT_NAME
    if destination.exists():
        destination.unlink()
    env = os.environ.copy()
    for name in ("MODEL_API_KEY", "MODEL_BASE_URL", "MODEL_NAME"):
        env.pop(name, None)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    completed = subprocess.run(
        [sys.executable, "-m", "powerpoint", "generate", "--brief", EXAMPLE_BRIEF],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert destination.is_file()
    presentation = Presentation(str(destination))
    assert len(presentation.slides) == 10
    assert presentation.slides[0].placeholders[0].text == "AI Contact Centre"


def test_cover_cannot_carry_a_table() -> None:
    spec = plan_brief(EXAMPLE_BRIEF)
    spec["slides"][0]["table"] = {
        "kind": "comparison",
        "headers": ["A", "B"],
        "rows": [["one", "two"]],
    }
    with pytest.raises(ValidationError) as caught:
        prepare_deck(spec)
    assert any("only allowed on 03 Standard Content" in error for error in caught.value.errors)


def test_prepare_does_not_loop_on_a_title_that_only_trims() -> None:
    spec = plan_brief(EXAMPLE_BRIEF)
    rules = load_layout_rules()
    capacity = field_capacity(rules, "03 Standard Content", "title")
    assert capacity is not None
    original = copy.deepcopy(spec)
    spec["slides"][2]["title"] = "Claims " * 40
    prepared = prepare_deck(spec)
    assert len(prepared["slides"]) == len(original["slides"])
    assert len(prepared["slides"][2]["title"]) <= capacity
    assert check_deck(prepared) == []
