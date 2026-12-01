"""Fill the Corporate Minimal layouts from a deck spec.

This module opens the committed template with python-pptx and writes text
into the existing placeholders. It does not repair the theme file and it
does not build slides as Office XML.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import yaml
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER

from core.paths import project_root
from design_system.errors import DesignSystemError, ValidationError
from design_system.loader import DesignSystem, load_design_system
from design_system.validator import validate_design_system

ALLOWED_LAYOUTS = ("01 Cover", "02 Section Divider", "03 Standard Content")

# Indexes read from templates/corporate-minimal.pptx. Every layout uses them.
PLACEHOLDER_INDEX = {
    "title": 0,
    "subtitle": 1,
    "body": 2,
    "footer": 3,
}
PLACEHOLDER_TYPE = {
    "title": PP_PLACEHOLDER.TITLE,
    "subtitle": PP_PLACEHOLDER.SUBTITLE,
    "body": PP_PLACEHOLDER.BODY,
    "footer": PP_PLACEHOLDER.FOOTER,
}
REQUIRED_SLIDE_FIELDS = ("layout", "title", "body", "footer")
SLIDE_FIELDS = REQUIRED_SLIDE_FIELDS + ("subtitle", "table")
TABLE_KINDS = ("comparison", "metric_list")
STANDARD_LAYOUT = "03 Standard Content"
# Inches kept at the top of the body box so the short sentence stays readable.
BODY_TEXT_BAND_IN = 0.9


def load_deck_spec(path: Path) -> dict[str, Any]:
    """Read a deck YAML file. Validation is a separate step."""

    if not path.is_file():
        raise DesignSystemError(f"Missing deck spec: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise DesignSystemError(f"Could not parse {path.name}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise DesignSystemError(f"{path.name} must be a YAML mapping.")
    return loaded


def validate_deck(spec: dict[str, Any], system: DesignSystem | None = None) -> None:
    """Check the deck spec and the Phase 1 design system it depends on."""

    if system is None:
        system = load_design_system()
    validate_design_system(system)
    errors = _deck_errors(spec, system)
    if errors:
        raise ValidationError(errors)


def generate_deck(spec_path: Path, output_path: Path | None = None) -> Path:
    """Build a deck from *spec_path* and return the saved file."""

    spec = load_deck_spec(spec_path)
    system = load_design_system()
    validate_deck(spec, system)
    template = _template_path(system)
    destination = output_path if output_path is not None else _default_output(spec_path)
    if destination.resolve() == template.resolve():
        raise ValidationError(["Refusing to overwrite the theme template."])
    destination.parent.mkdir(parents=True, exist_ok=True)
    _write_presentation(template, destination, spec["slides"])
    return destination


def _deck_errors(spec: dict[str, Any], system: DesignSystem) -> list[str]:
    errors: list[str] = []
    metadata = spec.get("metadata")
    if not isinstance(metadata, dict):
        errors.append("metadata must be a mapping with title and theme.")
        theme = None
    else:
        extra = sorted(set(metadata) - {"title", "theme"})
        for key in extra:
            errors.append(f"metadata.{key} is not part of the deck schema.")
        title = metadata.get("title")
        theme = metadata.get("theme")
        if not isinstance(title, str) or title.strip() == "":
            errors.append("metadata.title must be a non-empty string.")
        if not isinstance(theme, str) or theme.strip() == "":
            errors.append("metadata.theme must be a non-empty string.")
        else:
            expected = _theme_id(system)
            if theme != expected:
                errors.append(f"metadata.theme {theme!r} does not match the template {expected!r}.")
    slides = spec.get("slides")
    if not isinstance(slides, list) or not slides:
        errors.append("slides must be a non-empty list in presentation order.")
        return errors
    for number, slide in enumerate(slides, start=1):
        errors.extend(_slide_errors(number, slide))
    return errors


def _slide_errors(number: int, slide: object) -> list[str]:
    label = f"slide {number}"
    if not isinstance(slide, dict):
        return [f"{label} must be a mapping."]
    errors: list[str] = []
    extra = sorted(set(slide) - set(SLIDE_FIELDS))
    for key in extra:
        errors.append(f"{label} field {key!r} is not part of the deck schema.")
    for key in REQUIRED_SLIDE_FIELDS:
        if key not in slide:
            errors.append(f"{label} is missing {key}.")
    layout = slide.get("layout")
    if isinstance(layout, str) and layout not in ALLOWED_LAYOUTS:
        allowed = ", ".join(ALLOWED_LAYOUTS)
        errors.append(f"{label} layout {layout!r} is not one of {allowed}.")
    elif "layout" in slide and not isinstance(layout, str):
        errors.append(f"{label} layout must be a string.")
    for key in ("title", "body", "footer"):
        value = slide.get(key)
        if key in slide and not isinstance(value, str):
            errors.append(f"{label} {key} must be a string.")
    if "title" in slide and isinstance(slide.get("title"), str) and slide["title"].strip() == "":
        errors.append(f"{label} title must be a non-empty string.")
    if "subtitle" in slide and not isinstance(slide.get("subtitle"), str):
        errors.append(f"{label} subtitle must be a string when it is present.")
    errors.extend(_table_errors(label, slide))
    return errors


def _table_errors(label: str, slide: dict[str, Any]) -> list[str]:
    if "table" not in slide:
        return []
    table = slide.get("table")
    if not isinstance(table, dict):
        return [f"{label} table must be a mapping."]
    errors: list[str] = []
    if slide.get("layout") != STANDARD_LAYOUT:
        errors.append(f"{label} table is only allowed on {STANDARD_LAYOUT}.")
    kind = table.get("kind")
    if kind not in TABLE_KINDS:
        errors.append(f"{label} table kind must be comparison or metric_list.")
    headers = table.get("headers")
    rows = table.get("rows")
    if not isinstance(headers, list) or not headers or not all(isinstance(cell, str) and cell.strip() for cell in headers):
        errors.append(f"{label} table headers must be a non-empty list of strings.")
        return errors
    if not isinstance(rows, list) or not rows:
        errors.append(f"{label} table rows must be a non-empty list.")
        return errors
    width = len(headers)
    for row in rows:
        if not isinstance(row, list) or len(row) != width or not all(isinstance(cell, str) for cell in row):
            errors.append(f"{label} table rows must each have {width} strings.")
            break
    return errors


def _theme_id(system: DesignSystem) -> str:
    template = system.system.raw.get("powerpoint", {}).get("template")
    if not isinstance(template, str):
        raise ValidationError(["powerpoint.template is missing from system config."])
    return Path(template).name.removesuffix(".pptx")


def _template_path(system: DesignSystem) -> Path:
    relative = system.system.raw["powerpoint"]["template"]
    path = project_root() / relative
    if not path.is_file():
        raise DesignSystemError(f"Missing theme template: {path}")
    return path


def _default_output(spec_path: Path) -> Path:
    return project_root() / "output" / f"{spec_path.stem}.pptx"


def _write_presentation(template: Path, destination: Path, slides: list[dict[str, Any]]) -> None:
    presentation = Presentation(str(template))
    layouts = _layout_map(presentation)
    starter = presentation.slides._sldIdLst[0]
    table_region = _standard_table_region()
    for slide_spec in slides:
        layout = layouts[slide_spec["layout"]]
        slide = presentation.slides.add_slide(layout)
        _fill_slide(slide, slide_spec)
        _add_table(slide, slide_spec, table_region)
    _drop_starter_slide(presentation, starter)
    presentation.save(str(destination))
    _assert_saved_package(destination)


def _layout_map(presentation: Presentation) -> dict[str, Any]:
    names = tuple(layout.name for layout in presentation.slide_layouts)
    if names != ALLOWED_LAYOUTS:
        raise ValidationError([f"Template layouts are {list(names)}; expected {list(ALLOWED_LAYOUTS)}."])
    return {layout.name: layout for layout in presentation.slide_layouts}


def _fill_slide(slide: Any, slide_spec: dict[str, Any]) -> None:
    for field, index in PLACEHOLDER_INDEX.items():
        if field == "subtitle" and "subtitle" not in slide_spec:
            continue
        value = slide_spec.get(field, "")
        if not isinstance(value, str):
            continue
        placeholder = _placeholder(slide, field, index)
        kind = placeholder.placeholder_format.type
        if kind != PLACEHOLDER_TYPE[field]:
            raise ValidationError(
                [f"Placeholder {index} is {kind}, not {PLACEHOLDER_TYPE[field]} for {field}."]
            )
        placeholder.text = value


def _add_table(slide: Any, slide_spec: dict[str, Any], region: tuple[int, int, int, int] | None) -> None:
    """Add one editable table in the body area, or skip it if it would cover the title."""

    table_spec = slide_spec.get("table")
    if not isinstance(table_spec, dict) or slide_spec.get("layout") != STANDARD_LAYOUT:
        return
    if region is None:
        return
    left, top, width, height = region
    title = slide.placeholders[PLACEHOLDER_INDEX["title"]]
    title_bottom = int(title.top) + int(title.height)
    if top < title_bottom:
        return
    headers = table_spec["headers"]
    values = [headers, *table_spec["rows"]]
    frame = slide.shapes.add_table(len(values), len(headers), left, top, width, height)
    for row_index, row in enumerate(values):
        for column_index, cell in enumerate(row):
            frame.table.cell(row_index, column_index).text = cell


def _standard_table_region() -> tuple[int, int, int, int] | None:
    path = project_root() / "config" / "layout_rules.yaml"
    rules = yaml.safe_load(path.read_text(encoding="utf-8"))
    layout = next(item for item in rules["layouts"] if item["name"] == STANDARD_LAYOUT)
    boxes = {item["name"]: item for item in layout["placeholders"]}
    title = boxes["title"]
    body = boxes["body"]
    top_in = float(body["y_in"]) + BODY_TEXT_BAND_IN
    height_in = float(body["height_in"]) - BODY_TEXT_BAND_IN
    title_bottom = float(title["y_in"]) + float(title["height_in"])
    if top_in < title_bottom or height_in < 1.0:
        return None
    return (
        _emu(body["x_in"]),
        _emu(top_in),
        _emu(body["width_in"]),
        _emu(height_in),
    )


def _emu(inches: float) -> int:
    return int(round(float(inches) * 914400))


def _placeholder(slide: Any, field: str, index: int) -> Any:
    try:
        return slide.placeholders[index]
    except KeyError:
        pass
    if field != "footer":
        raise ValidationError([f"The {slide.slide_layout.name} layout has no {field} placeholder."])
    # python-pptx does not copy footer placeholders onto a new slide.
    # Clone the layout's own footer so the text stays in that placeholder.
    source = None
    for candidate in slide.slide_layout.placeholders:
        if candidate.placeholder_format.idx == index:
            source = candidate
            break
    if source is None:
        raise ValidationError([f"The {slide.slide_layout.name} layout has no footer placeholder."])
    slide.shapes.clone_placeholder(source)
    return slide.placeholders[index]


def _drop_starter_slide(presentation: Presentation, starter: Any) -> None:
    """Remove the empty slide that ships inside the theme file.

    python-pptx has no public delete method. The generated slides were added
    with add_slide; this only drops the original relationship.
    """

    relationship_id = starter.get(
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    )
    presentation.part.drop_rel(relationship_id)
    presentation.slides._sldIdLst.remove(starter)


def _assert_saved_package(path: Path) -> None:
    if not path.is_file():
        raise DesignSystemError(f"Generated deck was not written: {path}")
    with zipfile.ZipFile(path) as package:
        broken = package.testzip()
    if broken is not None:
        raise DesignSystemError(f"Generated deck has a broken zip entry: {broken}")
