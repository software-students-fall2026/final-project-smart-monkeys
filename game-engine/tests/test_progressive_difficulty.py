"""Tests for progressively increasing platform gaps."""

import pytest

from generator import generate_level


@pytest.mark.parametrize("seed", range(100))
def test_platform_gaps_increase(seed):
    """Each successive platform has a larger generated gap."""
    level = generate_level(seed)
    platforms = level["platforms"]

    # Recover left edges from platform center coordinates.
    left_edges = [platform["x"] - platform["w"] // 2 for platform in platforms]

    gaps = [
        left_edges[i + 1] - left_edges[i] - platforms[i]["w"]
        for i in range(len(platforms) - 1)
    ]

    assert len(gaps) == 4

    # Each successive generated gap must be larger.
    assert all(first < second for first, second in zip(gaps, gaps[1:]))

    # Check the expected progression.
    for index, gap in enumerate(gaps):
        minimum = 45 + 5 * index
        assert minimum <= gap <= minimum + 4
