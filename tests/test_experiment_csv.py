from pathlib import Path

import pytest

from splitaudit.experiment_csv import (
    CsvValidationError,
    ExperimentRow,
    UnsupportedDesignError,
    read_experiment_csv,
)

HEADER = "user_id,variant,converted\n"
EXAMPLE_CSV = Path(__file__).resolve().parents[1] / "examples" / "checkout.csv"


def _write_csv(tmp_path: Path, contents: str) -> Path:
    path = tmp_path / "experiment.csv"
    path.write_text(contents, encoding="utf-8", newline="")
    return path


def test_read_synthetic_example() -> None:
    rows = read_experiment_csv(EXAMPLE_CSV)

    assert len(rows) == 8
    assert rows[:2] == [ExperimentRow("u001", "A", 0), ExperimentRow("u002", "B", 1)]
    assert [row.converted for row in rows if row.variant == "A"] == [0, 1, 0, 0]
    assert [row.converted for row in rows if row.variant == "B"] == [1, 0, 1, 0]


def test_accept_utf8_bom_and_reordered_columns(tmp_path: Path) -> None:
    path = _write_csv(tmp_path, "\ufeffconverted,user_id,variant\n0,001,A\n1,002,B\n")

    assert read_experiment_csv(path) == [
        ExperimentRow("001", "A", 0),
        ExperimentRow("002", "B", 1),
    ]


@pytest.mark.parametrize("line_break", ["\n", "\r\n"])
def test_accept_escaped_quote_inside_multiline_id(
    tmp_path: Path, line_break: str
) -> None:
    path = _write_csv(tmp_path, HEADER + f'"u1""quoted{line_break}id",A,0\nu2,B,1\n')

    assert read_experiment_csv(path)[0] == ExperimentRow(
        f'u1"quoted{line_break}id', "A", 0
    )


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("", "CSV header is missing"),
        ("user_id,variant\nu001,A\n", "CSV header must contain"),
        ("user_id,variant,variant\nu001,A,0\n", "CSV header must contain"),
        (HEADER, "CSV contains no experiment rows"),
        (HEADER + "u001,A\n", "Line 2: expected 3 fields, found 2"),
        (HEADER + "u001,A,0,extra\n", "Line 2: expected 3 fields, found 4"),
        (HEADER + "u001,A,0\n\nu002,B,1\n", "Line 3: expected 3 fields, found 0"),
        (HEADER + ",A,0\n", "Line 2: user_id is missing"),
        (HEADER + "u001,,0\n", "Line 2: variant is missing"),
        (HEADER + "u001,A,0\nu002,B,\n", "Line 3: converted is missing"),
        (HEADER + "u001,A,2\n", "Line 2: converted must be 0 or 1"),
        (HEADER + "u001,A,0\nu002,A,1\n", "at least one user in each variant"),
        (HEADER + 'u001,A,"0\n', "Malformed CSV near line 2"),
        (HEADER + 'u1,A,0\nu1",B,1\n', "Line 3: unexpected quote"),
        (HEADER + 'u1,A,0\n"u1\x00",B,1\n', "Line 3: NUL character"),
        (HEADER + '"u1\ncontinued",A,0\nu2",B,1\n', "Line 4: unexpected quote"),
    ],
)
def test_reject_invalid_csv(tmp_path: Path, contents: str, message: str) -> None:
    path = _write_csv(tmp_path, contents)

    with pytest.raises(CsvValidationError, match=message):
        read_experiment_csv(path)


@pytest.mark.parametrize("second_variant", ["A", "B"])
def test_reject_duplicate_user(tmp_path: Path, second_variant: str) -> None:
    path = _write_csv(tmp_path, HEADER + f"u001,A,0\n u001 ,{second_variant},1\n")

    with pytest.raises(
        CsvValidationError, match=r"Line 3: duplicate user_id\. First seen on line 2"
    ):
        read_experiment_csv(path)


def test_reject_third_variant_as_unsupported_design(tmp_path: Path) -> None:
    path = _write_csv(tmp_path, HEADER + "u001,A,0\nu002,B,1\nu003,C,1\n")

    with pytest.raises(UnsupportedDesignError, match="Line 4: UNSUPPORTED_DESIGN"):
        read_experiment_csv(path)


def test_reject_invalid_encoding(tmp_path: Path) -> None:
    path = tmp_path / "experiment.csv"
    path.write_bytes(HEADER.encode("utf-8") + b"\xff,A,0\n")

    with pytest.raises(CsvValidationError, match="CSV must be encoded as UTF-8"):
        read_experiment_csv(path)
