"""Tests for Flask startup and public routes."""

import pytest

from app import create_app


def test_health_check(app):
    """The liveness endpoint returns a small JSON response."""
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_home_displays_landing_page(app):
    """The homepage introduces the game and links to gameplay."""
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert b"Welcome to Monkey Mayhem!" in response.data
    assert b'href="/play"' in response.data
    assert b"Create Account" in response.data


def test_play_displays_game_with_navigation(app):
    """The gameplay route includes navigation and the game scripts."""
    response = app.test_client().get("/play")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert b'id="game-container"' in response.data
    assert b'href="/leaderboard"' in response.data
    assert b"/static/js/game/main.js" in response.data


def test_legacy_preview_redirects_to_play(app):
    """Previously shared gameplay URLs remain functional."""
    client = app.test_client()
    response = client.get("/static/game-preview.html")
    assert response.status_code == 302
    assert response.location == "/play"
    assert client.get(response.location).status_code == 200


def test_signed_in_home_displays_dashboard_link(app):
    """Signed-in players can navigate to their dashboard."""
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = "507f1f77bcf86cd799439011"

    response = client.get("/")
    assert response.status_code == 200
    assert b"My Dashboard" in response.data
    assert b"Log out" in response.data
    assert b"Create Account" not in response.data


def test_environment_overrides_dotenv(monkeypatch):
    """Deployment variables take precedence over local settings."""
    monkeypatch.setattr(
        "app.dotenv_values",
        lambda path: {"APP_ENV": "development", "SECRET_KEY": "local"},
    )
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "from-environment")
    app = create_app()
    assert app.secret_key == "from-environment"
    assert app.config["SESSION_COOKIE_SECURE"] is True


def test_factories_keep_configuration_separate(app):
    """Production cookies and secrets stay local to their app instance."""
    other = create_app({"APP_ENV": "production", "SECRET_KEY": "other"})
    assert other.secret_key == "other"
    assert app.secret_key == "test"
    assert app.config["SESSION_COOKIE_SECURE"] is False


@pytest.mark.parametrize("key", [None, "", "   "])
def test_production_requires_secret_key(key):
    """Reject absent and whitespace-only secrets in production."""
    with pytest.raises(ValueError, match="SECRET_KEY"):
        create_app({"APP_ENV": "production", "SECRET_KEY": key})


def test_unknown_environment_is_rejected():
    """A typo must not silently select development settings."""
    with pytest.raises(ValueError, match="APP_ENV"):
        create_app({"APP_ENV": "staging"})


def test_default_startup_without_env_file(monkeypatch):
    """Development apps without configuration use independent secrets."""
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setattr("app.dotenv_values", lambda path: {})
    app = create_app()
    assert app.config["APP_ENV"] == "development"
    assert not app.testing
    assert not app.debug
    assert app.secret_key
    assert app.secret_key != create_app().secret_key


def test_dotenv_supplies_local_configuration(monkeypatch):
    """Local values apply when the process environment is empty."""
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setattr(
        "app.dotenv_values", lambda path: {"APP_ENV": "testing", "SECRET_KEY": "local"}
    )
    app = create_app()
    assert app.testing
    assert app.secret_key == "local"
