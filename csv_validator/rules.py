"""Per-cell validation rules."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from .schema import ColumnRule

_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
_DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y%m%d"]


def _parse_date(value: str) -> Optional[datetime]:
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def validate_cell(
    value: str,
    rule: ColumnRule,
    row_index: int,
) -> list[str]:
    """Validate a single cell value against a ColumnRule. Returns list of error strings."""
    errors: list[str] = []
    col = rule.name

    if rule.strip_whitespace:
        value = value.strip()

    # Nullability
    if not value:
        if rule.nullable:
            return []
        errors.append(f"Row {row_index}: column '{col}' is required but empty")
        return errors

    # Type coercion and type-specific validation
    if rule.dtype == "integer":
        try:
            int_val = int(value.replace(",", ""))
            if rule.min_value is not None and int_val < rule.min_value:
                errors.append(f"Row {row_index}: '{col}' value {int_val} below minimum {rule.min_value}")
            if rule.max_value is not None and int_val > rule.max_value:
                errors.append(f"Row {row_index}: '{col}' value {int_val} above maximum {rule.max_value}")
        except ValueError:
            errors.append(f"Row {row_index}: '{col}' expected integer, got '{value}'")

    elif rule.dtype == "float":
        try:
            # Handle both comma-decimal and dot-decimal
            clean = value.replace(",", ".") if value.count(",") == 1 and "." not in value else value.replace(",", "")
            float_val = float(clean)
            if rule.min_value is not None and float_val < rule.min_value:
                errors.append(f"Row {row_index}: '{col}' value {float_val} below minimum {rule.min_value}")
            if rule.max_value is not None and float_val > rule.max_value:
                errors.append(f"Row {row_index}: '{col}' value {float_val} above maximum {rule.max_value}")
        except ValueError:
            errors.append(f"Row {row_index}: '{col}' expected float, got '{value}'")

    elif rule.dtype == "date":
        dt = _parse_date(value)
        if dt is None:
            errors.append(f"Row {row_index}: '{col}' unrecognised date format '{value}'")
        else:
            if rule.min_value is not None:
                min_dt = _parse_date(str(rule.min_value))
                if min_dt and dt < min_dt:
                    errors.append(f"Row {row_index}: '{col}' date {value} before minimum {rule.min_value}")
            if rule.max_value is not None:
                max_dt = _parse_date(str(rule.max_value))
                if max_dt and dt > max_dt:
                    errors.append(f"Row {row_index}: '{col}' date {value} after maximum {rule.max_value}")

    elif rule.dtype == "email":
        if not _EMAIL_RE.match(value):
            errors.append(f"Row {row_index}: '{col}' invalid email address '{value}'")

    elif rule.dtype == "boolean":
        if value.lower() not in {"true", "false", "1", "0", "yes", "no", "y", "n"}:
            errors.append(f"Row {row_index}: '{col}' expected boolean, got '{value}'")

    # String length
    if rule.min_length is not None and len(value) < rule.min_length:
        errors.append(f"Row {row_index}: '{col}' too short (min {rule.min_length} chars)")
    if rule.max_length is not None and len(value) > rule.max_length:
        errors.append(f"Row {row_index}: '{col}' too long (max {rule.max_length} chars)")

    # Regex pattern
    if rule.pattern and not re.match(rule.pattern, value):
        errors.append(f"Row {row_index}: '{col}' does not match pattern '{rule.pattern}'")

    # Allowed values
    if rule.allowed_values and value not in rule.allowed_values:
        errors.append(f"Row {row_index}: '{col}' value '{value}' not in allowed list {rule.allowed_values}")

    return errors
