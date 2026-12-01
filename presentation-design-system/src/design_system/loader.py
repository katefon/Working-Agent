"""Load the Phase 1 YAML files. Validation is a separate step."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from core.paths import config_dir
from design_system.errors import DesignSystemError


@dataclass(frozen=True)
class FontSpec:
    role: str
    family: str
    fallbacks: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class SizeRange:
    role: str
    minimum: float
    maximum: float
    default: float


@dataclass(frozen=True)
class TextRole:
    role: str
    foreground: str
    background: str


@dataclass(frozen=True)
class DesignTokens:
    path: Path
    raw: dict
    identity_name: str
    aspect_ratio: str
    theme_colors: dict[str, str]
    tokens: dict[str, str]
    text_roles: tuple[TextRole, ...]
    body_roles: tuple[str, ...]
    minimum_body_contrast: float
    gold_foreground: str
    gold_forbidden_roles: tuple[str, ...]
    gold_forbidden_backgrounds: tuple[str, ...]
    slide_width_emu: int
    slide_height_emu: int


@dataclass(frozen=True)
class Typography:
    path: Path
    raw: dict
    fonts: dict[str, FontSpec]
    sizes: dict[str, SizeRange]


@dataclass(frozen=True)
class SystemConfig:
    path: Path
    raw: dict


@dataclass(frozen=True)
class DesignSystem:
    tokens: DesignTokens
    typography: Typography
    system: SystemConfig


def load_yaml(path: Path) -> dict:
    if not path.is_file():
        raise DesignSystemError(f"Missing config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise DesignSystemError(f"Could not parse {path.name}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise DesignSystemError(f"{path.name} must be a YAML mapping.")
    return loaded


def load_design_system(directory: Path | None = None) -> DesignSystem:
    """Load tokens, typography, and system config from *directory*."""
    root = directory if directory is not None else config_dir()
    return DesignSystem(
        tokens=_load_tokens(root / "design_tokens.yaml"),
        typography=_load_typography(root / "typography.yaml"),
        system=SystemConfig(path=root / "system_config.yaml", raw=load_yaml(root / "system_config.yaml")),
    )


def _load_tokens(path: Path) -> DesignTokens:
    raw = load_yaml(path)
    identity = _mapping(raw, "identity", path.name)
    slide = _mapping(raw, "slide_size", path.name)
    theme = _string_map(raw, "theme_colors", path.name)
    named = _string_map(raw, "tokens", path.name)
    roles_raw = _mapping(raw, "text_roles", path.name)
    rules = _mapping(raw, "rules", path.name)
    gold = _mapping(rules, "gold_not_body_on_white", path.name)
    roles: list[TextRole] = []
    for role, body in roles_raw.items():
        if not isinstance(body, dict):
            raise DesignSystemError(f"{path.name} text role {role!r} must be a mapping.")
        foreground = body.get("foreground")
        background = body.get("background")
        if not isinstance(foreground, str) or not isinstance(background, str):
            raise DesignSystemError(f"{path.name} text role {role!r} needs foreground and background.")
        roles.append(TextRole(role=str(role), foreground=foreground, background=background))
    body_roles = rules.get("body_roles")
    if not isinstance(body_roles, list) or not all(isinstance(item, str) for item in body_roles):
        raise DesignSystemError(f"{path.name} rules.body_roles must be a list of strings.")
    contrast = rules.get("minimum_body_contrast")
    if not isinstance(contrast, (int, float)):
        raise DesignSystemError(f"{path.name} rules.minimum_body_contrast must be a number.")
    forbidden_roles = gold.get("forbidden_roles")
    forbidden_backgrounds = gold.get("forbidden_backgrounds")
    if not isinstance(forbidden_roles, list) or not isinstance(forbidden_backgrounds, list):
        raise DesignSystemError(f"{path.name} gold rule needs forbidden_roles and forbidden_backgrounds.")
    width = slide.get("width_emu")
    height = slide.get("height_emu")
    if not isinstance(width, int) or not isinstance(height, int):
        raise DesignSystemError(f"{path.name} slide_size width_emu and height_emu must be integers.")
    identity_name = identity.get("name")
    aspect_ratio = identity.get("aspect_ratio")
    gold_foreground = gold.get("foreground")
    if not isinstance(identity_name, str) or not isinstance(aspect_ratio, str):
        raise DesignSystemError(f"{path.name} identity needs name and aspect_ratio.")
    if not isinstance(gold_foreground, str):
        raise DesignSystemError(f"{path.name} gold rule needs a foreground token.")
    return DesignTokens(
        path=path,
        raw=raw,
        identity_name=identity_name,
        aspect_ratio=aspect_ratio,
        theme_colors=theme,
        tokens=named,
        text_roles=tuple(roles),
        body_roles=tuple(body_roles),
        minimum_body_contrast=float(contrast),
        gold_foreground=gold_foreground,
        gold_forbidden_roles=tuple(str(item) for item in forbidden_roles),
        gold_forbidden_backgrounds=tuple(str(item) for item in forbidden_backgrounds),
        slide_width_emu=width,
        slide_height_emu=height,
    )


def _load_typography(path: Path) -> Typography:
    raw = load_yaml(path)
    fonts_raw = _mapping(raw, "fonts", path.name)
    sizes_raw = _mapping(raw, "sizes_pt", path.name)
    fonts: dict[str, FontSpec] = {}
    for role, body in fonts_raw.items():
        if not isinstance(body, dict):
            raise DesignSystemError(f"{path.name} font {role!r} must be a mapping.")
        family = body.get("family")
        fallbacks_raw = body.get("fallbacks")
        if not isinstance(family, str) or not isinstance(fallbacks_raw, dict):
            raise DesignSystemError(f"{path.name} font {role!r} needs family and fallbacks.")
        fallbacks: dict[str, tuple[str, ...]] = {}
        for platform, names in fallbacks_raw.items():
            if not isinstance(names, list) or not all(isinstance(item, str) for item in names):
                raise DesignSystemError(
                    f"{path.name} font {role!r} fallbacks for {platform!r} must be a list of strings."
                )
            fallbacks[str(platform)] = tuple(names)
        fonts[str(role)] = FontSpec(role=str(role), family=family, fallbacks=fallbacks)
    sizes: dict[str, SizeRange] = {}
    for role, body in sizes_raw.items():
        if not isinstance(body, dict):
            raise DesignSystemError(f"{path.name} size {role!r} must be a mapping.")
        minimum = body.get("min")
        maximum = body.get("max")
        default = body.get("default")
        if not all(isinstance(item, (int, float)) for item in (minimum, maximum, default)):
            raise DesignSystemError(f"{path.name} size {role!r} needs numeric min, max, and default.")
        sizes[str(role)] = SizeRange(
            role=str(role),
            minimum=float(minimum),
            maximum=float(maximum),
            default=float(default),
        )
    return Typography(path=path, raw=raw, fonts=fonts, sizes=sizes)


def _mapping(raw: dict, key: str, filename: str) -> dict:
    value = raw.get(key)
    if not isinstance(value, dict):
        raise DesignSystemError(f"{filename} is missing a mapping named {key!r}.")
    return value


def _string_map(raw: dict, key: str, filename: str) -> dict[str, str]:
    value = _mapping(raw, key, filename)
    result: dict[str, str] = {}
    for name, color in value.items():
        if not isinstance(color, str):
            raise DesignSystemError(f"{filename} {key}.{name} must be a string.")
        result[str(name)] = color
    return result
