"""Report whether the design fonts are installed. Never assumes they are.

Fallbacks are names for a local preview. They do not replace Aptos Display,
Aptos, or Microsoft JhengHei in the design tokens.
"""

from __future__ import annotations

import os
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from design_system.loader import Typography

DESIGN_FONT_ORDER = ("heading_en", "body_en", "chinese")
PLATFORM_KEYS = ("darwin", "win32", "linux")


@dataclass(frozen=True)
class FontStatus:
    role: str
    family: str
    installed: bool
    fallbacks: tuple[str, ...]
    installed_fallbacks: tuple[str, ...]
    preview_family: str | None

    @property
    def missing(self) -> bool:
        return not self.installed


@dataclass(frozen=True)
class FontReport:
    platform: str
    fonts: tuple[FontStatus, ...]

    @property
    def missing_families(self) -> tuple[str, ...]:
        return tuple(item.family for item in self.fonts if item.missing)


def platform_key(platform: str | None = None) -> str:
    """Map ``sys.platform`` to the fallback key used in typography.yaml."""
    system = platform if platform is not None else sys.platform
    if system.startswith("darwin"):
        return "darwin"
    if system.startswith("win"):
        return "win32"
    return "linux"


def check_design_fonts(
    typography: Typography,
    *,
    installed: set[str] | None = None,
    platform: str | None = None,
) -> FontReport:
    """Compare design families with the fonts installed on this machine.

    Pass *installed* in tests. When it is omitted, families are detected
    from fontconfig or from font files. A missing design font is reported.
    It is not an error.
    """
    system = platform_key(platform)
    found = installed if installed is not None else installed_font_families()
    found_folded = {_fold(name) for name in found}
    statuses: list[FontStatus] = []
    for role in DESIGN_FONT_ORDER:
        spec = typography.fonts[role]
        fallbacks = spec.fallbacks.get(system, ())
        installed_fallbacks = tuple(name for name in fallbacks if _fold(name) in found_folded)
        design_installed = _fold(spec.family) in found_folded
        if design_installed:
            preview = spec.family
        elif installed_fallbacks:
            preview = installed_fallbacks[0]
        else:
            preview = None
        statuses.append(
            FontStatus(
                role=role,
                family=spec.family,
                installed=design_installed,
                fallbacks=fallbacks,
                installed_fallbacks=installed_fallbacks,
                preview_family=preview,
            )
        )
    return FontReport(platform=system, fonts=tuple(statuses))


def format_font_report(report: FontReport) -> str:
    """Return a short plain-text report for the setup script."""
    lines = [f"Fonts on this OS ({report.platform}):"]
    for item in report.fonts:
        state = "installed" if item.installed else "MISSING"
        lines.append(f"  {item.family}: {state}")
        if item.fallbacks:
            rendered = ", ".join(item.fallbacks)
            lines.append(f"    fallbacks: {rendered}")
        if item.installed_fallbacks:
            lines.append(f"    installed fallbacks: {', '.join(item.installed_fallbacks)}")
        else:
            lines.append("    installed fallbacks: none")
        if item.preview_family and not item.installed:
            lines.append(f"    local preview may use: {item.preview_family}")
            lines.append("    the design file still names the missing font")
    if report.missing_families:
        lines.append(
            "Missing design fonts do not block Phase 1. PowerPoint substitutes when a deck is opened."
        )
    else:
        lines.append("All design fonts were found on this machine.")
    return "\n".join(lines)


def installed_font_families() -> set[str]:
    """Return font family names visible on this machine. May be empty."""
    from_fontconfig = _families_from_fontconfig()
    if from_fontconfig:
        return from_fontconfig
    return _families_from_directories(font_directories())


def font_directories(platform: str | None = None) -> tuple[Path, ...]:
    """Return standard font directories for *platform*.

    User folders are derived from ``Path.home()`` at runtime. They are not
    written into the repository.
    """
    system = platform if platform is not None else sys.platform
    home = Path.home()
    if system.startswith("darwin"):
        return (
            Path("/System/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental"),
            Path("/Library/Fonts"),
            Path("/Network/Library/Fonts"),
            home / "Library" / "Fonts",
        )
    if system.startswith("win"):
        windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
        return (
            windows / "Fonts",
            home / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts",
        )
    return (
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        home / ".local" / "share" / "fonts",
    )


def families_in_font_file(path: Path) -> set[str]:
    """Read typographic and family names from a TTF, OTF, or TTC file."""
    try:
        data = path.read_bytes()
    except OSError:
        return set()
    names: set[str] = set()
    if data[:4] == b"ttcf":
        if len(data) < 12:
            return set()
        count = struct.unpack_from(">I", data, 8)[0]
        for index in range(count):
            start = 12 + index * 4
            if start + 4 > len(data):
                break
            offset = struct.unpack_from(">I", data, start)[0]
            names.update(_families_in_sfnt(data, offset))
        return names
    names.update(_families_in_sfnt(data, 0))
    return names


def _families_from_fontconfig() -> set[str]:
    try:
        completed = subprocess.run(
            ["fc-list", ":family"],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return set()
    if completed.returncode != 0:
        return set()
    names: set[str] = set()
    for line in completed.stdout.splitlines():
        # fc-list :family prints "Family" or "Family, Alternate".
        for part in line.split(","):
            family = part.strip()
            if family:
                names.add(family)
    return names


def _families_from_directories(directories: tuple[Path, ...]) -> set[str]:
    names: set[str] = set()
    for directory in directories:
        if not directory.is_dir():
            continue
        for path in directory.rglob("*"):
            if path.suffix.lower() not in {".ttf", ".otf", ".ttc", ".otc"}:
                continue
            names.update(families_in_font_file(path))
    return names


def _families_in_sfnt(data: bytes, offset: int) -> set[str]:
    if offset < 0 or offset + 12 > len(data):
        return set()
    num_tables = struct.unpack_from(">H", data, offset + 4)[0]
    name_offset = None
    name_length = 0
    for index in range(num_tables):
        record = offset + 12 + index * 16
        if record + 16 > len(data):
            return set()
        tag, _checksum, table_offset, length = struct.unpack_from(">4sIII", data, record)
        if tag == b"name":
            name_offset = table_offset
            name_length = length
            break
    if name_offset is None or name_offset + name_length > len(data):
        return set()
    return _decode_name_table(data[name_offset : name_offset + name_length])


def _decode_name_table(table: bytes) -> set[str]:
    if len(table) < 6:
        return set()
    _format, count, string_offset = struct.unpack_from(">HHH", table, 0)
    names: set[str] = set()
    for index in range(count):
        record = 6 + index * 12
        if record + 12 > len(table):
            break
        platform, encoding, _language, name_id, length, value_offset = struct.unpack_from(
            ">HHHHHH", table, record
        )
        if name_id not in (1, 16):
            continue
        start = string_offset + value_offset
        end = start + length
        if end > len(table):
            continue
        raw = table[start:end]
        text = _decode_name(raw, platform, encoding)
        if text:
            names.add(text)
    return names


def _decode_name(raw: bytes, platform: int, encoding: int) -> str | None:
    if platform == 3 or (platform == 0):
        try:
            return raw.decode("utf-16-be").strip("\x00").strip() or None
        except UnicodeDecodeError:
            return None
    if platform == 1 and encoding == 0:
        try:
            return raw.decode("mac-roman").strip() or None
        except UnicodeDecodeError:
            return None
    return None


def _fold(value: str) -> str:
    return " ".join(value.casefold().split())
