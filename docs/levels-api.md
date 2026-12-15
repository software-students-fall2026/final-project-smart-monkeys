# Generated levels

Call `GET /api/levels` on the web origin for a random level, or pass
`?seed=42` to replay one. The optional seed is a signed 64-bit decimal
integer. Use JavaScript safe integers when sending seeds from the browser.

The JSON body is the engine level, including `level_id`, `rules_version`,
`seed`, `width`, `finish_x`, `spawn`, `platforms`, `hazards`, and `bananas`.
Keep each banana's `id` with its sprite. Previewing a level does not create
a saved run. Invalid seeds return 400, upstream failures 502 and timeouts 504.

For local development run the engine on port 5001 or set `GAME_ENGINE_URL`.
The browser only needs the Flask web app's address.
