import pytest

from experimentguard.metrics import conversion_rate


def test_conversion_rate_matches_reference() -> None:
    assert conversion_rate(conversions=1_000, users=10_000) == pytest.approx(0.10)


def test_conversion_rate_rejects_empty_group() -> None:
    with pytest.raises(ValueError, match="number of users must be positive"):
        conversion_rate(conversions=0, users=0)


@pytest.mark.parametrize("conversions", [-1, 101])
def test_conversion_rate_rejects_impossible_counts(conversions: int) -> None:
    with pytest.raises(ValueError, match="Conversions must be between"):
        conversion_rate(conversions=conversions, users=100)
