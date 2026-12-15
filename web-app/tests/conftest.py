"""Shared fixtures for Flask routes and authentication forms."""

from unittest.mock import MagicMock

import pytest

from app import create_app


@pytest.fixture(name="app")
def flask_app():
    """Keep local environment settings out of route tests."""
    return create_app({"APP_ENV": "testing", "SECRET_KEY": "test"})


@pytest.fixture(name="db")
def account_database(monkeypatch):
    """Exercise the user repository against an isolated collection per test."""
    database = MagicMock()
    monkeypatch.setattr("auth.get_db", lambda: database)
    return database


@pytest.fixture(name="client")
def auth_client(app):
    """Keep cookies across requests in one authentication flow."""
    return app.test_client()
