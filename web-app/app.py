"""Flask entry point for Monkey Mayhem."""

import os
import secrets
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask, redirect, render_template, url_for
from rankings import rankings

import results
import mongo
import preferences
from auth import auth
from levels import levels


def create_app(test_config=None):
    """Build an independent application without opening a database connection."""
    app = Flask(__name__)
    defaults = dotenv_values(Path(app.root_path) / ".env")
    app.config.from_mapping(
        GAME_ENGINE_URL=os.getenv(
            "GAME_ENGINE_URL",
            defaults.get("GAME_ENGINE_URL") or "http://127.0.0.1:5001",
        ),
        APP_ENV=os.getenv("APP_ENV", defaults.get("APP_ENV", "development")),
        SECRET_KEY=os.getenv("SECRET_KEY", defaults.get("SECRET_KEY")),
    )
    if test_config is not None:
        app.config.update(test_config)

    environment = app.config["APP_ENV"]
    if environment not in ("development", "testing", "production"):
        raise ValueError("APP_ENV must be development, testing or production")
    if environment == "testing":
        app.testing = True
    if environment == "production":
        if not (app.secret_key or "").strip():
            raise ValueError("SECRET_KEY is required in production")
        app.config["SESSION_COOKIE_SECURE"] = True
    elif not (app.secret_key or "").strip():
        # Local forms need a signed session even without a configured secret.
        app.secret_key = secrets.token_hex(32)

    app.register_blueprint(preferences.api)
    mongo.init_app(app)
    app.register_blueprint(auth)
    app.register_blueprint(levels)

    @app.get("/")
    def index():
        """Display the Monkey Mayhem homepage."""
        return render_template("home.html"), 200, {"Cache-Control": "no-store"}

    @app.get("/play")
    def play():
        """Display the game with the shared website navigation."""
        return render_template("play.html"), 200, {"Cache-Control": "no-store"}

    @app.get("/static/game-preview.html")
    def legacy_game_preview():
        """Keep previously shared gameplay links working."""
        return redirect(url_for("play"))

    app.register_blueprint(rankings)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.register_blueprint(results.api)
    return app
