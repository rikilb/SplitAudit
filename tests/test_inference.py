import pytest

from splitaudit.inference import infer_ab
from splitaudit.metrics import conversion_rate
from splitaudit.summary import ABSummary, GroupSummary


def _group(conversions: int, users: int) -> GroupSummary:
    return GroupSummary(users, conversions, conversion_rate(conversions, users))


def test_infer_ab_matches_reference() -> None:
    result = infer_ab(ABSummary(_group(1_000, 10_000), _group(1_100, 10_000)))

    assert result is not None
    assert result.p_value == pytest.approx(0.02107519, abs=1e-8)
    assert result.ci95_pp == pytest.approx((0.1502065, 1.8501516), abs=1e-6)


def test_swapping_variants_preserves_two_sided_p_value_and_flips_interval() -> None:
    group_a = _group(1_000, 10_000)
    group_b = _group(1_100, 10_000)
    forward = infer_ab(ABSummary(group_a, group_b))
    reverse = infer_ab(ABSummary(group_b, group_a))

    assert forward is not None
    assert reverse is not None
    assert reverse.p_value == pytest.approx(forward.p_value)
    low, high = forward.ci95_pp
    assert reverse.ci95_pp == pytest.approx((-high, -low))


@pytest.mark.parametrize(
    ("group_a", "group_b"),
    [
        (_group(1, 4), _group(2, 4)),
        (_group(9, 100), _group(20, 100)),
        (_group(10, 30), _group(10, 970)),
        (_group(0, 100), _group(0, 100)),
    ],
    ids=["small-csv", "low-observed", "low-expected", "no-conversions"],
)
def test_infer_ab_skips_sparse_counts(
    group_a: GroupSummary, group_b: GroupSummary
) -> None:
    assert infer_ab(ABSummary(group_a, group_b)) is None


def test_infer_ab_accepts_counts_at_threshold() -> None:
    result = infer_ab(ABSummary(_group(10, 100), _group(10, 100)))

    assert result is not None
    assert result.p_value == pytest.approx(1.0)
    low, high = result.ci95_pp
    assert low < 0 < high
