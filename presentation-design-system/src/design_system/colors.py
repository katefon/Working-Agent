"""Hex colors and WCAG contrast. Used by the token validator."""

from __future__ import annotations

import re

_HEX = re.compile(r"^#?([0-9A-Fa-f]{6})$")


def normalize_hex(value: object) -> str | None:
    """Return ``#RRGGBB`` or ``None`` when *value* is not a 6-digit hex color."""
    if not isinstance(value, str):
        return None
    match = _HEX.match(value.strip())
    if match is None:
        return None
    return "#" + match.group(1).upper()


def _channel(value: float) -> float:
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    normalized = normalize_hex(hex_color)
    if normalized is None:
        raise ValueError(f"Invalid hex color: {hex_color!r}")
    red = int(normalized[1:3], 16) / 255
    green = int(normalized[3:5], 16) / 255
    blue = int(normalized[5:7], 16) / 255
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast_ratio(foreground: str, background: str) -> float:
    """Return the WCAG contrast ratio between two hex colors."""
    lighter = relative_luminance(foreground)
    darker = relative_luminance(background)
    if darker > lighter:
        lighter, darker = darker, lighter
    return (lighter + 0.05) / (darker + 0.05)
