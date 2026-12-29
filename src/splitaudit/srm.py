"""Sample ratio mismatch check for independent 50/50 assignment."""

from dataclasses import dataclass

from scipy.stats import binomtest

SRM_ALPHA = 0.001


@dataclass(frozen=True)
class SRMResult:
    """Evidence from the two-sided test of the planned sample ratio."""

    p_value: float

    @property
    def detected(self) -> bool:
        """Return whether the p-value falls below the project threshold."""
        return self.p_value < SRM_ALPHA


def check_srm(users_a: int, users_b: int) -> SRMResult:
    """Test whether the observed assignment counts agree with a 50/50 split."""
    total_users = users_a + users_b
    if users_a < 0 or users_b < 0 or total_users == 0:
        raise ValueError("SRM requires nonnegative counts and at least one user.")

    test = binomtest(users_a, n=total_users, p=0.5, alternative="two-sided")
    return SRMResult(p_value=float(test.pvalue))
