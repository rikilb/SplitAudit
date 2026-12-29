"""Command-line entry point for SplitAudit."""

import argparse
import sys
from pathlib import Path

from splitaudit.experiment_csv import CsvValidationError, read_experiment_csv
from splitaudit.inference import MIN_CELL_COUNT, infer_ab
from splitaudit.srm import SRM_ALPHA, check_srm
from splitaudit.summary import summarize_ab


def _format_srm_p_value(p_value: float) -> str:
    if p_value == 0:
        return "p too small to represent"
    displayed = f"{p_value:.4g}"
    if float(displayed) == SRM_ALPHA:
        displayed = str(p_value)
    return f"p = {displayed}"


def main(argv: list[str] | None = None) -> int:
    """Read an experiment CSV and print descriptive and exploratory results."""
    parser = argparse.ArgumentParser(
        prog="splitaudit",
        description="Summarize binary outcomes for an A/B experiment.",
    )
    parser.add_argument("csv_path", type=Path, help="Path to the experiment CSV.")
    args = parser.parse_args(argv)

    try:
        rows = read_experiment_csv(args.csv_path)
    except CsvValidationError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Error reading CSV: {error}", file=sys.stderr)
        return 1

    summary = summarize_ab(rows)
    print("Descriptive A/B summary")
    for variant, group in (("A", summary.group_a), ("B", summary.group_b)):
        print(
            f"Variant {variant}: {group.conversions}/{group.users} users converted "
            f"({group.rate:.2%})"
        )
    print(f"Effect (B - A): {summary.effect_pp:+.2f} pp")
    print("Stopping rule: unverified (CSV only).")

    srm = check_srm(summary.group_a.users, summary.group_b.users)
    srm_status = "SRM_DETECTED" if srm.detected else "passed"
    print(
        f"SRM (expected 50/50): {srm_status} "
        f"({_format_srm_p_value(srm.p_value)}, alpha = {SRM_ALPHA:g})."
    )
    if srm.detected:
        print("Inference: blocked by SRM_DETECTED.")
        print(
            "Check assignment, filters, and missing records before interpreting the effect."
        )
        return 1

    inference = infer_ab(summary)
    if inference is None:
        print(
            f"Inference: skipped (requires at least {MIN_CELL_COUNT} observed and "
            "expected conversions and non-conversions per variant)."
        )
    else:
        print("Inference: exploratory")
        print("Assumptions: independent users and a single planned analysis.")
        if inference.p_value < 0.0001:
            print("Two-sided p-value < 0.0001 (pooled z-test)")
        else:
            print(f"Two-sided p-value: {inference.p_value:.4f} (pooled z-test)")
        low, high = inference.ci95_pp
        print(f"95% CI (B - A, Newcombe): [{low:+.2f}, {high:+.2f}] pp")
    return 0
