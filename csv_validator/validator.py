"""Core CSV validation and transformation engine."""

from __future__ import annotations

import csv
import hashlib
import io
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .rules import validate_cell
from .schema import Schema

logger = logging.getLogger(__name__)


@dataclass
class ValidationReport:
    input_file: str
    total_rows: int = 0
    clean_rows: int = 0
    error_rows: int = 0
    duplicate_rows: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        if not self.total_rows:
            return 0.0
        return round(self.clean_rows / self.total_rows * 100, 2)

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


def _row_hash(row: dict) -> str:
    key = "|".join(str(v) for v in row.values())
    return hashlib.md5(key.encode()).hexdigest()  # nosec B324 — not security-critical


def validate_and_transform(
    input_path: str,
    schema: Schema,
    output_path: Optional[str] = None,
    report_path: Optional[str] = None,
    deduplicate: bool = True,
) -> ValidationReport:
    """
    Read input CSV, validate against schema, write clean output and error report.

    Returns a ValidationReport with summary statistics.
    """
    report = ValidationReport(input_file=input_path)
    clean_rows: list[dict] = []
    seen_hashes: set[str] = set()
    output_columns = [
        (rule.rename_to or rule.name) for rule in schema.columns
    ]

    with open(input_path, encoding=schema.encoding, newline="") as fh:
        for _ in range(schema.skip_rows):
            next(fh)
        reader = csv.DictReader(fh, delimiter=schema.delimiter)

        if reader.fieldnames is None:
            report.errors.append("File appears empty or has no header row")
            return report

        header = list(reader.fieldnames)

        # Check required columns exist
        for rule in schema.columns:
            if rule.required and rule.name not in header:
                report.errors.append(f"Missing required column: '{rule.name}'")

        # Check for unexpected columns
        if not schema.allow_extra_columns:
            schema_names = {r.name for r in schema.columns}
            for col in header:
                if col not in schema_names:
                    report.errors.append(f"Unexpected column: '{col}'")

        if report.errors:
            return report  # structural errors — abort

        for row_idx, raw_row in enumerate(reader, start=2):  # row 1 = header
            report.total_rows += 1
            row_errors: list[str] = []

            transformed: dict = {}
            for rule in schema.columns:
                raw_val = raw_row.get(rule.name, "")
                cell_errors = validate_cell(raw_val, rule, row_idx)
                row_errors.extend(cell_errors)
                out_key = rule.rename_to or rule.name
                transformed[out_key] = raw_val.strip() if rule.strip_whitespace else raw_val

            if row_errors:
                report.errors.extend(row_errors)
                report.error_rows += 1
                continue

            if deduplicate:
                h = _row_hash(transformed)
                if h in seen_hashes:
                    report.duplicate_rows += 1
                    continue
                seen_hashes.add(h)

            clean_rows.append(transformed)
            report.clean_rows += 1

    # Write clean output
    if output_path and clean_rows:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=output_columns)
            writer.writeheader()
            writer.writerows(clean_rows)
        logger.info("Wrote %d clean rows to %s", len(clean_rows), output_path)

    # Write error report
    if report_path:
        Path(report_path).parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as fh:
            fh.write(f"Validation Report — {input_path}\n")
            fh.write("=" * 60 + "\n")
            fh.write(f"Total rows:     {report.total_rows}\n")
            fh.write(f"Clean rows:     {report.clean_rows}  ({report.pass_rate}%)\n")
            fh.write(f"Error rows:     {report.error_rows}\n")
            fh.write(f"Duplicate rows: {report.duplicate_rows}\n\n")
            if report.errors:
                fh.write("ERRORS\n------\n")
                for err in report.errors:
                    fh.write(f"  {err}\n")
            else:
                fh.write("No errors found.\n")
        logger.info("Wrote validation report to %s", report_path)

    return report
