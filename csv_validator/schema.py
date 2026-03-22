"""Schema definition and parsing from YAML/dict config."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class ColumnRule:
    name: str
    required: bool = True
    dtype: str = "string"          # string | integer | float | date | email | boolean
    nullable: bool = False
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    pattern: Optional[str] = None  # regex
    allowed_values: list[str] = field(default_factory=list)
    strip_whitespace: bool = True
    rename_to: Optional[str] = None  # output column name


@dataclass
class Schema:
    columns: list[ColumnRule]
    allow_extra_columns: bool = False
    delimiter: str = ","
    encoding: str = "utf-8"
    skip_rows: int = 0

    @classmethod
    def from_dict(cls, config: dict) -> "Schema":
        columns = [
            ColumnRule(
                name=col["name"],
                required=col.get("required", True),
                dtype=col.get("dtype", "string"),
                nullable=col.get("nullable", False),
                min_value=col.get("min_value"),
                max_value=col.get("max_value"),
                min_length=col.get("min_length"),
                max_length=col.get("max_length"),
                pattern=col.get("pattern"),
                allowed_values=col.get("allowed_values", []),
                strip_whitespace=col.get("strip_whitespace", True),
                rename_to=col.get("rename_to"),
            )
            for col in config.get("columns", [])
        ]
        return cls(
            columns=columns,
            allow_extra_columns=config.get("allow_extra_columns", False),
            delimiter=config.get("delimiter", ","),
            encoding=config.get("encoding", "utf-8"),
            skip_rows=config.get("skip_rows", 0),
        )
