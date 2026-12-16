# Saving a run

The signed-in player starts a run before playing. Send JSON on the web origin.
The level and run ID are returned together. Supply an optional integer seed
or send an empty object for a random level.

```js
async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body)
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

const {run_id, level} = await post("/api/runs", {});
const collected = new Set();
// On pickup, call collected.add(banana.id) using the ID from level.bananas.
// At game over, call finish() and show the returned result.
const finish = () => post("/api/runs/" + run_id + "/result", {
  banana_ids: [...collected]
});
```

A successful submission returns `run_id` and a `result` containing `score`,
`bananas_collected` and `xp_awarded`. Only the server computes totals.
Unknown or duplicate pickup IDs return 400. The server checks membership,
not whether the player actually reached the banana. Missing or foreign runs
return 404. Repeating the same totals is safe. A changed result or stale
level version returns 409. Authentication is required (401).

This API uses the login session, the level client and the scoring module.
