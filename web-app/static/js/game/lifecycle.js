function warnBeforeLeaving(event) {
    event.preventDefault();
    event.returnValue = true;
}

function updateNavigationProtection(scene) {
    const unfinishedGame = scene.hasStarted && !scene.gameEnded;

    const unsavedResult =
        scene.resultSaveState === "saving" ||
        scene.resultSaveState === "unconfirmed";

    if (unfinishedGame || unsavedResult) {
        window.addEventListener("beforeunload", warnBeforeLeaving);
    } else {
        window.removeEventListener("beforeunload", warnBeforeLeaving);
    }
}

function setupLifecycle(scene, autoStart) {
    scene.gameEnded = false;
    scene.gamePaused = false;
    scene.hasStarted = false;
    scene.resultSaveState = "idle";

    updateNavigationProtection(scene);

    const pauseButton = document.getElementById("pause-button");

    pauseButton.onclick = () => {
        pauseGame(scene);
    };

    if (autoStart) {
        resumeGame(scene);
    } else {
        pauseGame(scene, true);
    }
}

function showOverlay(scene, title, reason, buttonText, action, showStats) {
    const overlay = document.getElementById("game-over-overlay");

    document.getElementById("result-status").textContent = "";

    const retryButton = document.getElementById("retry-result-button");

    retryButton.hidden = true;
    retryButton.onclick = null;

    document.getElementById("overlay-title").textContent = title;
    document.getElementById("game-over-reason").textContent = reason;

    document.getElementById("final-score").textContent =
        showStats ? "Score: " + scene.score : "";

    document.getElementById("final-bananas").textContent =
        showStats ? "Bananas collected: " + scene.bananasCollected : "";

    const button = document.getElementById("restart-button");

    button.textContent = buttonText;
    button.onclick = action;

    overlay.hidden = false;
}

function pauseGame(scene, starting = false) {
    if (scene.gameEnded || scene.gamePaused) {
        return;
    }

    scene.gamePaused = true;
    scene.physics.pause();
    scene.monkeySprite.anims.pause();

    document.getElementById("pause-button").disabled = true;

    showOverlay(
        scene,
        starting ? "MONKEY MAYHEM" : "GAME PAUSED",
        starting ? "Collect bananas and avoid obstacles!" : "Take your time!",
        starting ? "Start Game" : "Resume Game",
        () => resumeGame(scene),
        !starting
    );
}

function resumeGame(scene) {
    scene.gamePaused = false;
    scene.hasStarted = true;

    updateNavigationProtection(scene);
    scene.physics.resume();
    scene.monkeySprite.anims.resume();

    document.getElementById("game-over-overlay").hidden = true;
    document.getElementById("pause-button").disabled = false;
}

function saveFinishedRun(scene) {
    const status = document.getElementById("result-status");
    const restartButton = document.getElementById("restart-button");
    const retryButton = document.getElementById("retry-result-button");

    if (!scene.runId) {
        scene.resultSaveState = "guest";
        updateNavigationProtection(scene);
        status.textContent =
            "Guest game - progress is not saved.";
        return;
    }

    const runId = scene.runId;
    const bananaIds = [...scene.collectedBananaIds];

    let saving = false;

    async function save() {
        if (saving) {
            return;
        }

        saving = true;
        scene.resultSaveState = "saving";
        updateNavigationProtection(scene);

        restartButton.disabled = true;
        retryButton.hidden = true;

        status.textContent = "Saving game results...";

        try {
            const result = await submitGameResult(
                runId,
                bananaIds
            );

            scene.score = result.score;
            scene.bananasCollected = result.bananas_collected;

            updateGameHUD({
                score: result.score,
                bananas: result.bananas_collected
            });

            document.getElementById("final-score").textContent =
                "Score: " + result.score;

            document.getElementById("final-bananas").textContent =
                "Bananas collected: " + result.bananas_collected;

            status.textContent =
                "XP earned: " + result.xp_awarded;

            scene.resultSaveState = "saved";
            restartButton.textContent = "Play Again";
        } catch (error) {
            scene.resultSaveState = "unconfirmed";
            console.warn("Could not save results:", error.message);

            const canRetry =
                !error.status ||
                error.status === 408 ||
                error.status === 429 ||
                error.status >= 500;

            if (error.status === 401) {
                status.textContent =
                    "Session expired. Unable to confirm saved progress.";
            } else if (canRetry) {
                status.textContent =
                    "Unable to confirm saved progress. Please retry.";

                retryButton.hidden = false;
            } else {
                status.textContent =
                    "Unable to confirm saved progress. Start a new game.";
            }

            restartButton.textContent = "Play Again";
        } finally {
            saving = false;
            restartButton.disabled = false;

            updateNavigationProtection(scene);
        }
    }

    retryButton.onclick = save;

    save();
}

function endGame(scene, reason, completed = false) {
    if (scene.gameEnded) {
        return;
    }

    scene.gameEnded = true;

    scene.player.body.stop();
    scene.physics.pause();
    scene.monkeySprite.anims.pause();

    document.getElementById("pause-button").disabled = true;

    showOverlay(
        scene,
        completed ? "LEVEL COMPLETE" : "GAME OVER",
        reason,
        "Play Again",
        () => {
            if (scene.resultSaveState === "unconfirmed") {
                const confirmed = window.confirm(
                    "Your result has not been confirmed as saved. " +
                    "Start a new game anyway?"
                );

                if (!confirmed) {
                    return;
                }
            }

            window.removeEventListener("beforeunload", warnBeforeLeaving);

            document.getElementById("game-over-overlay").hidden = true;
            scene.scene.restart({ autoStart: true });
        },
        true
    );

    saveFinishedRun(scene);
}