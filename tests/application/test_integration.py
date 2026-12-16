"""Opt-in HTTP tests for the local three-service Monkey Mayhem stack."""

import json
import os
import secrets
import subprocess
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_APP_TESTS") != "1", reason="Set RUN_APP_TESTS=1 to run Compose"
)


@pytest.fixture(scope="module", name="stack")
def application_stack(tmp_path_factory):
    """Build a separate project, using a random host port and fresh database."""
    project = "mm28-" + secrets.token_hex(8)
    directory = tmp_path_factory.mktemp("mm28")
    empty = directory / "empty.env"
    empty.touch()
    override = directory / "ports.yaml"
    override.write_text(
        'services:\n  web-app:\n    ports: !override\n      - "127.0.0.1::5000"\n',
        encoding="utf-8",
    )
    env = os.environ.copy()
    env.pop("GAME_ENGINE_URL", None)
    env.update(
        APP_ENV="testing",
        SECRET_KEY=secrets.token_hex(32),
        MONGO_INITDB_ROOT_USERNAME="test_admin",
        MONGO_INITDB_ROOT_PASSWORD=secrets.token_hex(24),
        MONGO_USERNAME="test_app",
        MONGO_PASSWORD=secrets.token_hex(24),
        MONGO_DB_NAME="mm28_test",
        WEB_APP_IMAGE=f"{project}-web:local",
        GAME_ENGINE_IMAGE=f"{project}-engine:local",
    )
    command = [
        "docker",
        "compose",
        "-p",
        project,
        "--env-file",
        str(empty),
        "-f",
        "compose.yaml",
        "-f",
        str(override),
    ]

    def compose(*args):
        return subprocess.check_output(
            [*command, *args], cwd=ROOT, env=env, text=True
        ).strip()

    print(f"Test project {project}")
    compose("config", "--quiet")
    try:
        compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
        address = compose("port", "web-app", "5000")
        host, port = address.rsplit(":", 1)
        assert host == "127.0.0.1" and port.isdigit()
        yield f"http://{address}", compose
    finally:
        compose("down", "--volumes")
        for key in ("WEB_APP_IMAGE", "GAME_ENGINE_IMAGE"):
            subprocess.run(["docker", "image", "rm", env[key]], check=False)


class TokenParser(HTMLParser):
    """Read the hidden token from a Flask form."""

    token = None

    def handle_starttag(self, tag, attrs):
        """Capture the input irrespective of HTML attribute order."""
        fields = dict(attrs)
        if tag == "input" and fields.get("name") == "csrf_token":
            self.token = fields.get("value")


class DashboardParser(HTMLParser):
    """Extract dashboard statistics and recent game results."""

    def __init__(self):
        super().__init__()
        self.stats = {}
        self.games = []
        self.heading = ""
        self.welcome = ""
        self.tag = None
        self.row = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        """Track dashboard headings, values and game table cells."""
        if tag == "tr":
            self.row = []
        if tag in {"h1", "h3", "strong", "p", "td"}:
            self.tag = tag
            self.text = []

    def handle_data(self, data):
        """Collect text inside the current element."""
        if self.tag:
            self.text.append(data)

    def handle_endtag(self, tag):
        """Associate each statistic with its heading and collect game rows."""
        if tag == "tr":
            if self.row:
                self.games.append(self.row)
            self.row = None
        if tag != self.tag:
            return

        value = " ".join("".join(self.text).split())
        if tag == "h1":
            self.welcome = value
        elif tag == "h3":
            self.heading = value
        elif tag == "strong" and self.heading:
            self.stats[self.heading] = value
            self.heading = ""
        elif tag == "p" and value.startswith("Total XP:"):
            self.stats["Header XP"] = value.split(":", 1)[1].strip()
        elif tag == "td" and self.row is not None:
            self.row.append(value)

        self.tag = None


class Browser:
    """Retain one cookie jar while exercising real HTTP endpoints."""

    def __init__(self, base):
        self.base = base
        self.client = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

    def form(self, path, fields, destination):
        """Load a fresh CSRF token, submit the form and follow its redirect."""
        with self.client.open(self.base + path, timeout=12) as page:
            parser = TokenParser()
            parser.feed(page.read().decode())
        assert parser.token, f"Missing form token at {path}"
        body = urlencode({**fields, "csrf_token": parser.token}).encode()
        target = "/logout" if path == "/account" else path
        with self.client.open(self.base + target, data=body, timeout=12) as page:
            assert page.status == 200
            assert page.url == self.base + destination

    def html(self, path):
        """Retrieve an HTML page using the current authenticated session."""
        with self.client.open(self.base + path, timeout=12) as page:
            assert page.status == 200
            assert page.url == self.base + path
            assert page.headers.get_content_type() == "text/html"
            return page.read().decode()

    def api(self, path, payload=None, *, method=None, status=200):
        """Require the expected HTTP status and a JSON response."""
        request = Request(self.base + path, method=method)
        if payload is not None:
            request.data = json.dumps(payload).encode()
            request.add_header("Content-Type", "application/json")
        try:
            response = self.client.open(request, timeout=12)
        except HTTPError as error:
            response = error
        with response:
            assert response.status == status, f"{path} returned {response.status}"
            return json.load(response)


def new_player(base):
    """Create a distinct account through registration and sign in by username."""
    browser = Browser(base)
    name = "player_" + secrets.token_hex(6)
    account = {
        "username": name,
        "email": f"{name}@example.com",
        "password": secrets.token_urlsafe(18),
    }
    browser.form("/register", account, "/login")
    login = {"identifier": name, "password": account["password"]}
    browser.form("/login", login, "/account")
    return browser, account


def test_health_and_level_proxy(stack):
    """Exercise Flask readiness and both seeded and unseeded engine requests."""
    browser = Browser(stack[0])
    assert browser.api("/health")["status"] == "ok"
    assert browser.api("/ready")["status"] == "ok"
    level = browser.api("/api/levels?seed=42")
    assert level == browser.api("/api/levels?seed=42")
    assert level["seed"] == 42 and level["level_id"] == "level-3-42"
    assert len(level["platforms"]) == 5
    assert len(level["hazards"]) == 2
    assert len({item["id"] for item in level["bananas"]}) == 10
    assert isinstance(browser.api("/api/levels")["seed"], int)
    browser.api("/api/levels?seed=hello", status=400)


def test_authentication_and_preferences(stack):
    """Check default preferences, updates, logout and persistence after email login."""
    browser, account = new_player(stack[0])
    path = "/api/preferences"
    assert browser.api(path) == {
        "microphone_sensitivity": 50,
        "preferred_input_method": "voice",
    }
    browser.api(path, {"microphone_sensitivity": 73}, method="PATCH")
    expected = {"microphone_sensitivity": 73, "preferred_input_method": "keyboard"}
    changes = {"preferred_input_method": "keyboard"}
    assert browser.api(path, changes, method="PUT") == expected
    browser.api(path, {"microphone_sensitivity": 101}, method="PATCH", status=400)
    browser.form("/account", {}, "/login")
    browser.api(path, status=401)
    browser.form(
        "/login",
        {"identifier": account["email"], "password": account["password"]},
        "/account",
    )
    assert browser.api(path) == expected


def test_access_and_pickup_validation(stack):
    """Reject anonymous starts, foreign runs, forged totals and invalid pickups."""
    base = stack[0]
    Browser(base).api("/api/runs", {}, status=401)
    owner, _ = new_player(base)
    other, _ = new_player(base)
    run = owner.api("/api/runs", {}, status=201)
    url = f"/api/runs/{run['run_id']}/result"
    banana = run["level"]["bananas"][0]["id"]
    other.api(url, {"banana_ids": [banana]}, status=404)
    owner.api(url, {"banana_ids": [banana, banana]}, status=400)
    owner.api(url, {"banana_ids": ["unknown"]}, status=400)
    owner.api(url, {"banana_ids": [], "score": 1000}, status=400)
    assert owner.api(url, {"banana_ids": [banana]})["result"]["score"] == 10


READ_BACK = """
import json
import sys
from bson import ObjectId
from data.database import create_client, get_database
from data.progress import get_player_progress
from data.runs import get_run

with create_client() as client:
    db = get_database(client)
    assert db.name == "mm28_test"
    owner = db.users.find_one({"username_normalized": sys.argv[1]}, {"_id": 1})["_id"]
    run = get_run(db, ObjectId(sys.argv[2]), owner)
    fields = ("status", "seed", "level_id", "rules_version", "result")
    print(json.dumps({
        "run": {key: run[key] for key in fields},
        "progress": get_player_progress(db, owner),
    }))
"""


def test_run_rewards_and_retries(stack):
    """Verify that a retry cannot double XP or replace a completed result."""
    base, compose = stack
    browser, account = new_player(base)
    run = browser.api("/api/runs", {"seed": 42}, status=201)
    level = run["level"]
    assert level == browser.api("/api/levels?seed=42")
    ids = [item["id"] for item in level["bananas"][:3]]
    url = f"/api/runs/{run['run_id']}/result"
    rewards = {"bananas_collected": 3, "score": 30, "xp_awarded": 30}
    first = browser.api(url, {"banana_ids": ids})
    assert first == {"run_id": run["run_id"], "result": rewards}

    def stored():
        output = compose(
            "exec",
            "-T",
            "web-app",
            "python",
            "-c",
            READ_BACK,
            account["username"],
            run["run_id"],
        )
        return json.loads(output)

    before = stored()
    assert before["run"] == {
        "status": "completed",
        "seed": 42,
        "level_id": level["level_id"],
        "rules_version": level["rules_version"],
        "result": rewards,
    }
    assert before["progress"] == {
        "games_played": 1,
        "total_bananas": 3,
        "total_xp": 30,
        "personal_best": 30,
    }

    def check_dashboard():
        """Confirm the dashboard reflects the completed run exactly once."""
        dashboard = DashboardParser()
        dashboard.feed(browser.html("/dashboard"))
        dashboard.close()

        assert dashboard.welcome == f"Welcome, {account['username']}!"
        assert dashboard.stats["Personal Best"] == "30"
        assert dashboard.stats["Bananas Collected"] == "3"
        assert dashboard.stats["Games Played"] == "1"

        xp_fields = {"Header XP", "Total XP"} & dashboard.stats.keys()
        assert xp_fields, "Dashboard is missing the XP display"
        for field in xp_fields:
            assert dashboard.stats[field] == "30"

        assert len(dashboard.games) == 1
        assert dashboard.games[0][1:] == ["30", "3"]

    check_dashboard()

    assert browser.api(url, {"banana_ids": ids}) == first
    assert browser.api(url, {"banana_ids": ids[:1]}, status=409)
    assert stored() == before

    check_dashboard()


def test_leaderboard_and_personal_rank(stack):
    """Verify public scores and private global rankings across players."""
    base = stack[0]
    guest = Browser(base)
    first, account_a = new_player(base)
    second, account_b = new_player(base)

    public = "/api/leaderboard"
    personal = "/api/leaderboard/me"

    guest.api(personal, status=401)
    assert first.api(personal) == {"rank": None, "personal_best": None}
    assert second.api(personal) == {"rank": None, "personal_best": None}

    def finish_game(browser, count):
        """Complete a generated game using valid banana identifiers."""
        run = browser.api("/api/runs", {"seed": 42}, status=201)
        bananas = run["level"]["bananas"]
        ids = [item["id"] for item in bananas[:count]]
        url = f"/api/runs/{run['run_id']}/result"
        result = browser.api(url, {"banana_ids": ids})["result"]
        assert result["score"] == count * 10

    finish_game(first, 6)
    finish_game(second, 4)

    rows = guest.api(f"{public}?limit=100")["leaderboard"]

    for position, row in enumerate(rows, start=1):
        assert set(row) == {"rank", "username", "personal_best"}
        assert row["rank"] == position

    players = {row["username"]: row for row in rows}
    assert len(players) == len(rows)

    player_a = players[account_a["username"]]
    player_b = players[account_b["username"]]

    assert player_a["personal_best"] == 60
    assert player_b["personal_best"] == 40
    assert player_a["rank"] < player_b["rank"]

    assert first.api(personal) == {
        "rank": player_a["rank"],
        "personal_best": 60,
    }
    assert second.api(personal) == {
        "rank": player_b["rank"],
        "personal_best": 40,
    }

    top = guest.api(f"{public}?limit=1")["leaderboard"]
    assert top == rows[:1]
    assert player_b not in top
    assert second.api(personal)["rank"] == player_b["rank"]
