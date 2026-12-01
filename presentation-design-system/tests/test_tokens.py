"""Token loading and the Corporate Minimal validation rules."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from design_system.colors import contrast_ratio
from design_system.errors import ValidationError
from design_system.loader import load_design_system
from design_system.validator import validate_design_system

CONFIG = Path(__file__).resolve().parents[1] / "config"


def _copy_config(tmp_path: Path) -> Path:
    destination = tmp_path / "config"
    shutil.copytree(CONFIG, destination)
    return destination


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise AssertionError(f"Did not find {old!r} in {path.name}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_real_tokens_validate() -> None:
    system = load_design_system(CONFIG)
    validate_design_system(system)
    assert system.tokens.identity_name == "Corporate Minimal — Navy & Gold"
    assert system.tokens.aspect_ratio == "16:9"
    assert system.tokens.theme_colors["accent1"] == "#17324D"
    assert system.tokens.theme_colors["accent2"] == "#D7A85B"
    assert system.tokens.tokens["navy"] == "#17324D"
    assert system.tokens.tokens["muted_gold"] == "#D7A85B"
    assert system.typography.fonts["heading_en"].family == "Aptos Display"
    assert system.typography.fonts["body_en"].family == "Aptos"
    assert system.typography.fonts["chinese"].family == "Microsoft JhengHei"
    assert system.system.raw["powerpoint"]["potx"] is False
    assert system.system.raw["powerpoint"]["library"] == "python-pptx"


def test_gold_on_white_is_below_body_contrast() -> None:
    ratio = contrast_ratio("#D7A85B", "#FFFFFF")
    assert ratio == pytest.approx(2.18, abs=0.02)
    assert ratio < 4.5
    assert contrast_ratio("#D7A85B", "#17324D") >= 4.5
    assert contrast_ratio("#161B22", "#FFFFFF") >= 4.5


def test_body_text_cannot_be_gold_on_white(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(
        config / "design_tokens.yaml",
        "  body:\n    foreground: near_black\n    background: light1",
        "  body:\n    foreground: muted_gold\n    background: light1",
    )
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("gold" in error.lower() for error in caught.value.errors)


def test_missing_theme_color_fails(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(config / "design_tokens.yaml", '  accent2: "#D7A85B"\n', "")
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("accent2" in error for error in caught.value.errors)


def test_bad_hex_fails(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(config / "design_tokens.yaml", 'accent1: "#17324D"', 'accent1: "navy"')
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("accent1" in error for error in caught.value.errors)


def test_design_font_name_is_locked(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(config / "typography.yaml", 'family: "Aptos Display"', 'family: "Calibri Light"')
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("Aptos Display" in error for error in caught.value.errors)


def test_size_range_is_locked(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(config / "typography.yaml", "    min: 34\n    max: 38", "    min: 40\n    max: 48")
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("cover_title" in error for error in caught.value.errors)


def test_macos_and_windows_fallbacks_are_defined() -> None:
    system = load_design_system(CONFIG)
    validate_design_system(system)
    for spec in system.typography.fonts.values():
        assert spec.fallbacks["darwin"]
        assert spec.fallbacks["win32"]
        assert spec.family not in spec.fallbacks["darwin"]
        assert spec.family not in spec.fallbacks["win32"]


def test_absolute_template_path_fails(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(
        config / "system_config.yaml",
        "template: templates/corporate-minimal.pptx",
        "template: /tmp/corporate-minimal.pptx",
    )
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("template" in error for error in caught.value.errors)


def test_potx_claim_fails(tmp_path: Path) -> None:
    config = _copy_config(tmp_path)
    _replace(config / "system_config.yaml", "potx: false", "potx: true")
    system = load_design_system(config)
    with pytest.raises(ValidationError) as caught:
        validate_design_system(system)
    assert any("POTX" in error for error in caught.value.errors)
