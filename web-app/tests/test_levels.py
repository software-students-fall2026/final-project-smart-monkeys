"""Exercise level retrieval without requiring a live engine."""

import io
import json
from unittest.mock import patch

import pytest

from app import create_app


@pytest.fixture(name="client")
def level_client():
    """Keep the upstream address independent of local configuration."""
    return create_app(
        {"TESTING": True, "GAME_ENGINE_URL": "http://engine:5001/"}
    ).test_client()


@pytest.mark.parametrize("seed", [None, -(2**63), 0, 2**63 - 1])
def test_forward_level(client, seed):
    """Forward signed seeds and assign a fresh seed when omitted."""
    expected = 42 if seed is None else seed
    level = {
        "seed": expected,
        "level_id": "L",
        "rules_version": "1",
        "spawn": {"x": 0, "y": 0},
        "platforms": [],
        "hazards": [],
        "bananas": [],
        "width": 800,
        "finish_x": 760,
    }
    with patch("levels.secrets.randbits", return_value=42), patch(
        "levels.urlopen", return_value=io.BytesIO(json.dumps(level).encode())
    ) as send:
        response = client.get(
            "/api/levels", query_string={} if seed is None else {"seed": seed}
        )
    send.assert_called_once_with(
        f"http://engine:5001/api/levels?seed={expected}", timeout=4
    )
    assert response.status_code == 200
    assert response.json == level
    assert response.cache_control.no_store


@pytest.mark.parametrize(
    "query", ["", "2.1", "abc", "1&seed=2", str(2**63), str(-(2**63) - 1)]
)
def test_bad_seed(client, query):
    """Do not contact the engine with invalid or ambiguous seeds."""
    with patch("levels.urlopen") as send:
        assert client.get("/api/levels?seed=" + query).status_code == 400
    send.assert_not_called()


@pytest.mark.parametrize(
    "error,status", [(TimeoutError("private"), 504), (OSError("private"), 502)]
)
def test_engine_down(client, error, status):
    """Return a sanitized upstream error."""
    with patch("levels.urlopen", side_effect=error):
        response = client.get("/api/levels")
    assert response.status_code == status
    assert "private" not in response.text


@pytest.mark.parametrize(
    "payload", [b"not JSON", b"null", b'{"seed":1}', b'{"seed":2}']
)
def test_bad_level(client, payload):
    """Reject incomplete responses and mismatched seeds."""
    with patch("levels.urlopen", return_value=io.BytesIO(payload)):
        assert client.get("/api/levels?seed=1").status_code == 502


@pytest.mark.parametrize("bananas", [[{}], [{"id": "a"}, {"id": "a"}]])
def test_invalid_collectibles(client, bananas):
    """Every generated pickup needs a unique ID for result validation."""
    level = {
        "seed": 1,
        "level_id": "L",
        "rules_version": "1",
        "spawn": {"x": 0, "y": 0},
        "platforms": [],
        "hazards": [],
        "bananas": bananas,
        "width": 800,
        "finish_x": 760,
    }
    with patch("levels.urlopen", return_value=io.BytesIO(json.dumps(level).encode())):
        assert client.get("/api/levels?seed=1").status_code == 502
