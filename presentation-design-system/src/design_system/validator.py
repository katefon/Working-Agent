"""Validate Corporate Minimal tokens, type, and the gold-on-white rule."""

from __future__ import annotations

from pathlib import PurePosixPath
import re

from design_system.colors import contrast_ratio, normalize_hex
from design_system.errors import ValidationError
from design_system.fonts import DESIGN_FONT_ORDER, PLATFORM_KEYS
from design_system.loader import DesignSystem, DesignTokens, SystemConfig, Typography

THEME_COLORS = {
    "dark1": "#161B22",
    "light1": "#FFFFFF",
    "dark2": "#526579",
    "light2": "#F2F4F6",
    "accent1": "#17324D",
    "accent2": "#D7A85B",
    "accent3": "#7890A4",
    "accent4": "#66717D",
    "accent5": "#D9DEE3",
    "accent6": "#E9EEF2",
    "hyperlink": "#245B8F",
    "followed_hyperlink": "#6B4E7D",
}

NAMED_TOKENS = {
    "border_grey": "#D9DEE3",
    "slate": "#526579",
    "steel_blue": "#7890A4",
    "grey": "#66717D",
    "pale_blue": "#E9EEF2",
    "near_black": "#161B22",
    "navy": "#17324D",
    "muted_gold": "#D7A85B",
    "light_grey": "#F2F4F6",
}

TOKEN_ALIASES = {
    "near_black": "dark1",
    "light_grey": "light2",
    "slate": "dark2",
    "navy": "accent1",
    "muted_gold": "accent2",
    "steel_blue": "accent3",
    "grey": "accent4",
    "border_grey": "accent5",
    "pale_blue": "accent6",
}

DESIGN_FAMILIES = {
    "heading_en": "Aptos Display",
    "body_en": "Aptos",
    "chinese": "Microsoft JhengHei",
}

SIZE_RANGES = {
    "cover_title": (34, 38),
    "section": (30, 34),
    "slide_title": (28, 30),
    "body": (17, 20),
    "caption": (10, 13),
}

WIDE_WIDTH_EMU = 12_192_000
WIDE_HEIGHT_EMU = 6_858_000
_FONT_FILE = re.compile(r"\.(ttf|otf|ttc|otc)$", re.IGNORECASE)
_SECRET_KEY = re.compile(r"(api[_-]?key|secret|password|token)", re.IGNORECASE)


def validate_design_system(system: DesignSystem) -> None:
    """Raise ``ValidationError`` listing every problem found."""
    errors: list[str] = []
    errors.extend(_validate_tokens(system.tokens))
    errors.extend(_validate_typography(system.typography))
    errors.extend(_validate_system(system.system))
    if errors:
        raise ValidationError(errors)


def _validate_tokens(tokens: DesignTokens) -> list[str]:
    errors: list[str] = []
    if tokens.identity_name != "Corporate Minimal — Navy & Gold":
        errors.append(f"Identity name is {tokens.identity_name!r}.")
    if tokens.aspect_ratio != "16:9":
        errors.append(f"Aspect ratio is {tokens.aspect_ratio!r}; expected 16:9.")
    if (tokens.slide_width_emu, tokens.slide_height_emu) != (WIDE_WIDTH_EMU, WIDE_HEIGHT_EMU):
        errors.append(
            "Slide size must be widescreen 13.333 in × 7.5 in "
            f"({WIDE_WIDTH_EMU} × {WIDE_HEIGHT_EMU} EMUs)."
        )
    if abs((tokens.slide_width_emu / tokens.slide_height_emu) - (16 / 9)) > 0.001:
        errors.append("Slide EMU size is not 16:9.")

    errors.extend(_expect_colors("theme color", tokens.theme_colors, THEME_COLORS))
    errors.extend(_expect_colors("token", tokens.tokens, NAMED_TOKENS))
    for token_name, theme_name in TOKEN_ALIASES.items():
        token_hex = normalize_hex(tokens.tokens.get(token_name, ""))
        theme_hex = normalize_hex(tokens.theme_colors.get(theme_name, ""))
        if token_hex and theme_hex and token_hex != theme_hex:
            errors.append(f"Token {token_name} ({token_hex}) does not match theme {theme_name} ({theme_hex}).")

    palette = {**tokens.theme_colors, **tokens.tokens}
    resolved_roles: dict[str, tuple[str, str]] = {}
    for role in tokens.text_roles:
        foreground = _resolve_color(role.foreground, palette)
        background = _resolve_color(role.background, palette)
        if foreground is None:
            errors.append(f"Text role {role.role} foreground {role.foreground!r} is not a known color.")
            continue
        if background is None:
            errors.append(f"Text role {role.role} background {role.background!r} is not a known color.")
            continue
        resolved_roles[role.role] = (foreground, background)
        if role.role in {"body", "heading", "caption", "hyperlink"}:
            ratio = contrast_ratio(foreground, background)
            if ratio < tokens.minimum_body_contrast:
                errors.append(
                    f"Text role {role.role} contrast is {ratio:.2f}:1, "
                    f"below {tokens.minimum_body_contrast}:1."
                )

    gold = _resolve_color(tokens.gold_foreground, palette)
    if gold is None:
        errors.append(f"Gold foreground {tokens.gold_foreground!r} is not a known color.")
    else:
        if gold != "#D7A85B":
            errors.append(f"Muted gold must be #D7A85B, found {gold}.")
        forbidden_backgrounds = set()
        for item in tokens.gold_forbidden_backgrounds:
            resolved = _resolve_color(item, palette)
            if resolved is None:
                errors.append(f"Gold rule background {item!r} is not a known color.")
            else:
                forbidden_backgrounds.add(resolved)
        for role_name in tokens.gold_forbidden_roles:
            pair = resolved_roles.get(role_name)
            if pair is None:
                continue
            foreground, background = pair
            if foreground == gold and background in forbidden_backgrounds:
                errors.append(
                    f"{role_name} uses muted gold on {background}, which is not allowed for body text."
                )
        white_ratio = contrast_ratio(gold, "#FFFFFF")
        if white_ratio >= 4.5:
            errors.append(
                "Muted gold on white meets 4.5:1, so the gold-on-white guard no longer matches this palette."
            )
    return errors


def _validate_typography(typography: Typography) -> list[str]:
    errors: list[str] = []
    if tuple(typography.fonts) != DESIGN_FONT_ORDER and set(typography.fonts) != set(DESIGN_FONT_ORDER):
        errors.append("Typography fonts must define heading_en, body_en, and chinese.")
    for role, family in DESIGN_FAMILIES.items():
        spec = typography.fonts.get(role)
        if spec is None:
            errors.append(f"Missing font role {role}.")
            continue
        if spec.family != family:
            errors.append(f"{role} family is {spec.family!r}; the design font is {family!r}.")
        for platform in PLATFORM_KEYS:
            names = spec.fallbacks.get(platform)
            if not names:
                errors.append(f"{role} needs at least one {platform} fallback.")
                continue
            if any(name == spec.family for name in names):
                errors.append(f"{role} lists its design font as a {platform} fallback.")
            if any(_FONT_FILE.search(name) for name in names):
                errors.append(f"{role} {platform} fallbacks must be family names, not font files.")
    if set(typography.sizes) != set(SIZE_RANGES):
        errors.append(f"Size roles must be {', '.join(SIZE_RANGES)}.")
    for role, (minimum, maximum) in SIZE_RANGES.items():
        size = typography.sizes.get(role)
        if size is None:
            continue
        if (size.minimum, size.maximum) != (float(minimum), float(maximum)):
            errors.append(f"{role} size range is {size.minimum}–{size.maximum}; expected {minimum}–{maximum}.")
        if not size.minimum <= size.default <= size.maximum:
            errors.append(f"{role} default {size.default} is outside {size.minimum}–{size.maximum}.")
    errors.extend(_reject_font_files(typography.raw, "typography.yaml"))
    return errors


def _validate_system(system: SystemConfig) -> list[str]:
    errors: list[str] = []
    raw = system.raw
    if raw.get("phase") != 1:
        errors.append("system_config phase must be 1 until a later phase is implemented.")
    powerpoint = raw.get("powerpoint")
    if not isinstance(powerpoint, dict):
        errors.append("system_config powerpoint must be a mapping.")
    else:
        if powerpoint.get("library") != "python-pptx":
            errors.append("powerpoint.library must be python-pptx.")
        if powerpoint.get("potx") is not False:
            errors.append("v1 does not claim POTX. powerpoint.potx must be false.")
        template = powerpoint.get("template")
        if not isinstance(template, str) or not _is_relative(template):
            errors.append("powerpoint.template must be a relative path.")
    paths = raw.get("paths")
    if not isinstance(paths, dict):
        errors.append("system_config paths must be a mapping.")
    else:
        for name, value in paths.items():
            if not isinstance(value, str) or not _is_relative(value):
                errors.append(f"paths.{name} must be a relative path.")
    errors.extend(_reject_secrets(raw, "system_config.yaml"))
    return errors


def _expect_colors(label: str, actual: dict[str, str], expected: dict[str, str]) -> list[str]:
    errors: list[str] = []
    for name, hex_value in expected.items():
        found = normalize_hex(actual.get(name, ""))
        if found is None:
            errors.append(f"Missing or invalid {label} {name}.")
        elif found != hex_value:
            errors.append(f"{label} {name} is {found}; expected {hex_value}.")
    extra = sorted(set(actual) - set(expected))
    for name in extra:
        errors.append(f"Unexpected {label} {name}.")
    return errors


def _resolve_color(value: str, palette: dict[str, str]) -> str | None:
    direct = normalize_hex(value)
    if direct:
        return direct
    return normalize_hex(palette.get(value, ""))


def _is_relative(value: str) -> bool:
    if re.match(r"^[A-Za-z]:", value) or value.startswith("\\\\") or value.startswith("/"):
        return False
    path = PurePosixPath(value.replace("\\", "/"))
    return not path.is_absolute() and ".." not in path.parts


def _reject_font_files(value: object, filename: str, trail: str = "") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in {"file", "path", "font_file"}:
                errors.append(f"{filename} must not store a font file under {trail}{key}.")
            errors.extend(_reject_font_files(item, filename, f"{trail}{key}."))
    elif isinstance(value, list):
        for item in value:
            errors.extend(_reject_font_files(item, filename, trail))
    elif isinstance(value, str) and _FONT_FILE.search(value):
        errors.append(f"{filename} must not name a font file ({value}).")
    return errors


def _reject_secrets(value: object, filename: str, trail: str = "") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if _SECRET_KEY.search(str(key)):
                errors.append(f"{filename} must not contain a secret key ({trail}{key}).")
            errors.extend(_reject_secrets(item, filename, f"{trail}{key}."))
    return errors
