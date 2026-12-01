"""Check a clone of the design system. Does not look for PowerPoint.

Run from the presentation-design-system directory:

    python scripts/setup_check.py

Exit 0 when Python, Git, and the design tokens are usable.
Missing Aptos or JhengHei fonts are reported and do not fail the check.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from design_system import (  # noqa: E402
    ValidationError,
    check_design_fonts,
    format_font_report,
    load_validated_design_system,
)
from design_system.errors import DesignSystemError  # noqa: E402

MINIMUM = (3, 11)


def check_python() -> tuple[bool, str]:
    if sys.version_info >= MINIMUM:
        return True, f"Python: {sys.version.split()[0]} PASS"
    found = ".".join(str(part) for part in sys.version_info[:3])
    return False, f"Python: {found} FAIL (need 3.11 or newer)"


def check_git() -> tuple[bool, str]:
    git = shutil.which("git")
    if git is None:
        return False, "Git: FAIL (git was not found on PATH)"
    completed = subprocess.run(
        [git, "--version"],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        return False, "Git: FAIL (git --version did not succeed)"
    version = completed.stdout.strip() or "git"
    return True, f"Git: {version} PASS"


def check_tokens() -> tuple[bool, str]:
    try:
        load_validated_design_system()
    except (DesignSystemError, ValidationError) as exc:
        return False, f"Design tokens: FAIL\n{exc}"
    return True, "Design tokens: PASS"


def main() -> int:
    print(f"OS: {sys.platform}")
    results = [check_python(), check_git(), check_tokens()]
    for _ok, line in results:
        print(line)
    try:
        system = load_validated_design_system()
    except (DesignSystemError, ValidationError):
        system = None
    if system is not None:
        report = check_design_fonts(system.typography)
        print(format_font_report(report))
    print("PowerPoint is not required for Phase 1. v1 does not use POTX or COM.")
    if all(ok for ok, _line in results):
        print("Setup check: PASS")
        return 0
    print("Setup check: FAIL")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
