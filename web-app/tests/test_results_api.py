"""Flask run lifecycle against the real repository with a fake collection."""

from unittest.mock import MagicMock

from bson import ObjectId
import pytest

from app import create_app

PLAYER = ObjectId()
RUN = ObjectId()
URL = f"/api/runs/{RUN}/result"
LEVEL = {
    "seed": 7,
    "level_id": "level-1-7",
    "rules_version": "1",
    "bananas": [{"id": "a"}, {"id": "b"}],
}


@pytest.fixture(name="database")
def run_store(monkeypatch):
    """Configure a run owned by the test player."""
    store = MagicMock()
    store.runs.find_one.return_value = {
        **LEVEL,
        "_id": RUN,
        "user_id": PLAYER,
        "status": "active",
    }
    monkeypatch.setattr("results.get_db", lambda: store)
    monkeypatch.setattr("results.fetch_level", lambda seed: LEVEL)
    return store


@pytest.fixture(name="browser")
def signed_in_browser():
    """Authenticate using the same session key as the login blueprint."""
    client = create_app({"APP_ENV": "testing", "SECRET_KEY": "test"}).test_client()
    with client.session_transaction() as state:
        state["user_id"] = str(PLAYER)
    return client


def test_start(browser, database):
    """Bind the engine metadata and player identity to the newly allocated ID."""
    response = browser.post("/api/runs", json={"seed": 7})
    assert response.status_code == 201
    record = database.runs.insert_one.call_args.args[0]
    assert record["user_id"] == PLAYER
    assert record["seed"] == 7 and record["level_id"] == LEVEL["level_id"]
    assert response.json == {"run_id": str(record["_id"]), "level": LEVEL}


@pytest.mark.parametrize("ids", [[], ["a"], ["a", "b"]])
def test_rewards(browser, database, ids):
    """Check the actual atomic update and public result fields."""
    expected = {
        "score": 10 * len(ids),
        "xp_awarded": 10 * len(ids),
        "bananas_collected": len(ids),
    }
    database.runs.find_one_and_update.return_value = {"result": expected}
    response = browser.post(URL, json={"banana_ids": ids})
    assert response.json == {"run_id": str(RUN), "result": expected}
    query, update = database.runs.find_one_and_update.call_args.args
    assert query == {"_id": RUN, "user_id": PLAYER, "status": "active"}
    assert update["$set"]["result"] == expected


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"banana_ids": "a"},
        {"banana_ids": [1]},
        {"banana_ids": ["a", "a"]},
        {"banana_ids": ["z"]},
        {"banana_ids": [], "score": 999},
    ],
)
def test_invalid_pickups(browser, database, payload):
    """Reject tampering and malformed pickup lists before writing."""
    assert browser.post(URL, json=payload).status_code == 400
    database.runs.find_one_and_update.assert_not_called()


def test_owner_and_version(browser, database):
    """Reject stale levels and inaccessible runs."""
    database.runs.find_one.return_value["rules_version"] = "old"
    assert browser.post(URL, json={"banana_ids": []}).status_code == 409
    database.runs.find_one.return_value = None
    assert browser.post(URL, json={"banana_ids": []}).status_code == 404
    assert database.runs.find_one.call_args.args[0] == {"_id": RUN, "user_id": PLAYER}
    database.runs.find_one_and_update.assert_not_called()


def test_retry(browser, database):
    """Accept a repeated result while rejecting a changed total."""
    database.runs.find_one_and_update.return_value = None
    database.runs.find_one.return_value.update(
        status="completed", result={"score": 0, "xp_awarded": 0, "bananas_collected": 0}
    )
    assert browser.post(URL, json={"banana_ids": []}).status_code == 200
    assert browser.post(URL, json={"banana_ids": ["b"]}).status_code == 409


def test_request_guards(browser, database):
    """Reject anonymous, non-JSON and malformed submissions."""
    assert browser.application.test_client().post(URL, json={}).status_code == 401
    assert browser.post(URL, data="x").status_code == 415
    assert browser.post("/api/runs", json={"user_id": "x"}).status_code == 400
    assert browser.post("/api/runs/x/result", json={}).status_code == 400
    assert not database.mock_calls
