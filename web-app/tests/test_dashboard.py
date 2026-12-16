"""Dashboard rendering and authenticated preference changes."""

from datetime import datetime
from unittest.mock import MagicMock

from bson import ObjectId
import pytest

PLAYER = ObjectId()


@pytest.fixture(name="store")
def dashboard_store(client, monkeypatch):
    """Use real repository functions against a session-scoped fake database."""
    database = MagicMock()
    monkeypatch.setattr("dashboard.get_db", lambda: database)
    with client.session_transaction() as state:
        state["user_id"] = str(PLAYER)
    database.users.find_one.return_value = {
        "_id": PLAYER,
        "username": "Player",
        "created_at": datetime(2026, 1, 1),
        "settings": {"preferred_input_method": "voice", "microphone_sensitivity": 0},
    }
    database.runs.aggregate.return_value = iter([])
    return database


def test_guest_redirect(client):
    """Guests must sign in before seeing a dashboard."""
    assert client.get("/dashboard").location == "/login"


def test_empty_dashboard(client, store):
    """Distinguish a new player from a completed zero-score game."""
    page = client.get("/dashboard")
    assert page.cache_control.no_store
    assert "Welcome, Player!" in page.text and "No game history yet" in page.text
    assert "<strong>—</strong>" in page.text
    assert 'value="0"' in page.text
    assert store.runs.find.call_args.args[0] == {
        "user_id": PLAYER,
        "status": "completed",
    }


def test_completed_game(client, store):
    """Use stored timestamps and result fields for the most recent five games."""
    store.runs.aggregate.return_value = iter(
        [{"personal_best": 0, "total_xp": 15, "total_bananas": 2, "games_played": 1}]
    )
    cursor = store.runs.find.return_value.sort.return_value
    cursor.limit.return_value = [
        {
            "completed_at": datetime(2026, 1, 2, 3, 4),
            "result": {"score": 0, "bananas_collected": 2},
        }
    ]
    page = client.get("/dashboard")
    assert (
        "2026-01-02 03:04 UTC" in page.text
        and "<h3>Total XP</h3>" in page.text
        and "<strong>15</strong>" in page.text
    )
    assert "<strong>0</strong>" in page.text and "<td>2</td>" in page.text
    cursor.limit.assert_called_once_with(5)


@pytest.mark.parametrize("value", ["0", "100", "101", "-1", "1.0", ""])
def test_save(client, store, value):
    """Reject missing CSRF tokens and out-of-range settings before any write."""
    client.get("/dashboard")
    with client.session_transaction() as state:
        token = state["csrf_token"]
    fields = {"preferred_input_method": "keyboard", "microphone_sensitivity": value}
    assert client.post("/dashboard", data=fields).status_code == 400
    store.users.find_one_and_update.assert_not_called()
    fields["csrf_token"] = token
    response = client.post("/dashboard", data=fields, follow_redirects=True)
    if value in ("0", "100"):
        assert "Preferences saved." in response.text
        assert store.users.find_one_and_update.call_args.args == (
            {"_id": PLAYER},
            {
                "$set": {
                    "settings.preferred_input_method": "keyboard",
                    "settings.microphone_sensitivity": int(value),
                }
            },
        )
    else:
        assert 'role="alert"' in response.text
        store.users.find_one_and_update.assert_not_called()


@pytest.mark.parametrize("identifier", ["invalid", str(PLAYER)])
def test_stale_session(client, store, identifier):
    """Clear invalid sessions and removed accounts."""
    store.users.find_one.return_value = None
    with client.session_transaction() as state:
        state["user_id"] = identifier
    assert client.get("/dashboard").location == "/login"
    with client.session_transaction() as state:
        assert "user_id" not in state
