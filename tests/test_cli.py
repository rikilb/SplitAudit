import csv
import re
import subprocess
import sys
from pathlib import Path

EXAMPLE_CSV = Path(__file__).resolve().parents[1] / "examples" / "checkout.csv"


def _run_cli(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "splitaudit", str(path)],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )


def _write_experiment_csv(
    path: Path,
    counts_a: tuple[int, int],
    counts_b: tuple[int, int],
) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["user_id", "variant", "converted"])
        for variant, (users, conversions) in (("A", counts_a), ("B", counts_b)):
            writer.writerows(
                (f"{variant}{index:05}", variant, int(index < conversions))
                for index in range(users)
            )


def test_cli_summarizes_synthetic_example() -> None:
    result = _run_cli(EXAMPLE_CSV)

    assert result.returncode == 0
    assert result.stderr == ""
    assert "Descriptive A/B summary" in result.stdout
    assert "Variant A: 1/4 users converted (25.00%)" in result.stdout
    assert "Variant B: 2/4 users converted (50.00%)" in result.stdout
    assert "Effect (B - A): +25.00 pp" in result.stdout
    assert "Stopping rule: unverified" in result.stdout
    assert "SRM (expected 50/50): passed (p = 1, alpha = 0.001)." in result.stdout
    assert "Inference: skipped" in result.stdout
    assert "p-value" not in result.stdout
    assert "95% CI" not in result.stdout


def test_cli_runs_exploratory_inference_on_reference_csv(tmp_path: Path) -> None:
    path = tmp_path / "reference.csv"
    _write_experiment_csv(path, (10_000, 1_000), (10_000, 1_100))

    result = _run_cli(path)

    assert result.returncode == 0
    assert result.stderr == ""
    assert "Effect (B - A): +1.00 pp" in result.stdout
    assert "Stopping rule: unverified" in result.stdout
    assert "SRM (expected 50/50): passed" in result.stdout
    assert "Inference: exploratory" in result.stdout
    assert "Two-sided p-value: 0.0211" in result.stdout
    assert "95% CI (B - A, Newcombe): [+0.15, +1.85] pp" in result.stdout


def test_cli_blocks_inference_when_srm_is_detected(tmp_path: Path) -> None:
    path = tmp_path / "mismatch.csv"
    _write_experiment_csv(path, (5_200, 520), (4_800, 528))

    result = _run_cli(path)

    assert result.returncode == 1
    assert result.stderr == ""
    assert "Variant A: 520/5200 users converted" in result.stdout
    assert "Variant B: 528/4800 users converted" in result.stdout
    assert (
        "SRM (expected 50/50): SRM_DETECTED (p = 6.594e-05, alpha = 0.001)."
        in result.stdout
    )
    assert "Inference: blocked by SRM_DETECTED." in result.stdout
    assert "Two-sided p-value" not in result.stdout
    assert "95% CI" not in result.stdout


def test_cli_preserves_p_value_below_srm_threshold(tmp_path: Path) -> None:
    path = tmp_path / "near-threshold.csv"
    _write_experiment_csv(path, (3_657, 365), (3_380, 371))

    result = _run_cli(path)

    assert result.returncode == 1
    displayed = re.search(
        r"SRM_DETECTED \(p = ([0-9.e+-]+), alpha = ([0-9.e+-]+)\)", result.stdout
    )
    assert displayed is not None
    p_value, threshold = map(float, displayed.groups())
    assert threshold == 0.001
    assert 0.0009999 < p_value < threshold


def test_cli_reports_srm_underflow_without_printing_zero(tmp_path: Path) -> None:
    path = tmp_path / "extreme-mismatch.csv"
    _write_experiment_csv(path, (1_900, 190), (100, 11))

    result = _run_cli(path)

    assert result.returncode == 1
    assert "SRM_DETECTED (p too small to represent, alpha = 0.001)." in result.stdout
    assert "Inference: blocked by SRM_DETECTED." in result.stdout


def test_cli_rejects_invalid_csv_without_a_summary(tmp_path: Path) -> None:
    path = tmp_path / "invalid.csv"
    path.write_text("user_id,variant,converted\nu1,A,0\nu2,B,\n", encoding="utf-8")

    result = _run_cli(path)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Line 3: converted is missing" in result.stderr


def test_cli_reports_unsupported_design_without_a_summary(tmp_path: Path) -> None:
    path = tmp_path / "unsupported.csv"
    path.write_text(
        "user_id,variant,converted\nu1,A,0\nu2,B,1\nu3,C,1\n", encoding="utf-8"
    )

    result = _run_cli(path)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Line 4: UNSUPPORTED_DESIGN" in result.stderr


def test_cli_reports_missing_file(tmp_path: Path) -> None:
    result = _run_cli(tmp_path / "missing.csv")

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Error reading CSV:" in result.stderr
