"""Tests for communication between the web app and game engine."""

import json
from io import BytesIO
from unittest.mock import patch
from urllib.error import URLError

import pytest

from app import create_app


@pytest.fixture
def client():
    """Create a Flask test client."""
    app = create_app({"APP_ENV": "testing", "SECRET_KEY": "test-key"})
    return app.test_client()


def test_level_proxy_success(client):
    """The web app should forward a valid level response."""
    level = {
        "seed": 42,
        "level_id": "level-1-42",
        "platforms": [],
        "hazards": [],
        "bananas": [],
    }

    response_body = BytesIO(json.dumps(level).encode())

    with patch("app.urlopen", return_value=response_body) as mock:
        response = client.get("/api/levels?seed=42")

    assert response.status_code == 200
    assert response.get_json() == level
    assert mock.call_args.args[0].endswith("/api/levels?seed=42")


def test_missing_seed(client):
    """Requests without a seed must be rejected."""
    response = client.get("/api/levels")
    assert response.status_code == 400


@pytest.mark.parametrize("seed", ["hello", "1.5", str(2**63)])
def test_invalid_seed(client, seed):
    """Invalid seeds must return HTTP 400."""
    response = client.get("/api/levels", query_string={"seed": seed})
    assert response.status_code == 400


def test_game_engine_unavailable(client):
    """An unavailable game engine must return HTTP 502."""
    with patch("app.urlopen", side_effect=URLError("Connection refused")):
        response = client.get("/api/levels?seed=42")

    assert response.status_code == 502
