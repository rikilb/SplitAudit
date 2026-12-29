import pytest

from splitaudit.experiment_csv import ExperimentRow
from splitaudit.summary import GroupSummary, summarize_ab


def test_summarize_ab_known_effect() -> None:
    rows = [
        ExperimentRow("u1", "B", 1),
        ExperimentRow("u2", "A", 0),
        ExperimentRow("u3", "A", 1),
        ExperimentRow("u4", "B", 1),
    ]

    summary = summarize_ab(rows)

    assert summary.group_a == GroupSummary(users=2, conversions=1, rate=0.5)
    assert summary.group_b == GroupSummary(users=2, conversions=2, rate=1.0)
    assert summary.effect_pp == pytest.approx(50.0)


def test_summarize_ab_negative_effect_with_unequal_groups() -> None:
    rows = [
        ExperimentRow("u1", "A", 1),
        ExperimentRow("u2", "B", 1),
        ExperimentRow("u3", "A", 0),
        ExperimentRow("u4", "B", 0),
        ExperimentRow("u5", "B", 0),
    ]

    summary = summarize_ab(rows)

    assert summary.group_a.conversions == summary.group_b.conversions == 1
    assert summary.effect_pp == pytest.approx(-100 / 6)
