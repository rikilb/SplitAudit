"""Pure calculations for experiment metrics."""


def conversion_rate(conversions: int, users: int) -> float:
    """Return the share of assigned users who converted."""
    if users <= 0:
        raise ValueError("The number of users must be positive.")
    if not 0 <= conversions <= users:
        raise ValueError("Conversions must be between zero and the number of users.")
    return conversions / users
