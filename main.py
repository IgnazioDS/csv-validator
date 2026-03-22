#!/usr/bin/env python3
"""
CSV Validator CLI
=================
Validate and transform a CSV file against a YAML schema.

Usage:
    python main.py --input data.csv --schema schema.yaml
    python main.py --input data.csv --schema schema.yaml --output clean.csv --report errors.txt
"""

import argparse
import json
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")

try:
    import yaml
    _YAML = True
except ImportError:
    _YAML = False


def load_schema_file(path: str) -> dict:
    if path.endswith(".yaml") or path.endswith(".yml"):
        if not _YAML:
            raise SystemExit("PyYAML not installed. Run: pip install pyyaml")
        with open(path) as fh:
            return yaml.safe_load(fh)
    with open(path) as fh:
        return json.load(fh)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CSV schema validator and transformer")
    parser.add_argument("--input", required=True, help="Input CSV file")
    parser.add_argument("--schema", required=True, help="Schema YAML or JSON file")
    parser.add_argument("--output", default="", help="Clean output CSV (optional)")
    parser.add_argument("--report", default="", help="Error report text file (optional)")
    parser.add_argument("--no-dedup", action="store_true", help="Disable duplicate row removal")
    return parser.parse_args()


def main() -> None:
    from csv_validator.schema import Schema
    from csv_validator.validator import validate_and_transform

    args = parse_args()
    schema_dict = load_schema_file(args.schema)
    schema = Schema.from_dict(schema_dict)

    report = validate_and_transform(
        input_path=args.input,
        schema=schema,
        output_path=args.output or None,
        report_path=args.report or None,
        deduplicate=not args.no_dedup,
    )

    print(f"\nResults for: {args.input}")
    print(f"  Total rows:     {report.total_rows}")
    print(f"  Clean rows:     {report.clean_rows}  ({report.pass_rate}%)")
    print(f"  Error rows:     {report.error_rows}")
    print(f"  Duplicates:     {report.duplicate_rows}")

    if not report.passed:
        print(f"\n  {len(report.errors)} validation error(s) found.")
        for err in report.errors[:20]:
            print(f"    {err}")
        if len(report.errors) > 20:
            print(f"    ... and {len(report.errors) - 20} more (see --report file)")
        sys.exit(1)
    else:
        print("\n  All rows passed validation.")


if __name__ == "__main__":
    main()
