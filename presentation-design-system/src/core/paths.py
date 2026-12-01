"""Locate the project from this file, not from a fixed machine path."""

from __future__ import annotations

import os
from pathlib import Path


def project_root() -> Path:
    """Return the presentation-design-system directory that contains this package."""
    return Path(__file__).resolve().parents[2]


def config_dir() -> Path:
    """Return the YAML config directory.

    ``PDS_CONFIG_DIR`` overrides the default. A relative override is resolved
    from the current working directory. The default is ``<project>/config``.
    """
    override = os.environ.get("PDS_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    return project_root() / "config"
