"""Public high scores and private player rank."""

import re

from bson import ObjectId
from flask import Blueprint, render_template, request, session

from data.errors import InvalidDataError
from data.leaderboard import DEFAULT_LEADERBOARD_LIMIT, get_leaderboard, get_player_rank
from data.validation import validate_leaderboard_limit
from mongo import get_db

rankings = Blueprint("rankings", __name__)


def _top_players():
    """Expose only public fields in the repository's deterministic order."""
    values = request.args.getlist("limit") or [str(DEFAULT_LEADERBOARD_LIMIT)]
    if len(values) != 1 or not re.fullmatch(r"[0-9]{1,3}", values[0]):
        raise InvalidDataError
    limit = int(values[0])
    validate_leaderboard_limit(limit)
    return [
        {
            "rank": rank,
            "username": row["username"],
            "personal_best": row["personal_best"],
        }
        for rank, row in enumerate(get_leaderboard(get_db(), limit), start=1)
    ]


@rankings.get("/api/leaderboard")
def leaderboard():
    """Return the public leaderboard without session data."""
    return {"leaderboard": _top_players()}


@rankings.get("/api/leaderboard/me")
def my_rank():
    """Look up the player's global position even outside the public top list."""
    player = session.get("user_id")
    if not ObjectId.is_valid(player):
        return {"error": "Login required."}, 401
    record = get_player_rank(get_db(), ObjectId(player))
    return (
        record or {"rank": None, "personal_best": None},
        200,
        {"Cache-Control": "no-store"},
    )


@rankings.get("/leaderboard")
def leaderboard_page():
    """Show the player's own rank alongside the top scores."""
    rows = _top_players()
    player = session.get("user_id")
    personal = (
        get_player_rank(get_db(), ObjectId(player))
        if ObjectId.is_valid(player)
        else None
    )
    return (
        render_template("leaderboard.html", leaderboard=rows, personal=personal),
        200,
        {"Cache-Control": "no-store"},
    )
