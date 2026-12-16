const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const runId = "0123456789abcdef01234567";
const saved = {
    run_id: runId,
    result: { score: 10, bananas_collected: 1, xp_awarded: 10 }
};

const level = {
    level_id: "level-2-42",
    rules_version: "2",
    seed: 42,
    width: 800,
    finish_x: 700,
    spawn: { x: 100, y: 456 },
    platforms: [{ id: "platform-1", x: 400, y: 510, w: 780, h: 60 }],
    hazards: [],
    bananas: [{ id: "b1", x: 200, y: 456, w: 28, h: 28 }]
};

function game(...responses) {
    const calls = [];
    const elements = {};
    const hudUpdates = [];
    const listeners = new Set();
    const element = id => elements[id] ??= {};

    const context = vm.createContext({
        console: { warn() {} },
        window: {
            addEventListener(name, handler) {
                if (name === "beforeunload") listeners.add(handler);
            },
            removeEventListener(name, handler) {
                if (name === "beforeunload") listeners.delete(handler);
            },
            confirm: () => true
        },
        document: { getElementById: element },
        updateGameHUD: data => hudUpdates.push(data),
        async fetch(url, options) {
            calls.push({ url, ...options });
            const [status, body] = responses.shift();
            if (!status) throw new Error("Offline");
            return { status, ok: status >= 200 && status < 300, json: async () => body };
        }
    });

    for (const file of ["level", "api", "lifecycle"]) {
        const src = path.join(__dirname, "../static/js/game", file + ".js");
        vm.runInContext(fs.readFileSync(src, "utf8"), context);
    }

    const scene = {
        runId, collectedBananaIds: ["b1"], score: 999, bananasCollected: 1,
        gameEnded: false, gamePaused: false,
        player: { body: { stop() {} } },
        physics: { pause() {}, resume() {} },
        monkeySprite: { anims: { pause() {}, resume() {} } }
    };

    return { context, scene, calls, element, hudUpdates, listeners };
}

function settle() {
    return new Promise(resolve => setImmediate(resolve));
}

test("create an authenticated game session", async () => {
    const { context, calls } = game([201, { run_id: runId, level }]);
    const run = await context.requestGameRun();
    assert.equal(run.run_id, runId);
    assert.equal(run.level, level);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, "/api/runs");
    assert.equal(calls[0].method, "POST");
});

test("only unauthenticated players use guest levels", async () => {
    const { context, scene, calls, element } = game([503], [401], [200, level]);
    await assert.rejects(context.requestGameRun());
    const run = await context.requestGameRun();
    assert.equal(run.run_id, null);
    assert.equal(run.level, level);
    scene.runId = run.run_id;
    context.endGame(scene, "Fall");
    assert.deepEqual(calls.map(c => c.url), ["/api/runs", "/api/runs", "/api/levels"]);
    assert.match(element("result-status").textContent, /Guest/);
});

test("game remains paused until Start Game is clicked", () => {
    const { context, scene, element } = game();
    context.setupLifecycle(scene, false);
    assert.equal(scene.gamePaused, true);
    assert.equal(element("restart-button").textContent, "Start Game");
    element("restart-button").onclick();
    assert.equal(scene.gamePaused, false);
    assert.equal(element("game-over-overlay").hidden, true);
});

for (const completed of [true, false]) {
    test("submit results once, completed=" + completed, async () => {
        const { context, scene, calls, element, hudUpdates } = game([200, saved]);
        context.endGame(scene, "End", completed);
        assert.equal(element("restart-button").disabled, true);
        context.endGame(scene, "Duplicate");
        await settle();

        assert.equal(calls.length, 1);
        assert.equal(calls[0].url, "/api/runs/" + runId + "/result");
        assert.deepEqual(JSON.parse(calls[0].body), { banana_ids: ["b1"] });
        assert.equal(scene.score, 10);
        assert.equal(scene.bananasCollected, 1);
        assert.equal(hudUpdates[0].score, 10);
        assert.equal(hudUpdates[0].bananas, 1);
        assert.equal(element("final-score").textContent, "Score: 10");
        assert.match(element("result-status").textContent, /XP earned: 10/);
        assert.equal(element("restart-button").disabled, false);
        assert.equal(element("overlay-title").textContent, completed ? "LEVEL COMPLETE" : "GAME OVER");
    });
}

test("retry preserves the original run and pickups", async () => {
    const { context, scene, calls, element } = game([0], [503], [200, saved]);
    context.endGame(scene, "Fall");
    await settle();

    scene.collectedBananaIds.push("late");
    const retry = element("retry-result-button");
    assert.equal(retry.hidden, false);
    await retry.onclick();
    assert.equal(retry.hidden, false);
    await retry.onclick();

    assert.equal(calls.length, 3);
    assert.ok(calls.every(c => c.url === calls[0].url && c.body === calls[0].body));
    assert.equal(retry.hidden, true);
    assert.match(element("result-status").textContent, /XP earned: 10/);
});

test("expired sessions and rejected results do not display XP", async () => {
    for (const status of [401, 400, 409]) {
        const { context, scene, element } = game([status]);
        context.endGame(scene, "Fall");
        await settle();
        assert.doesNotMatch(element("result-status").textContent, /XP earned/);
        assert.equal(element("retry-result-button").hidden, true);
    }
});

test("invalid result responses cannot award XP", async () => {
    const { context, scene, element } = game([200, {
        run_id: runId,
        result: { score: 999, bananas_collected: 99, xp_awarded: 999 }
    }]);
    context.endGame(scene, "Fall");
    await settle();
    assert.doesNotMatch(element("result-status").textContent, /XP earned/);
    assert.equal(element("retry-result-button").hidden, false);
});

test("crossing the finish line works on land and in the air", () => {
    const outcomes = [];
    const context = vm.createContext({
        Phaser: {
            AUTO: 0,
            Game: function () {},
            Input: {
                Keyboard: { JustDown: () => false }
            }
        },
        inputMethod: "keyboard",
        getVoiceState: () => "idle",
        updateMonkeyAnimation() {},
        updateEnvironment() {},
        endGame: (scene, reason, completed = false) => {
            outcomes.push(completed);
        }
    });

    const src = path.join(__dirname, "../static/js/game/main.js");
    vm.runInContext(fs.readFileSync(src, "utf8"), context);

    const scene = {
        levelReady: true,
        gameEnded: false,
        gamePaused: false,
        inputMethod: "keyboard",
        wasLoud: false,
        jumpRequestedAt: null,
        generatedLevel: { finish_x: 2300 },
        cursors: { space: {}, right: { isDown: true } },
        player: {
            x: 2305,
            y: 430,
            body: {
                blocked: { down: true },
                setVelocityX() {}
            }
        }
    };

    context.update.call(scene, 0);
    assert.deepEqual(outcomes, [true]);

    scene.player.body.blocked.down = false;
    scene.player.y = 350;
    context.update.call(scene, 16);
    assert.deepEqual(outcomes, [true, true]);

    scene.player.x = 2200;
    context.update.call(scene, 32);
    assert.deepEqual(outcomes, [true, true]);

    scene.player.y = 600;
    context.update.call(scene, 48);
    assert.deepEqual(outcomes, [true, true, false]);
});

test("navigation is protected only after starting a game", () => {
    const { context, scene, element, listeners } = game();

    context.setupLifecycle(scene, false);
    assert.equal(listeners.size, 0);

    element("restart-button").onclick();
    assert.equal(listeners.size, 1);

    context.pauseGame(scene);
    assert.equal(listeners.size, 1);

    context.resumeGame(scene);
    assert.equal(listeners.size, 1);

    scene.runId = null;
    context.endGame(scene, "Fall");
    assert.equal(listeners.size, 0);
});

test("navigation remains protected until results are saved", async () => {
    const { context, scene, element, listeners } =
        game([503], [200, saved]);

    context.setupLifecycle(scene, true);
    context.endGame(scene, "Fall");

    assert.equal(listeners.size, 1);
    await settle();

    assert.equal(listeners.size, 1);

    await element("retry-result-button").onclick();
    assert.equal(listeners.size, 0);
});

test("restarting with unconfirmed results requires confirmation", async () => {
    const { context, scene, element, listeners } = game([503]);

    let restarts = 0;
    scene.scene = {
        restart() {
            restarts++;
        }
    };

    context.setupLifecycle(scene, true);
    context.endGame(scene, "Fall");
    await settle();

    context.window.confirm = () => false;
    element("restart-button").onclick();

    assert.equal(restarts, 0);
    assert.equal(listeners.size, 1);

    context.window.confirm = () => true;
    element("restart-button").onclick();

    assert.equal(restarts, 1);
    assert.equal(listeners.size, 0);
});

async function microphoneGame(method = "voice", permissionError = null) {
    const elements = {};
    const handlers = {};
    let stoppedTracks = 0;
    let closedContexts = 0;
    let microphoneRequests = 0;

    const element = id => elements[id] ??= {
        disabled: false,
        textContent: "",
        value: "",
        blur() {},
        addEventListener(name, handler) {
            handlers[id + ":" + name] = handler;
        }
    };

    const context = vm.createContext({
        document: { getElementById: element },
        console: { warn() {} },

        navigator: {
            mediaDevices: {
                async getUserMedia() {
                    microphoneRequests++;

                    if (permissionError) {
                        throw permissionError;
                    }

                    return {
                        getTracks: () => [{
                            stop() { stoppedTracks++; }
                        }]
                    };
                }
            }
        },

        AudioContext: function () {
            this.resume = async () => {};
            this.close = async () => { closedContexts++; };
            this.createMediaStreamSource = () => ({
                connect() {}
            });
            this.createAnalyser = () => ({ fftSize: 32 });
        },

        setInterval: () => 1,
        clearInterval() {},

        async fetch() {
            return {
                ok: true,
                status: 200,
                json: async () => ({
                    preferred_input_method: method,
                    microphone_sensitivity: 50
                })
            };
        }
    });

    const src = path.join(
        __dirname, "../static/js/game/microphone.js"
    );

    vm.runInContext(fs.readFileSync(src, "utf8"), context);
    await settle();

    return {
        element,
        context,
        handlers,
        stoppedTracks: () => stoppedTracks,
        closedContexts: () => closedContexts,
        microphoneRequests: () => microphoneRequests
    };
}

test("saved keyboard mode disables microphone access", async () => {
    const { element, handlers, microphoneRequests } =
        await microphoneGame("keyboard");

    assert.equal(element("mic-button").disabled, true);
    assert.equal(element("sensitivity-slider").disabled, true);

    await handlers["mic-button:click"]();

    assert.equal(microphoneRequests(), 0);
});

test("switching to keyboard releases microphone resources", async () => {
    const {
        element, handlers, stoppedTracks,
        closedContexts, microphoneRequests, context
    } = await microphoneGame();

    await handlers["mic-button:click"]();

    assert.equal(microphoneRequests(), 1);
    assert.equal(
        element("mic-button").textContent,
        "Disable Microphone"
    );

    element("input-method").value = "keyboard";
    await handlers["input-method:change"]();

    assert.equal(stoppedTracks(), 1);
    assert.equal(closedContexts(), 1);
    assert.equal(element("volume").textContent, "0");
    assert.equal(context.getVoiceState(), "idle");
    assert.equal(element("mic-button").disabled, true);

    element("input-method").value = "voice";
    await handlers["input-method:change"]();

    assert.equal(element("mic-button").disabled, false);
    assert.equal(microphoneRequests(), 1);
});

test("denied microphone permission displays an inline error", async () => {
    const error = new Error("Permission denied");
    error.name = "NotAllowedError";

    const { element, handlers } =
        await microphoneGame("voice", error);

    await handlers["mic-button:click"]();

    assert.match(
        element("microphone-status").textContent,
        /Microphone access denied/
    );

    assert.equal(element("mic-button").disabled, false);
    assert.equal(element("input-method").disabled, false);

    element("input-method").value = "keyboard";
    await handlers["input-method:change"]();

    assert.equal(element("microphone-status").textContent, "");
});