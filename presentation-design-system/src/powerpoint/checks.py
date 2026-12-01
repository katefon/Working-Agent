"""Deck checks that run before the writer.

Required fields, layout ids, and the theme id come from the existing deck
validator. Font and color names are compared with the design tokens.
Text length uses a character budget from each placeholder box. That budget
is not a visual overflow test.

A failing spec is trimmed or split once, then checked one more time.
"""

from __future__ import annotations

import copy
from typing import Any

import yaml

from core.paths import project_root
from design_system.errors import DesignSystemError, ValidationError
from design_system.loader import DesignSystem, load_design_system
from powerpoint.writer import validate_deck

_TEXT_FIELDS = ("title", "subtitle", "body", "footer")


def load_layout_rules() -> dict[str, Any]:
    path = project_root() / "config" / "layout_rules.yaml"
    if not path.is_file():
        raise DesignSystemError(f"Missing layout rules: {path}")
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise DesignSystemError("layout_rules.yaml must be a mapping.")
    return loaded


def check_deck(
    spec: dict[str, Any],
    system: DesignSystem | None = None,
    rules: dict[str, Any] | None = None,
) -> list[str]:
    """Return every problem. An empty list means the spec can be written."""

    if system is None:
        system = load_design_system()
    if rules is None:
        rules = load_layout_rules()
    errors: list[str] = []
    try:
        validate_deck(spec, system)
    except ValidationError as exc:
        errors.extend(exc.errors)
    errors.extend(_token_errors(system, rules))
    errors.extend(_overflow_errors(spec, rules))
    return errors


def prepare_deck(spec: dict[str, Any]) -> dict[str, Any]:
    """Return a spec that passes. Repair text at most once, then recheck once."""

    system = load_design_system()
    rules = load_layout_rules()
    if not check_deck(spec, system, rules):
        return spec
    repaired = repair_deck(spec, rules)
    remaining = check_deck(repaired, system, rules)
    if remaining:
        raise ValidationError(remaining)
    return repaired


def repair_deck(spec: dict[str, Any], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    """Trim short fields and split one overflowing standard-content body."""

    if rules is None:
        rules = load_layout_rules()
    repaired = copy.deepcopy(spec)
    slides = repaired.get("slides")
    if not isinstance(slides, list):
        return repaired
    built: list[Any] = []
    for slide in slides:
        built.extend(_split_standard_body(slide, rules))
    for slide in built:
        _trim_slide(slide, rules)
    repaired["slides"] = built
    return repaired


def field_capacity(rules: dict[str, Any], layout_name: str, field: str) -> int | None:
    placeholder = _placeholder(rules, layout_name, field)
    if placeholder is None:
        return None
    width = placeholder.get("width_in")
    height = placeholder.get("height_in")
    size = placeholder.get("size_pt")
    if not all(isinstance(value, (int, float)) for value in (width, height, size)):
        return None
    if size <= 0:
        return None
    columns = max(1, int(float(width) * 72 / (float(size) * 0.5)))
    lines = max(1, int(float(height) * 72 / (float(size) * 1.2)))
    return columns * lines


def _token_errors(system: DesignSystem, rules: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    fonts = rules.get("theme_fonts")
    if not isinstance(fonts, dict):
        return ["layout_rules.yaml is missing theme_fonts."]
    expected = {
        "heading_latin": system.typography.fonts["heading_en"].family,
        "body_latin": system.typography.fonts["body_en"].family,
        "east_asian": system.typography.fonts["chinese"].family,
        "hant": system.typography.fonts["chinese"].family,
    }
    for key, family in expected.items():
        if fonts.get(key) != family:
            errors.append(f"theme font {key} is {fonts.get(key)!r}; the tokens say {family}.")
    colors = system.tokens.theme_colors
    for layout in _layout_list(rules):
        for placeholder in layout.get("placeholders", []):
            if not isinstance(placeholder, dict):
                continue
            token_name = placeholder.get("color_token")
            color = placeholder.get("color")
            label = f"{layout.get('name')} {placeholder.get('name')}"
            if not isinstance(token_name, str) or token_name not in colors:
                errors.append(f"{label} color token is not in the theme.")
            elif not isinstance(color, str) or color.upper() != colors[token_name].upper():
                errors.append(f"{label} color does not match token {token_name}.")
            family = placeholder.get("font_family")
            allowed = {fonts.get("heading_latin"), fonts.get("body_latin")}
            if family not in allowed:
                errors.append(f"{label} font {family!r} is not a theme Latin face.")
    return errors


def _overflow_errors(spec: dict[str, Any], rules: dict[str, Any]) -> list[str]:
    slides = spec.get("slides")
    if not isinstance(slides, list):
        return []
    errors: list[str] = []
    for number, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            continue
        layout = slide.get("layout")
        if not isinstance(layout, str):
            continue
        for field in _TEXT_FIELDS:
            value = slide.get(field)
            if not isinstance(value, str):
                continue
            capacity = field_capacity(rules, layout, field)
            if capacity is None:
                continue
            if len(value) > capacity:
                errors.append(
                    f"slide {number} {field} has {len(value)} characters; the {layout} box allows about {capacity}."
                )
    return errors


def _split_standard_body(slide: Any, rules: dict[str, Any]) -> list[Any]:
    if not isinstance(slide, dict):
        return [slide]
    layout = slide.get("layout")
    body = slide.get("body")
    capacity = field_capacity(rules, layout, "body") if isinstance(layout, str) else None
    if layout != "03 Standard Content" or not isinstance(body, str) or capacity is None or len(body) <= capacity:
        return [copy.deepcopy(slide)]
    head, tail = _split_text(body, capacity)
    first = copy.deepcopy(slide)
    first["body"] = head
    follow = copy.deepcopy(slide)
    title = slide.get("title")
    follow["title"] = f"{title} (continued)" if isinstance(title, str) and title.strip() else "Continued"
    follow["body"] = tail
    follow.pop("table", None)
    return [first, follow]


def _trim_slide(slide: Any, rules: dict[str, Any]) -> None:
    if not isinstance(slide, dict):
        return
    layout = slide.get("layout")
    if not isinstance(layout, str):
        return
    for field in _TEXT_FIELDS:
        value = slide.get(field)
        capacity = field_capacity(rules, layout, field)
        if isinstance(value, str) and capacity is not None and len(value) > capacity:
            slide[field] = _trim(value, capacity)


def _split_text(text: str, capacity: int) -> tuple[str, str]:
    if capacity < 1:
        return "", text
    head = text[:capacity]
    if " " in head:
        head = head.rsplit(" ", 1)[0]
    head = head.rstrip()
    tail = text[len(head):].lstrip()
    return head, tail


def _trim(text: str, capacity: int) -> str:
    if len(text) <= capacity:
        return text
    if capacity <= 1:
        return text[:capacity]
    cut = text[: capacity - 1].rstrip()
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip() + "…"


def _placeholder(rules: dict[str, Any], layout_name: str, field: str) -> dict[str, Any] | None:
    for layout in _layout_list(rules):
        if layout.get("name") != layout_name:
            continue
        for placeholder in layout.get("placeholders", []):
            if isinstance(placeholder, dict) and placeholder.get("name") == field:
                return placeholder
    return None


def _layout_list(rules: dict[str, Any]) -> list[dict[str, Any]]:
    layouts = rules.get("layouts")
    if not isinstance(layouts, list):
        return []
    return [layout for layout in layouts if isinstance(layout, dict)]

