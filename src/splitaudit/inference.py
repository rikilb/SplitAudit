"""Inference for a difference in independent binomial proportions."""

from dataclasses import dataclass
from math import sqrt

from splitaudit.summary import ABSummary

MIN_CELL_COUNT = 10


@dataclass(frozen=True)
class ABInference:
    """Two-sided p-value and 95% confidence interval for the B minus A effect."""

    p_value: float
    ci95_pp: tuple[float, float]


def infer_ab(summary: ABSummary) -> ABInference | None:
    """Apply the pooled z-test and Newcombe interval when cell counts allow."""
    group_a = summary.group_a
    group_b = summary.group_b
    nonconversions_a = group_a.users - group_a.conversions
    nonconversions_b = group_b.users - group_b.conversions
    total_users = group_a.users + group_b.users
    total_conversions = group_a.conversions + group_b.conversions
    total_nonconversions = nonconversions_a + nonconversions_b
    min_observed = min(
        group_a.conversions, group_b.conversions, nonconversions_a, nonconversions_b
    )
    # Expected count is group size times the pooled share of the outcome.
    # Compare the smallest expected count without a floating-point boundary.
    smallest_group = min(group_a.users, group_b.users)
    rarest_outcome = min(total_conversions, total_nonconversions)
    if (
        min_observed < MIN_CELL_COUNT
        or smallest_group * rarest_outcome < MIN_CELL_COUNT * total_users
    ):
        return None

    # Keep descriptive-only runs from loading the inference dependencies.
    from scipy.stats import norm
    from statsmodels.stats.proportion import confint_proportions_2indep

    pooled_rate = total_conversions / total_users
    standard_error = sqrt(
        pooled_rate * (1 - pooled_rate) * (1 / group_a.users + 1 / group_b.users)
    )
    z = (group_b.rate - group_a.rate) / standard_error
    p_value = float(2 * norm.sf(abs(z)))

    low, high = confint_proportions_2indep(
        group_b.conversions,
        group_b.users,
        group_a.conversions,
        group_a.users,
        compare="diff",
        method="newcomb",
        alpha=0.05,
    )
    return ABInference(p_value=p_value, ci95_pp=(float(low * 100), float(high * 100)))
