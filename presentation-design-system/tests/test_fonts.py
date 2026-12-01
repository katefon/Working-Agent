"""Font availability is reported. A missing design font is not an error."""

from __future__ import annotations

import struct
from pathlib import Path

from design_system.fonts import (
    check_design_fonts,
    families_in_font_file,
    font_directories,
    format_font_report,
    installed_font_families,
    platform_key,
)
from design_system.loader import load_design_system

CONFIG = Path(__file__).resolve().parents[1] / "config"


def test_platform_keys() -> None:
    assert platform_key("darwin") == "darwin"
    assert platform_key("win32") == "win32"
    assert platform_key("linux") == "linux"


def test_aptos_does_not_satisfy_aptos_display() -> None:
    system = load_design_system(CONFIG)
    report = check_design_fonts(
        system.typography,
        installed={"Aptos", "Microsoft JhengHei UI"},
        platform="win32",
    )
    by_role = {item.role: item for item in report.fonts}
    assert by_role["body_en"].installed is True
    assert by_role["heading_en"].installed is False
    assert by_role["heading_en"].family == "Aptos Display"
    assert by_role["chinese"].installed is False
    assert by_role["chinese"].family == "Microsoft JhengHei"
    assert "Calibri Light" in by_role["heading_en"].fallbacks
    assert "PMingLiU" in by_role["chinese"].fallbacks


def test_macos_fallbacks_are_used_only_as_preview() -> None:
    system = load_design_system(CONFIG)
    report = check_design_fonts(
        system.typography,
        installed={"Avenir Next", "PingFang TC"},
        platform="darwin",
    )
    by_role = {item.role: item for item in report.fonts}
    assert by_role["heading_en"].preview_family == "Avenir Next"
    assert by_role["heading_en"].family == "Aptos Display"
    assert by_role["chinese"].preview_family == "PingFang TC"
    text = format_font_report(report)
    assert "MISSING" in text
    assert "Aptos Display" in text
    assert "design file still names the missing font" in text


def test_installed_design_fonts_need_no_preview_substitute() -> None:
    system = load_design_system(CONFIG)
    report = check_design_fonts(
        system.typography,
        installed={"Aptos Display", "Aptos", "Microsoft JhengHei"},
        platform="darwin",
    )
    assert report.missing_families == ()
    assert all(item.preview_family == item.family for item in report.fonts)


def test_name_table_reader_finds_family(tmp_path: Path) -> None:
    path = tmp_path / "Sample.ttf"
    path.write_bytes(_sfnt_with_family("Aptos Display"))
    assert "Aptos Display" in families_in_font_file(path)


def test_collection_reader_finds_family(tmp_path: Path) -> None:
    # Table offsets inside a collection are from the start of the file.
    font = _sfnt_with_family("Microsoft JhengHei", base=16)
    header = b"ttcf" + struct.pack(">I", 0x00010000) + struct.pack(">I", 1) + struct.pack(">I", 16)
    path = tmp_path / "Sample.ttc"
    path.write_bytes(header + font)
    assert "Microsoft JhengHei" in families_in_font_file(path)


def test_directory_scan_is_used_when_families_are_read_from_files(tmp_path: Path) -> None:
    path = tmp_path / "Aptos.ttf"
    path.write_bytes(_sfnt_with_family("Aptos"))
    from design_system.fonts import _families_from_directories

    found = _families_from_directories((tmp_path,))
    assert "Aptos" in found


def test_live_detector_returns_a_set_without_raising() -> None:
    found = installed_font_families()
    assert isinstance(found, set)


def test_font_directories_follow_the_os_family() -> None:
    mac = font_directories("darwin")
    windows = font_directories("win32")
    linux = font_directories("linux")
    assert any(str(path).endswith("Library/Fonts") for path in mac)
    assert any(path.name == "Fonts" for path in windows)
    assert any(str(path).endswith("share/fonts") for path in linux)


def _sfnt_with_family(family: str, base: int = 0) -> bytes:
    encoded = family.encode("utf-16-be")
    record = struct.pack(">HHHHHH", 3, 1, 0x0409, 1, len(encoded), 0)
    string_offset = 6 + 12
    name_table = struct.pack(">HHH", 0, 1, string_offset) + record + encoded
    table_record = b"name" + struct.pack(">III", 0, base + 12 + 16, len(name_table))
    offset_table = struct.pack(">IHHHH", 0x00010000, 1, 16, 0, 0)
    return offset_table + table_record + name_table
