"""Load and validate the Corporate Minimal design tokens."""

from design_system.errors import DesignSystemError, ValidationError
from design_system.fonts import FontReport, check_design_fonts, format_font_report
from design_system.loader import DesignSystem, load_design_system
from design_system.validator import validate_design_system

__all__ = [
    "DesignSystem",
    "DesignSystemError",
    "FontReport",
    "ValidationError",
    "check_design_fonts",
    "format_font_report",
    "load_design_system",
    "validate_design_system",
]


def load_validated_design_system(directory=None) -> DesignSystem:
    """Load the YAML files and raise if they break the design rules."""
    system = load_design_system(directory)
    validate_design_system(system)
    return system
