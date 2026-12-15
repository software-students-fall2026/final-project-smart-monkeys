"""Check per-run rewards against the HUD and MongoDB result contract."""

import pytest

from data.errors import InvalidDataError
from scoring import calculate_rewards


@pytest.mark.parametrize("count,score,xp", [(0, 0, 0), (1, 10, 10), (10, 100, 100)])
def test_run_rewards(count, score, xp):
    """Zero is a valid result and each pickup contributes to both totals."""
    assert calculate_rewards(count) == {
        "score": score,
        "bananas_collected": count,
        "xp_awarded": xp,
    }


@pytest.mark.parametrize("count", [-1, True, False, 1.0, "2", None, (2**63 - 1) + 1])
def test_invalid_count(count):
    """Reject invalid counts before arithmetic can coerce them into integers."""
    with pytest.raises(InvalidDataError, match="bananas_collected"):
        calculate_rewards(count)


def test_reward_storage_boundary():
    """Reject the first count whose computed totals exceed BSON's signed range."""
    limit = (2**63 - 1) // 10
    assert calculate_rewards(limit)["score"] == limit * 10
    with pytest.raises(InvalidDataError, match="score"):
        calculate_rewards(limit + 1)
