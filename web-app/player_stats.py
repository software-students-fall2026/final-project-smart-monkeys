"""Private progress and run history for the current player."""

from datetime import timezone
import re

from bson import ObjectId
from flask import request, session

from data.errors import InvalidDataError
from data.progress import get_player_progress
from data.runs import get_game_history
from data.users import require_user_exists
from data.validation import validate_history_limit
from mongo import get_db


def player_stats():
    """Retrieve completed game totals for the session, never a supplied user ID."""
    player = session.get("user_id")
    if not ObjectId.is_valid(player):
        return {"error": "Login required."}, 401
    return get_player_progress(get_db(), ObjectId(player))


def _timestamp(value):
    """PyMongo supplies naive UTC by default, but also supports aware timestamps."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def player_history():
    """Return newest completed games first with JSON-safe identifiers and UTC dates."""
    player = session.get("user_id")
    if not ObjectId.is_valid(player):
        return {"error": "Login required."}, 401
    limits = request.args.getlist("limit") or ["20"]
    if len(limits) != 1 or not re.fullmatch(r"[0-9]{1,3}", limits[0]):
        raise InvalidDataError
    limit = int(limits[0])
    validate_history_limit(limit)
    database = get_db()
    player_id = ObjectId(player)
    require_user_exists(database, player_id)
    runs = get_game_history(database, player_id, limit=limit)
    return {
        "games": [
            {
                "run_id": str(run["_id"]),
                "level_id": run["level_id"],
                "rules_version": run["rules_version"],
                "started_at": _timestamp(run["started_at"]),
                "completed_at": _timestamp(run["completed_at"]),
                "result": {
                    key: run["result"][key]
                    for key in ("score", "bananas_collected", "xp_awarded")
                },
            }
            for run in runs
        ]
    }
