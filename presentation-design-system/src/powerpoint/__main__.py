"""Generate a deck: python -m powerpoint generate --spec <fixture> or --brief \"...\"."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from design_system.errors import DesignSystemError
from powerpoint.planner import generate_from_brief
from powerpoint.writer import generate_deck


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m powerpoint")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="Fill the Corporate Minimal template.")
    source = generate.add_mutually_exclusive_group(required=True)
    source.add_argument("--spec", type=Path, help="Path to a deck YAML file.")
    source.add_argument("--brief", help="Plain-language request. NoModel plans the sample brief only.")
    generate.add_argument(
        "--output",
        type=Path,
        help="Where to save the deck. The default is output/<name>.pptx.",
    )
    args = parser.parse_args(argv)
    try:
        if args.brief is not None:
            destination = generate_from_brief(args.brief, args.output)
        else:
            destination = generate_deck(args.spec, args.output)
    except (DesignSystemError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
