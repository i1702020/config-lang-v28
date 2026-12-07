"""Command-line interface for the configuration language translator (Variant 28)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from parser import ConfigError, parse_and_evaluate, to_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Translator from educational configuration language (variant 28) "
            "to JSON. Reads source from stdin, writes JSON to the file "
            "specified by -o/--output."
        )
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        metavar="FILE",
        help="Path to the output JSON file",
    )
    args = parser.parse_args(argv)

    source = sys.stdin.read()
    if not source.strip():
        print("Error: empty input", file=sys.stderr)
        return 1

    try:
        value = parse_and_evaluate(source)
        json_text = to_json(value)
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # unexpected
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1

    output_path = Path(args.output)
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json_text, encoding="utf-8")
    except OSError as exc:
        print(f"Error writing output file: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
