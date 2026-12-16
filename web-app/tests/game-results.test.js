const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const runId = "0123456789abcdef01234567";
const saved = { run_id: runId, result: { score: 10, bananas_collected: 1, xp_awarded: 10 } };
const level = {
    width: 800, finish_x: 700, spawn: { x: 10, y: 20 },
    platforms: [{ x: 10, y: 50, w: 100, h: 30 }], hazards: [], bananas: []
};

function game(...responses) {
    const calls = [];
    const elements = {};
    const element = id => elements[id] ??= {};
    const context = vm.createContext({
        Phaser: { Game: class {} }, AbortSignal,
        document: { getElementById: element },
        async fetch(url, options) {
            calls.push({ url, ...options });
            const [status, body] = responses.shift();
            if (!status) throw new Error("Offline");
            return { status, ok: status < 300, json: async () => body };
        }
    });
    for (const file of ["runs", "level", "lifecycle", "main"]) {
        const src = path.join(__dirname, "../static/js/game", file + ".js");
        vm.runInContext(fs.readFileSync(src, "utf8"), context);
    }
    const scene = {
        runId, collectedBananaIds: ["b1"], score: 999, bananasCollected: 1,
        player: { body: { stop() {} } }, physics: { pause() {} },
        monkeySprite: { anims: { pause() {} } }
    };
    return { context, scene, calls, element };
}

test("start creates a run only on click and uses its supplied level", async () => {
    const { context, scene, calls, element } = game([201, { run_id: runId, level }]);
    scene.runId = null;
    context.initializeLevel = received => assert.equal(received, level);
    context.create.call(scene);
    assert.equal(calls.length, 0);
    await element("restart-button").onclick();
    assert.equal(scene.runId, runId);
    assert.equal(calls[0].url, "/api/runs");
    assert.equal(calls[0].method, "POST");
});

test("only unauthenticated players use the unsaved preview", async () => {
    const { context, scene, calls, element } = game([503], [401], [200, level]);
    await assert.rejects(context.openGameRun());
    scene.runId = (await context.openGameRun()).runId;
    context.endGame(scene, "Fall");
    assert.deepEqual(calls.map(c => c.url), ["/api/runs", "/api/runs", "/api/levels"]);
    assert.match(element("result-status").textContent, /Guest/);
});

for (const completed of [true, false]) {
    test("submit pickups once and display server rewards, completed=" + completed, async () => {
        const { context, scene, calls, element } = game([200, saved]);
        const pending = context.endGame(scene, "End", completed);
        assert.equal(element("restart-button").disabled, true);
        context.endGame(scene, "Duplicate");
        await pending;
        assert.equal(calls.length, 1);
        assert.equal(calls[0].url, "/api/runs/" + runId + "/result");
        assert.deepEqual(JSON.parse(calls[0].body), { banana_ids: ["b1"] });
        assert.equal(element("final-score").textContent, "Score: 10");
        assert.match(element("result-status").textContent, /\+10 XP/);
        assert.equal(element("restart-button").disabled, false);
    });
}

test("retry preserves run and pickups after a lost response", async () => {
    const { context, scene, calls, element } = game([0], [503], [200, saved]);
    await context.endGame(scene, "Fall");
    scene.collectedBananaIds.push("late");
    const retry = element("retry-result");
    assert.equal(retry.hidden, false);
    await retry.onclick();
    await retry.onclick();
    assert.equal(calls.length, 3);
    assert.ok(calls.every(c => c.url === calls[0].url && c.body === calls[0].body));
    assert.equal(retry.hidden, true);
    assert.match(element("result-status").textContent, /Saved/);
});

test("expired sessions and rejected results never show a reward", async () => {
    for (const status of [401, 400, 409]) {
        const { context, scene, element } = game([status]);
        await context.endGame(scene, "Fall");
        assert.match(element("result-status").textContent, /expired|rejected/);
        assert.equal(element("retry-result").hidden, true);
    }
});
