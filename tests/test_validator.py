"""Integration tests for the full validation pipeline."""

import csv
from pathlib import Path

import pytest

from csv_validator.schema import ColumnRule, Schema
from csv_validator.validator import validate_and_transform


def _schema(*rules, **kwargs):
    return Schema(columns=list(rules), **kwargs)


def _rule(name, **kwargs):
    return ColumnRule(name=name, **kwargs)


def _write_csv(path, header, rows):
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


class TestValidation:
    def test_all_clean_rows(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["name", "age"], [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}])
        schema = _schema(_rule("name"), _rule("age", dtype="integer"))
        report = validate_and_transform(str(p), schema)
        assert report.passed
        assert report.clean_rows == 2
        assert report.error_rows == 0

    def test_catches_invalid_type(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["id", "score"], [{"id": "1", "score": "not-a-number"}])
        schema = _schema(_rule("id", dtype="integer"), _rule("score", dtype="float"))
        report = validate_and_transform(str(p), schema)
        assert not report.passed
        assert report.error_rows == 1

    def test_deduplication(self, tmp_path):
        p = tmp_path / "input.csv"
        row = {"name": "Alice", "age": "30"}
        _write_csv(p, ["name", "age"], [row, row, row])
        schema = _schema(_rule("name"), _rule("age", dtype="integer"))
        report = validate_and_transform(str(p), schema, deduplicate=True)
        assert report.clean_rows == 1
        assert report.duplicate_rows == 2

    def test_writes_clean_output(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["name", "age"], [
            {"name": "Alice", "age": "30"},
            {"name": "", "age": "25"},  # invalid — empty required field
        ])
        out = str(tmp_path / "clean.csv")
        schema = _schema(_rule("name"), _rule("age", dtype="integer"))
        validate_and_transform(str(p), schema, output_path=out)
        rows = list(csv.DictReader(open(out)))
        assert len(rows) == 1
        assert rows[0]["name"] == "Alice"

    def test_column_rename(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["first_name"], [{"first_name": "Alice"}])
        out = str(tmp_path / "out.csv")
        rule = _rule("first_name", rename_to="name")
        schema = _schema(rule)
        validate_and_transform(str(p), schema, output_path=out)
        rows = list(csv.DictReader(open(out)))
        assert "name" in rows[0]
        assert "first_name" not in rows[0]

    def test_missing_required_column_aborts(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["name"], [{"name": "Alice"}])
        schema = _schema(_rule("name"), _rule("email", dtype="email"))
        report = validate_and_transform(str(p), schema)
        assert not report.passed
        assert any("Missing required column" in e for e in report.errors)

    def test_extra_column_flagged(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["name", "extra"], [{"name": "Alice", "extra": "x"}])
        schema = _schema(_rule("name"), allow_extra_columns=False)
        report = validate_and_transform(str(p), schema)
        assert not report.passed
        assert any("Unexpected column" in e for e in report.errors)

    def test_writes_error_report(self, tmp_path):
        p = tmp_path / "input.csv"
        _write_csv(p, ["score"], [{"score": "bad"}])
        rpt = str(tmp_path / "report.txt")
        schema = _schema(_rule("score", dtype="float"))
        validate_and_transform(str(p), schema, report_path=rpt)
        content = Path(rpt).read_text()
        assert "Error rows" in content
