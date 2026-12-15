"""Player dashboard backed by the account, progress and run repositories."""

from bson import ObjectId
from flask import flash, redirect, render_template, request, session, url_for

from data.errors import InvalidDataError, UserNotFoundError
from data.progress import get_player_progress
from data.runs import get_game_history
from data.settings import update_settings
from data.users import get_user_by_id
from mongo import get_db


def _save_settings(database, player):
    """Translate the HTML fields into the settings repository's typed patch."""
    sensitivity = request.form.get("microphone_sensitivity", "")
    if not sensitivity.isascii() or not sensitivity.isdigit() or len(sensitivity) > 3:
        raise InvalidDataError
    update_settings(
        database,
        player,
        {
            "microphone_sensitivity": int(sensitivity),
            "preferred_input_method": request.form.get("preferred_input_method"),
        },
    )


def dashboard():
    """Render private account data or save preferences after the auth CSRF check."""
    identifier = session.get("user_id")
    if not ObjectId.is_valid(identifier):
        session.clear()
        return redirect(url_for("auth.login"))
    player = ObjectId(identifier)
    database = get_db()
    try:
        if request.method == "POST":
            try:
                _save_settings(database, player)
                flash("Preferences saved.")
            except InvalidDataError:
                flash(
                    "Choose voice or keyboard and a sensitivity from 0 to 100.", "error"
                )
            return redirect(url_for("auth.dashboard"), code=303)

        user = get_user_by_id(database, player)
        if user is None:
            raise UserNotFoundError
        progress = get_player_progress(database, player)
        history = get_game_history(database, player, limit=5)
    except UserNotFoundError:
        session.clear()
        return redirect(url_for("auth.login"))

    return render_template(
        "dashboard.html",
        username=user["username"],
        settings=user["settings"],
        progress=progress,
        recent_games=history,
    )
