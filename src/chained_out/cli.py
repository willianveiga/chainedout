"""Command-line interface for ChainedOut."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .converter import convert
from .pdf import render_pdf


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chainedout",
        description="Convert LinkedIn data export CSVs to a JSON Resume or PDF.",
        epilog=(
            "examples:\n"
            "  chainedout linkedin-export/ -o resume.json\n"
            "  chainedout linkedin-export/ --pretty | jq '.work'\n"
            "  chainedout linkedin-export/ --format pdf -o resume.pdf"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "inputs", nargs="+", help="CSV files or directories containing LinkedIn CSVs"
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="PATH",
        help="write output to PATH (optional for JSON, required for PDF)",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=("json", "pdf"),
        default="json",
        help="output format (default: json)",
    )
    parser.add_argument("--pretty", action="store_true", help="pretty-print the JSON output")
    parser.add_argument("--strict", action="store_true", help="treat conversion warnings as errors")
    parser.add_argument("-q", "--quiet", action="store_true", help="suppress conversion warnings")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.format == "pdf" and args.pretty:
        parser.error("--pretty can only be used with JSON output")
    if args.format == "pdf" and args.output is None:
        parser.error("PDF output requires --output PATH")
    try:
        result = convert(args.inputs, strict=args.strict)
        if args.format == "pdf":
            rendered = render_pdf(result.resume)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(rendered)
        else:
            rendered_json = (
                json.dumps(result.resume, ensure_ascii=False, indent=2 if args.pretty else None)
                + "\n"
            )
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(rendered_json, encoding="utf-8")
            else:
                sys.stdout.write(rendered_json)
        if not args.quiet:
            for warning in result.warnings:
                print(f"warning: {warning}", file=sys.stderr)
        return 0
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
