"""Serve generated levels through the web app's same-origin API."""

import json
import re
import secrets
from http.client import HTTPException
from urllib.request import urlopen

from flask import Blueprint, current_app, request

from data.errors import InvalidDataError
from data.validation import validate_seed

levels = Blueprint("levels", __name__)


class EngineError(Exception):
    """The game engine failed to return a usable level."""


@levels.app_errorhandler(EngineError)
def engine_failure(error):
    """Keep internal connection details out of the JSON response."""
    if isinstance(getattr(error.__cause__, "reason", error.__cause__), TimeoutError):
        return {"error": "Game engine timed out."}, 504
    return {"error": "Game engine unavailable."}, 502


def fetch_level(seed):
    """Request a deterministic level using only the configured engine host."""
    validate_seed(seed)
    base = current_app.config["GAME_ENGINE_URL"].rstrip("/")
    try:
        with urlopen(f"{base}/api/levels?seed={seed}", timeout=4) as response:
            level = json.load(response)
    except (OSError, HTTPException, ValueError) as error:
        raise EngineError from error

    if not (
        isinstance(level, dict)
        and isinstance(level.get("seed"), int)
        and not isinstance(level["seed"], bool)
        and level["seed"] == seed
        and all(
            isinstance(level.get(k), str) and level[k].strip()
            for k in ("level_id", "rules_version")
        )
        and all(
            isinstance(level.get(k), list) for k in ("platforms", "hazards", "bananas")
        )
        and isinstance(level.get("spawn"), dict)
        and all(isinstance(level.get(k), int) for k in ("width", "finish_x"))
    ):
        raise EngineError
    bananas = level["bananas"]
    if not all(
        isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]
        for item in bananas
    ) or len({item["id"] for item in bananas}) != len(bananas):
        raise EngineError
    return level


@levels.get("/api/levels")
def get_level():
    """Allow replay by seed or generate a fresh browser-safe seed."""
    seeds = request.args.getlist("seed")
    if not seeds:
        seed = secrets.randbits(32)
    elif len(seeds) == 1 and re.fullmatch(r"-?[0-9]{1,19}", seeds[0]):
        seed = int(seeds[0])
    else:
        raise InvalidDataError("Invalid seed.")
    return fetch_level(seed), 200, {"Cache-Control": "no-store"}
