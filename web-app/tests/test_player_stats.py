"""Private player statistics and game history request tests."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from bson import ObjectId
import pytest
from pymongo.errors import ConnectionFailure

PLAYER = ObjectId()


@pytest.fixture(name="store")
def stats_store(monkeypatch, client):
    """Keep the repository logic real and isolate the database."""
    database = MagicMock()
    monkeypatch.setattr("player_stats.get_db", lambda: database)
    with client.session_transaction() as state:
        state["user_id"] = str(PLAYER)
    return database


@pytest.mark.parametrize("route", ["/api/stats", "/api/history"])
def test_private_access(client, store, route):
    """Require a valid signed-in account even for empty histories."""
    assert client.application.test_client().get(route).status_code == 401
    store.users.find_one.return_value = None
    assert client.get(route).status_code == 404


@pytest.mark.parametrize("best", [None, 0, 250])
def test_progress(client, store, best):
    """Keep zero distinct from the absence of completed games."""
    expected = {
        "games_played": int(best is not None),
        "personal_best": best,
        "total_bananas": 0,
        "total_xp": 0,
    }
    store.runs.aggregate.return_value = iter([] if best is None else [expected])
    response = client.get(f"/api/stats?user_id={ObjectId()}")
    assert response.json == expected
    assert response.cache_control.no_store
    assert store.runs.aggregate.call_args.args[0][0]["$match"]["user_id"] == PLAYER


@pytest.mark.parametrize("limit", ["0", "101", "2.0", "", "-1", "2&limit=1", "a"])
def test_bad_history_limit(client, store, limit):
    """Reject invalid limits before any database access."""
    assert client.get("/api/history?limit=" + limit).status_code == 400
    assert not store.mock_calls


def test_history_serialization(client, store):
    """Allow only game fields and normalize timestamps from both MongoDB modes."""
    key = ObjectId()
    cursor = store.runs.find.return_value.sort.return_value
    cursor.limit.return_value = [
        {
            "_id": key,
            "level_id": "J",
            "rules_version": "1",
            "user_id": PLAYER,
            "started_at": datetime(2026, 1, 2),
            "completed_at": datetime(
                2026, 1, 2, 1, 2, tzinfo=timezone(timedelta(hours=1))
            ),
            "result": {
                "score": 10,
                "xp_awarded": 10,
                "bananas_collected": 1,
                "private": "hidden",
            },
        }
    ]
    response = client.get("/api/history?limit=1")
    assert response.cache_control.no_store
    assert response.json == {
        "games": [
            {
                "run_id": str(key),
                "level_id": "J",
                "rules_version": "1",
                "started_at": "2026-01-02T00:00:00Z",
                "completed_at": "2026-01-02T00:02:00Z",
                "result": {"score": 10, "xp_awarded": 10, "bananas_collected": 1},
            }
        ]
    }
    cursor.limit.assert_called_once_with(1)
    assert store.runs.find.call_args.args[0] == {
        "status": "completed",
        "user_id": PLAYER,
    }


def test_empty_and_unavailable(client, store):
    """Distinguish a valid empty result from a connection failure."""
    assert client.get("/api/history").json == {"games": []}
    store.runs.find.return_value.sort.return_value.limit.assert_called_once_with(20)
    store.runs.aggregate.side_effect = ConnectionFailure("internal")
    response = client.get("/api/stats")
    assert response.status_code == 503 and "internal" not in response.text
