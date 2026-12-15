# Testing the three Monkey Mayhem services

Run from the repository root using a local Docker engine, Compose with
support for `!override` and `up --wait`, and the web development environment
with pytest installed. The review setup used Compose v5.7.0.

```sh
RUN_APP_TESTS=1 python -m pytest tests/application/test_integration.py -v -s
```

Expect five passes. Without the flag, all five checks skip before Docker
starts. To run one scenario, append `-k test_run_rewards_and_retries`
or `-k test_leaderboard_and_personal_rank`.

## Isolation

Each invocation builds the current web and game engine sources using the
repository's compose.yaml under a temporary mm28 project. It uses generated
test credentials, an empty environment file, unique image tags, a separate
MongoDB volume and a randomly assigned loopback port. The application's
usual port 8080 can stay in use. No additional published database or engine
port is needed. The temporary override changes only the web port.

Pytest removes the temporary project and its volume at teardown and attempts
to remove the two test image tags. An interrupted process may leave resources.
Use the printed mm28 project name and docker compose ls to identify them.
Do not remove volumes from the regular application project.

## Coverage

| Test | Expected behavior |
|---|---|
| Health and level proxy | Flask reports readiness, calls the engine, replays seed 42 and rejects malformed seeds. |
| Authentication and preferences | Registration, username login, settings updates, logout, access denial and email login use HTTP with cookies and form tokens. |
| Access and pickup validation | Anonymous and cross-player submissions fail. Invalid pickups and client totals are rejected without completing the run. |
| Rewards, dashboard and retries | Three pickups earn 30 points and 30 XP. MongoDB and the dashboard reflect one completed game. Identical retries succeed and conflicting submissions return 409 without changing progress or history. |
| Leaderboard and personal rank | Two players complete games with different scores. Public rankings match personal rankings, private fields are excluded, guests cannot access personal ranks and players retain their global rank outside the displayed limit. |

The tests write through the public Flask routes. A read-only check inside
the web container verifies the stored run and computed progress before
and after retries. The dashboard is retrieved through an authenticated
HTTP session to verify XP, personal best, bananas, games played and
recent game history.

Leaderboard checks use separate player accounts and compare public scores
with authenticated personal rankings. The tests identify players by
username so they can share an isolated database without depending on
execution order.

## Limitations

These tests cover HTTP and database integration. They do not drive Phaser,
verify microphone controls, or prove that a real player collected a banana.
The database-only tests in issue #27 cover container recreation separately.

## Troubleshooting

If startup fails, check Docker availability and the Compose version. A 502
from /api/levels can indicate that Flask cannot reach the engine. Confirm
that the web service receives GAME_ENGINE_URL=http://game-engine:5001.
