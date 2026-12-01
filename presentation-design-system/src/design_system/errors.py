"""Errors raised while loading or checking the design system."""


class DesignSystemError(Exception):
    """A config file is missing, unreadable, or the wrong shape."""


class ValidationError(DesignSystemError):
    """One or more design-system rules failed."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = list(errors)
        detail = "\n".join(f"- {item}" for item in self.errors)
        super().__init__(f"Design system validation failed:\n{detail}")
