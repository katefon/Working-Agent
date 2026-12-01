"""Setup script and repo hygiene for a clean clone."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_setup_check_passes_without_design_fonts() -> None:
    completed = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "setup_check.py")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "Design tokens: PASS" in completed.stdout
    assert "Aptos Display" in completed.stdout
    assert "Microsoft JhengHei" in completed.stdout
    assert "POTX" in completed.stdout


def test_gitignore_covers_secrets_and_generated_files() -> None:
    lines = [
        line.strip()
        for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    for required in (".venv/", ".env", "__pycache__/", "output/*", "previews/*"):
        assert required in lines
    assert not any(line.startswith("templates") for line in lines)


def test_env_example_has_empty_optional_keys() -> None:
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    assignments = [line for line in lines if line and not line.startswith("#") and "=" in line]
    assert assignments
    for line in assignments:
        key, value = line.split("=", 1)
        assert key
        assert value.strip() == ""
