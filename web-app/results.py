"""Start a game and accept one result for the signed-in player's run."""

import secrets

from bson import ObjectId
from flask import Blueprint, g, request, session

from data.errors import InvalidDataError, RunConflictError, RunNotFoundError
from data.runs import complete_run, create_run, get_run
from levels import fetch_level
from mongo import get_db
from scoring import calculate_rewards

api = Blueprint("results", __name__)


@api.before_request
def require_player_json():
    """Bind writes to the signed-in player and reject browser form submissions."""
    player = session.get("user_id")
    if not ObjectId.is_valid(player):
        return {"error": "Login required."}, 401
    if not request.is_json:
        return {"error": "JSON required."}, 415
    g.player_id = ObjectId(player)
    g.payload = request.get_json(silent=True)
    if not isinstance(g.payload, dict):
        raise InvalidDataError
    return None


@api.errorhandler(RunNotFoundError)
def missing_run(_error):
    """Do not reveal whether another player owns the run."""
    return {"error": "Run not found."}, 404


@api.errorhandler(RunConflictError)
def conflicting_result(_error):
    """Keep a completed result immutable."""
    return {"error": "Run already completed with a different result."}, 409


@api.post("/api/runs")
def start_run():
    """Persist the engine's level identity before returning a playable level."""
    if set(g.payload) - {"seed"}:
        raise InvalidDataError
    level = fetch_level(g.payload.get("seed", secrets.randbits(32)))
    run = create_run(
        get_db(), g.player_id, level["seed"], level["rules_version"], level["level_id"]
    )
    return {"run_id": str(run["_id"]), "level": level}, 201


def _pickup_ids(payload):
    """Accept only unique string IDs, never client-provided totals."""
    if set(payload) != {"banana_ids"}:
        raise InvalidDataError
    ids = payload["banana_ids"]
    if not isinstance(ids, list) or not all(
        isinstance(item, str) and item for item in ids
    ):
        raise InvalidDataError
    if len(set(ids)) != len(ids):
        raise InvalidDataError
    return set(ids)


@api.post("/api/runs/<run_id>/result")
def submit_result(run_id):
    """Check collectibles against the original level, then complete atomically."""
    if not ObjectId.is_valid(run_id):
        raise InvalidDataError
    pickups = _pickup_ids(g.payload)
    database = get_db()
    key = ObjectId(run_id)
    run = get_run(database, key, g.player_id)
    if run is None:
        raise RunNotFoundError

    level = fetch_level(run["seed"])
    if any(level[field] != run[field] for field in ("rules_version", "level_id")):
        return {"error": "Level version changed. Start a new run."}, 409
    available = {banana["id"] for banana in level["bananas"]}
    if not pickups.issubset(available):
        raise InvalidDataError

    result = calculate_rewards(len(pickups))
    completed = complete_run(database, key, g.player_id, result)
    return {"run_id": run_id, "result": completed["result"]}
