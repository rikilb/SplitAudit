"""Descriptive statistics for a validated A/B experiment."""

from collections.abc import Iterable
from dataclasses import dataclass

from splitaudit.experiment_csv import ExperimentRow
from splitaudit.metrics import conversion_rate


@dataclass(frozen=True)
class GroupSummary:
    """Counts and conversion rate for a single variant."""

    users: int
    conversions: int
    rate: float


@dataclass(frozen=True)
class ABSummary:
    """Descriptive results for variants A and B."""

    group_a: GroupSummary
    group_b: GroupSummary

    @property
    def effect_pp(self) -> float:
        """Return the signed difference B minus A in percentage points."""
        return (self.group_b.rate - self.group_a.rate) * 100


def summarize_ab(rows: Iterable[ExperimentRow]) -> ABSummary:
    """Count users and conversions from validated rows and summarize both groups."""
    users = {"A": 0, "B": 0}
    conversions = {"A": 0, "B": 0}
    for row in rows:
        users[row.variant] += 1
        conversions[row.variant] += row.converted

    groups = {
        variant: GroupSummary(
            users=users[variant],
            conversions=conversions[variant],
            rate=conversion_rate(conversions[variant], users[variant]),
        )
        for variant in users
    }
    return ABSummary(group_a=groups["A"], group_b=groups["B"])
