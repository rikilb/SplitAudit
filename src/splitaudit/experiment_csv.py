"""Read and validate user-level A/B experiment data."""

import csv
from dataclasses import dataclass
from pathlib import Path

_REQUIRED_COLUMNS = ("user_id", "variant", "converted")


class CsvValidationError(ValueError):
    """Raised when an experiment CSV violates the input contract."""


class UnsupportedDesignError(CsvValidationError):
    """Raised when the CSV uses variant labels outside the A/B design."""


@dataclass(frozen=True)
class ExperimentRow:
    """A single assigned user with a recorded binary outcome."""

    user_id: str
    variant: str
    converted: int


def _parse_row(fields: dict[str, str], line: int) -> ExperimentRow:
    user_id = fields["user_id"].strip()
    variant = fields["variant"].strip()
    converted = fields["converted"].strip()

    if not user_id:
        raise CsvValidationError(f"Line {line}: user_id is missing.")
    if not variant:
        raise CsvValidationError(f"Line {line}: variant is missing.")
    if variant not in {"A", "B"}:
        raise UnsupportedDesignError(
            f"Line {line}: UNSUPPORTED_DESIGN. Expected variant A or B."
        )
    if not converted:
        raise CsvValidationError(
            f"Line {line}: converted is missing. Provide a recorded outcome (0 or 1)."
        )
    if converted not in {"0", "1"}:
        raise CsvValidationError(f"Line {line}: converted must be 0 or 1.")

    return ExperimentRow(user_id, variant, int(converted))


def read_experiment_csv(path: str | Path) -> list[ExperimentRow]:
    """Return all validated rows in file order, or raise on the first invalid input."""
    rows: list[ExperimentRow] = []
    user_lines: dict[str, int] = {}
    variants: set[str] = set()

    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader, None)
            if not header:
                raise CsvValidationError("CSV header is missing.")
            if len(header) != len(_REQUIRED_COLUMNS) or set(header) != set(
                _REQUIRED_COLUMNS
            ):
                raise CsvValidationError(
                    "CSV header must contain user_id, variant, and converted exactly once."
                )
            for values in reader:
                line = reader.line_num
                if len(values) != len(header):
                    raise CsvValidationError(
                        f"Line {line}: expected {len(header)} fields, found {len(values)}."
                    )
                row = _parse_row(dict(zip(header, values, strict=True)), line)
                if row.user_id in user_lines:
                    first_line = user_lines[row.user_id]
                    raise CsvValidationError(
                        f"Line {line}: duplicate user_id. First seen on line {first_line}."
                    )
                user_lines[row.user_id] = line
                variants.add(row.variant)
                rows.append(row)
        except csv.Error as error:
            raise CsvValidationError(
                f"Malformed CSV near line {reader.line_num}: {error}."
            ) from error
        except UnicodeDecodeError as error:
            raise CsvValidationError("CSV must be encoded as UTF-8.") from error

    if not rows:
        raise CsvValidationError("CSV contains no experiment rows.")
    if variants != {"A", "B"}:
        raise CsvValidationError("CSV must contain at least one user in each variant.")
    return rows
