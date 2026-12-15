"""Account authentication for Monkey Mayhem."""

from functools import wraps
import re
import secrets

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from player_stats import player_history, player_stats
from data.errors import DataStoreError, DuplicateUserError
from data.users import create_user, get_auth_user_by_email, get_auth_user_by_username
from mongo import get_db

auth = Blueprint("auth", __name__)
auth.add_url_rule("/api/stats", view_func=player_stats)
auth.add_url_rule("/api/history", view_func=player_history)


def registration_error(username, email, password):
    """Validate form fields before opening a connection or hashing a password."""
    if not re.fullmatch(r"[\w-]{3,30}", username):
        return "Use 3–30 letters, numbers, underscores or hyphens for your username."
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email):
        return "Enter a valid email address."
    if not 8 <= len(password) <= 128 or not password.strip():
        return (
            "Use 8–128 characters for your password, including a non-space character."
        )
    return None


@auth.app_template_global()
def csrf_token():
    """Share a form token within the current session."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@auth.before_request
def protect_forms():
    """Reject invalid form submissions before accessing account data."""
    if request.method == "POST":
        token = session.get("csrf_token")
        submitted = request.form.get("csrf_token", "")
        if not token or not secrets.compare_digest(token.encode(), submitted.encode()):
            return "Invalid or expired form. Reload the page.", 400
    if "user_id" in session and request.endpoint in {"auth.login", "auth.register"}:
        return redirect(url_for("auth.account"), code=303)
    return None


@auth.after_request
def prevent_caching(response):
    """Avoid reusing stale account pages and session-bound forms."""
    response.cache_control.no_store = True
    return response


def login_required(view):
    """Restrict a page to signed-in players."""

    @wraps(view)
    def protected(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return protected


@auth.route("/register", methods=["GET", "POST"])
def register():
    """Create an account and direct the player to sign in."""
    if request.method != "POST":
        return render_template("register.html")

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    def form_error(message, status):
        return (
            render_template(
                "register.html", username=username, email=email, error=message
            ),
            status,
        )

    error = registration_error(username, email, password)
    if error:
        return form_error(error, 400)

    try:
        create_user(get_db(), username, email, generate_password_hash(password))
    except DuplicateUserError:
        return form_error("Username or email already in use.", 409)
    except DataStoreError:
        return form_error("Registration is unavailable. Please try again later.", 503)

    session.pop("csrf_token")
    flash("Account created! Log in to start playing.")
    return redirect(url_for("auth.login"), code=303)


# Perform the same password check for unknown accounts.
_DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(32))


@auth.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a username or email using the shared account repository."""
    if request.method != "POST":
        return render_template("login.html")

    identifier = request.form.get("identifier", "").strip()
    password = request.form.get("password", "")

    def form_error(message, status):
        return (
            render_template("login.html", identifier=identifier, error=message),
            status,
        )

    if not identifier or len(identifier) > 254 or not 1 <= len(password) <= 128:
        return form_error("Enter a username or email and password.", 400)

    lookup = get_auth_user_by_email if "@" in identifier else get_auth_user_by_username
    try:
        user = lookup(get_db(), identifier)
    except DataStoreError:
        return form_error("Login is unavailable. Please try again later.", 503)

    password_hash = user["password_hash"] if user else _DUMMY_HASH
    if not check_password_hash(password_hash, password) or not user:
        return form_error("Invalid username, email or password.", 401)

    session.clear()
    session["user_id"] = str(user["_id"])
    return redirect(url_for("auth.account"), code=303)


@auth.get("/account")
@login_required
def account():
    """Provide a protected landing page with access to play and logout."""
    return render_template("account.html")


@auth.post("/logout")
def logout():
    """Discard all session data, including the previous form token."""
    session.clear()
    return redirect(url_for("auth.login"), code=303)
