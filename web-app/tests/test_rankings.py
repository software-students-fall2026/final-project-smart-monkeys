"""Check public leaderboard output and private global ranks."""

from unittest.mock import MagicMock

from bson import ObjectId
from pymongo.errors import ConnectionFailure
import pytest

PLAYER = ObjectId()


@pytest.fixture(name="store")
def rankings_store(monkeypatch):
    """Expose repository queries without opening a database connection."""
    database = MagicMock()
    monkeypatch.setattr("rankings.get_db", lambda: database)
    return database


def sign_in(client):
    """Set a signed player ID in this browser."""
    with client.session_transaction() as state:
        state["user_id"] = str(PLAYER)


@pytest.mark.parametrize("limit", [1, 20, 100])
def test_public_ranking(client, store, limit):
    """Preserve repository order, zero scores and public fields only."""
    store.runs.aggregate.return_value = iter(
        [
            {"username": name, "personal_best": 0, "_id": ObjectId(), "email": "secret"}
            for name in ["Ada", "Bob"][:limit]
        ]
    )
    response = client.get(f"/api/leaderboard?limit={limit}")
    assert response.json == {
        "leaderboard": [
            {"username": "Ada", "personal_best": 0, "rank": 1},
            {"username": "Bob", "personal_best": 0, "rank": 2},
        ][:limit]
    }
    assert {"$limit": limit} in store.runs.aggregate.call_args.args[0]


@pytest.mark.parametrize("limit", ["0", "101", "1&limit=2", "1.5", "NaN", "-1", ""])
def test_invalid_limit(client, store, limit):
    """Never execute a query for an invalid limit."""
    assert client.get("/api/leaderboard?limit=" + limit).status_code == 400
    assert not store.mock_calls


def test_personal_rank_outside_top_list(client, store):
    """Compute global position before filtering to the session user."""
    sign_in(client)
    store.runs.aggregate.return_value = iter([{"rank": 123, "personal_best": 0}])
    response = client.get(f"/api/leaderboard/me?user_id={ObjectId()}")
    assert response.cache_control.no_store
    assert response.json == {"rank": 123, "personal_best": 0}
    pipeline = store.runs.aggregate.call_args.args[0]
    assert not any("$limit" in stage for stage in pipeline)
    assert list(pipeline[-3]["$setWindowFields"]["sortBy"].items()) == [
        ("personal_best", -1),
        ("player.username_normalized", 1),
        ("_id", 1),
    ]
    assert pipeline[-2] == {"$match": {"_id": PLAYER}}
    assert pipeline[-1] == {"$project": {"_id": 0, "rank": 1, "personal_best": 1}}


def test_private_rank_errors(client, store):
    """Distinguish guests, unranked accounts and failed lookups."""
    assert client.get("/api/leaderboard/me").status_code == 401
    sign_in(client)
    store.runs.aggregate.return_value = iter([])
    assert client.get("/api/leaderboard/me").json == {
        "rank": None,
        "personal_best": None,
    }
    store.runs.aggregate.side_effect = ConnectionFailure("private")
    response = client.get("/api/leaderboard/me")
    assert response.status_code == 503 and "private" not in response.text
    store.users.find_one.return_value = None
    assert client.get("/api/leaderboard/me").status_code == 404


def test_page(client, store):
    """Display the same best score and rank as the JSON routes."""
    store.runs.aggregate.return_value = iter([])
    assert "No rankings yet" in client.get("/leaderboard").text
    sign_in(client)
    store.runs.aggregate.side_effect = [
        iter([]),
        iter([]),
        iter([{"username": "<Ada>", "personal_best": 85}]),
        iter([{"rank": 25, "personal_best": 5}]),
    ]
    assert "Finish a game" in client.get("/leaderboard").text
    page = client.get("/leaderboard")
    assert page.cache_control.no_store
    assert "&lt;Ada&gt;" in page.text and "<td>85</td>" in page.text
    assert "#25" in page.text
