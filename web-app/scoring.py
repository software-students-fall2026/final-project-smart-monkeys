"""Calculate per-run rewards from the verified number of banana pickups."""

from data.errors import InvalidDataError

POINTS_PER_BANANA = 10
XP_PER_BANANA = 10

# Both computed values must fit in a signed 64-bit MongoDB integer.
MAX_REWARDED_BANANAS = (2**63 - 1) // max(POINTS_PER_BANANA, XP_PER_BANANA)


def calculate_rewards(bananas_collected: int) -> dict[str, int]:
    """Return the result fields for complete_run without accepting client totals."""
    if isinstance(bananas_collected, bool) or not isinstance(bananas_collected, int):
        raise InvalidDataError("bananas_collected must be an integer.")
    if not 0 <= bananas_collected <= MAX_REWARDED_BANANAS:
        raise InvalidDataError(
            "bananas_collected is outside the supported score range."
        )

    return {
        "score": bananas_collected * POINTS_PER_BANANA,
        "bananas_collected": bananas_collected,
        "xp_awarded": bananas_collected * XP_PER_BANANA,
    }
