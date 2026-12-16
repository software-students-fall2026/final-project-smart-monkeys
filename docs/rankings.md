# Leaderboard

Open `/leaderboard` to see the top players. Signed-in players also see
their overall position, even if it falls outside the displayed list.

- `GET /api/leaderboard?limit=20` returns a public `leaderboard` array of
  `rank`, `username` and `personal_best`. Omit the limit for 20 players.
  Supply one integer from 1 to 100 or receive 400.
- `GET /api/leaderboard/me` returns the signed-in player's `rank` and
  `personal_best`. Both are null until the first completed game. Guests
  receive 401. A missing player receives 404.

Positions start at one. Equal personal bests are ordered by normalized
username and then user ID, so each player has a distinct rank.
