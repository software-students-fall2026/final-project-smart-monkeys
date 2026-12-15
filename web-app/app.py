"""Flask entry point for Monkey Mayhem."""

import json
from urllib.error import URLError
from urllib.request import urlopen
import os
import secrets
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask, jsonify, redirect, request, url_for
import mongo
from auth import auth


def create_app(test_config=None):
    """Build an independent application without opening a database connection."""
    app = Flask(__name__)
    defaults = dotenv_values(Path(app.root_path) / ".env")
    app.config.from_mapping(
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

    mongo.init_app(app)
    app.register_blueprint(auth)

    @app.get("/")
    def index():
        return redirect(url_for("static", filename="game-preview.html"))

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/levels")
    def level_proxy():
        """Retrieve a generated level from the game-engine service."""
        raw_seed = request.args.get("seed")

        if raw_seed is None:
            return jsonify({"error": "Seed is required."}), 400

        try:
            seed = int(raw_seed)
        except ValueError:
            return jsonify({"error": "Invalid seed."}), 400

        if not -(2**63) <= seed < 2**63:
            return jsonify({"error": "Seed is out of range."}), 400

        engine_url = app.config.get(
            "GAME_ENGINE_URL",
            "http://game-engine:5001",
        ).rstrip("/")

        try:
            with urlopen(
                f"{engine_url}/api/levels?seed={seed}",
                timeout=5,
            ) as response:
                level = json.load(response)
        except (URLError, TimeoutError, ValueError) as error:
            app.logger.warning("Game engine request failed: %s", error)
            return jsonify({"error": "Game engine unavailable."}), 502

        return jsonify(level), 200

    return app
