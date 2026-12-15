# Player statistics

Use the current browser session. Both routes return 401 for guests and 404
for a deleted account. The signed session determines whose data is returned.

- `GET /api/stats` returns `games_played`, `total_bananas`, `total_xp` and
  `personal_best`. A score of zero is valid. A null best means no completed games.
- `GET /api/history?limit=5` returns a `games` array, newest completion first.
  The default is 20 games. Valid limits are 1–100. Each entry includes a
  string `run_id`, `level_id`, `rules_version`, UTC timestamps `started_at`
  and `completed_at`, and a `result` with `score`, `bananas_collected` and
  `xp_awarded`. Invalid limits return 400.
