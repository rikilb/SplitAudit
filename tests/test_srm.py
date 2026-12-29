import pytest

from splitaudit.srm import SRMResult, check_srm


def test_srm_passes_balanced_counts() -> None:
    result = check_srm(5_000, 5_000)

    assert result.p_value == pytest.approx(1.0)
    assert not result.detected


@pytest.mark.parametrize(("users_a", "users_b"), [(5_200, 4_800), (4_800, 5_200)])
def test_srm_detects_mismatch_in_either_direction(users_a: int, users_b: int) -> None:
    result = check_srm(users_a, users_b)

    assert result.p_value == pytest.approx(6.59351559867e-5, rel=1e-8)
    assert result.detected


def test_srm_passes_small_unequal_counts() -> None:
    result = check_srm(2, 1)

    assert result.p_value == pytest.approx(1.0)
    assert not result.detected


def test_srm_threshold_uses_strict_inequality() -> None:
    assert SRMResult(p_value=0.00099).detected
    assert not SRMResult(p_value=0.001).detected


@pytest.mark.parametrize(("users_a", "users_b"), [(0, 0), (-1, 10), (10, -1)])
def test_srm_rejects_invalid_counts(users_a: int, users_b: int) -> None:
    with pytest.raises(ValueError, match="requires nonnegative counts"):
        check_srm(users_a, users_b)
