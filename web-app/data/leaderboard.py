"""Leaderboard aggregation from completed game sessions."""

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import DataStoreError
from .users import require_user_exists
from .validation import validate_leaderboard_limit, validate_user_id

DEFAULT_LEADERBOARD_LIMIT = 20


RANK_ORDER = {
    "personal_best": DESCENDING,
    "player.username_normalized": ASCENDING,
    "_id": ASCENDING,
}


def _eligible_players():
    """Group completed games and remove players without a matching account."""
    return [
        {
            "$match": {
                "status": "completed",
            }
        },
        {
            "$group": {
                "_id": "$user_id",
                "personal_best": {"$max": "$result.score"},
            }
        },
        {
            "$lookup": {
                "from": "users",
                "localField": "_id",
                "foreignField": "_id",
                "as": "player",
            }
        },
        {
            "$unwind": "$player",
        },
    ]


def get_leaderboard(
    db: Database,
    limit: int = DEFAULT_LEADERBOARD_LIMIT,
) -> list[dict]:
    """Return ranked players based on their highest completed game score."""
    validate_leaderboard_limit(limit)

    pipeline = [
        *_eligible_players(),
        {"$sort": RANK_ORDER},
        {
            "$limit": limit,
        },
        {
            "$project": {
                "_id": 0,
                "username": "$player.username",
                "personal_best": 1,
            }
        },
    ]

    try:
        return list(db.runs.aggregate(pipeline))
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve leaderboard.") from error


def get_player_rank(db: Database, user_id: ObjectId) -> dict | None:
    """Rank across all eligible players before selecting the requested one."""
    validate_user_id(user_id)
    require_user_exists(db, user_id)
    pipeline = [
        *_eligible_players(),
        {
            "$setWindowFields": {
                "sortBy": RANK_ORDER,
                "output": {
                    "rank": {
                        "$sum": 1,
                        "window": {"documents": ["unbounded", "current"]},
                    }
                },
            }
        },
        {"$match": {"_id": user_id}},
        {"$project": {"_id": 0, "rank": 1, "personal_best": 1}},
    ]
    try:
        return next(db.runs.aggregate(pipeline), None)
    except PyMongoError as error:
        raise DataStoreError("Failed to retrieve player rank.") from error
