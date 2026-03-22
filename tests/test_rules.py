"""Tests for per-cell validation rules."""

import pytest
from csv_validator.rules import validate_cell
from csv_validator.schema import ColumnRule


def rule(**kwargs):
    return ColumnRule(name="test", **kwargs)


class TestIntegerRule:
    def test_valid_integer(self):
        assert validate_cell("42", rule(dtype="integer"), 2) == []

    def test_invalid_integer(self):
        errors = validate_cell("abc", rule(dtype="integer"), 2)
        assert len(errors) == 1

    def test_below_min(self):
        errors = validate_cell("5", rule(dtype="integer", min_value=10), 2)
        assert "minimum" in errors[0]

    def test_above_max(self):
        errors = validate_cell("200", rule(dtype="integer", max_value=100), 2)
        assert "maximum" in errors[0]

    def test_comma_formatted(self):
        assert validate_cell("1,000", rule(dtype="integer"), 2) == []


class TestFloatRule:
    def test_valid_float(self):
        assert validate_cell("3.14", rule(dtype="float"), 2) == []

    def test_european_decimal(self):
        assert validate_cell("3,14", rule(dtype="float"), 2) == []

    def test_invalid_float(self):
        errors = validate_cell("not-a-float", rule(dtype="float"), 2)
        assert len(errors) == 1


class TestDateRule:
    def test_iso_date(self):
        assert validate_cell("2024-01-15", rule(dtype="date"), 2) == []

    def test_slash_date(self):
        assert validate_cell("15/01/2024", rule(dtype="date"), 2) == []

    def test_invalid_date(self):
        errors = validate_cell("not-a-date", rule(dtype="date"), 2)
        assert len(errors) == 1


class TestEmailRule:
    def test_valid_email(self):
        assert validate_cell("user@example.com", rule(dtype="email"), 2) == []

    def test_missing_at(self):
        errors = validate_cell("notanemail.com", rule(dtype="email"), 2)
        assert len(errors) == 1

    def test_missing_domain(self):
        errors = validate_cell("user@", rule(dtype="email"), 2)
        assert len(errors) == 1


class TestBooleanRule:
    def test_true_variants(self):
        for v in ["true", "True", "1", "yes", "y"]:
            assert validate_cell(v, rule(dtype="boolean"), 2) == []

    def test_invalid_boolean(self):
        errors = validate_cell("maybe", rule(dtype="boolean"), 2)
        assert len(errors) == 1


class TestStringRule:
    def test_min_length(self):
        errors = validate_cell("x", rule(min_length=3), 2)
        assert "too short" in errors[0]

    def test_max_length(self):
        errors = validate_cell("toolong", rule(max_length=3), 2)
        assert "too long" in errors[0]

    def test_pattern_match(self):
        assert validate_cell("ABC-123", rule(pattern=r"^[A-Z]+-\d+$"), 2) == []

    def test_pattern_no_match(self):
        errors = validate_cell("abc123", rule(pattern=r"^[A-Z]+-\d+$"), 2)
        assert len(errors) == 1

    def test_allowed_values_pass(self):
        assert validate_cell("pro", rule(allowed_values=["free", "pro"]), 2) == []

    def test_allowed_values_fail(self):
        errors = validate_cell("enterprise", rule(allowed_values=["free", "pro"]), 2)
        assert len(errors) == 1


class TestNullability:
    def test_empty_nullable_ok(self):
        assert validate_cell("", rule(nullable=True), 2) == []

    def test_empty_required_fails(self):
        errors = validate_cell("", rule(nullable=False), 2)
        assert len(errors) == 1
