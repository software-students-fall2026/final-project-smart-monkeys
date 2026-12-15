"""Login and logout through the Flask client and user repository."""

import re

import pytest
from bson import ObjectId
from pymongo.errors import ConnectionFailure
from werkzeug.security import generate_password_hash

PASSWORD = " banana grove "


@pytest.fixture(scope="module", name="password_hash")
def stored_password_hash():
    """Reuse the expensive password hash across login cases."""
    return generate_password_hash(PASSWORD)


def token(page):
    """Read the token from the rendered form as the browser would."""
    return re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)


@pytest.fixture(name="form")
def login_form(client, db, password_hash):
    """Prepare a registered account and a fresh login token."""
    db.users.find_one.return_value = {
        "_id": ObjectId(),
        "username": "Player",
        "email": "player@example.com",
        "password_hash": password_hash,
    }
    return {
        "csrf_token": token(client.get("/login")),
        "identifier": " Player ",
        "password": PASSWORD,
    }


@pytest.mark.parametrize(
    "identifier,query",
    [
        (" Player ", {"username_normalized": "player"}),
        (" Player@Example.COM ", {"email_normalized": "player@example.com"}),
    ],
)
def test_login_rotates_session_and_logout_revokes_access(
    client, db, form, identifier, query
):
    """Verify normalized lookup, session replacement and logout protection."""
    with client.session_transaction() as state:
        state["old"] = True
    form["identifier"] = identifier
    response = client.post("/login", data=form)
    assert response.status_code == 303
    assert response.location == "/account"
    assert db.users.find_one.call_args.args[0] == query
    with client.session_transaction() as state:
        assert dict(state) == {"user_id": str(db.users.find_one.return_value["_id"])}
    page = client.get("/account")
    assert page.status_code == 200
    assert page.cache_control.no_store
    assert "Log out" in page.text
    assert token(page) != form["csrf_token"]
    assert client.get("/login").location == "/account"
    assert client.get("/logout").status_code == 405
    assert client.post("/logout", data=form).status_code == 400
    assert client.get("/account").status_code == 200
    logout = client.post("/logout", data={"csrf_token": token(page)})
    assert logout.status_code == 303
    assert logout.location == "/login"
    with client.session_transaction() as state:
        assert not state
    assert client.get("/account").location == "/login"


def test_unknown_user_and_wrong_password_are_indistinguishable(client, db, form):
    """Keep the login response identical for both credential failures."""
    form["password"] = "incorrect password"
    wrong = client.post("/login", data=form)
    db.users.find_one.return_value = None
    missing = client.post("/login", data=form)
    assert wrong.status_code == missing.status_code == 401
    assert wrong.data == missing.data
    assert form["password"] not in wrong.text
    assert client.get("/account").location == "/login"


@pytest.mark.parametrize(
    "field,value",
    [
        ("csrf_token", ""),
        ("identifier", "  "),
        ("password", ""),
        ("password", "x" * 129),
    ],
)
def test_invalid_login_skips_lookup(client, db, form, field, value):
    """Reject malformed requests before querying the database."""
    form[field] = value
    assert client.post("/login", data=form).status_code == 400
    db.users.find_one.assert_not_called()


def test_database_outage_does_not_sign_in(client, db, form):
    """Keep database failures private and leave the client signed out."""
    db.users.find_one.side_effect = ConnectionFailure("private database details")
    response = client.post("/login", data=form)
    assert response.status_code == 503
    assert "private database details" not in response.text
    assert client.get("/account").location == "/login"


@pytest.mark.parametrize("route", ["/register", "/login"])
def test_head_requests_only_load_forms(client, db, route):
    """A HEAD request must not enter the submission path."""
    response = client.head(route)
    assert response.status_code == 200
    assert not response.data
    db.users.find_one.assert_not_called()
    db.users.insert_one.assert_not_called()
