function setupLifecycle(scene) {
    scene.gameEnded = false;
    document.getElementById("pause-button").onclick = () => pauseGame(scene);
    resumeGame(scene);
}

function showOverlay(scene, title, reason, buttonText, action, showStats) {
    const overlay = document.getElementById("game-over-overlay");

    document.getElementById("overlay-title").textContent = title;
    document.getElementById("game-over-reason").textContent = reason;

    document.getElementById("final-score").textContent =
        showStats ? "Score: " + scene.score : "";

    document.getElementById("final-bananas").textContent =
        showStats ? "Bananas collected: " + scene.bananasCollected : "";

    const button = document.getElementById("restart-button");

    document.getElementById("result-status").textContent = "";
    const retry = document.getElementById("retry-result");
    retry.hidden = true;
    retry.onclick = null;
    button.disabled = false;
    button.textContent = buttonText;
    button.onclick = action;

    overlay.hidden = false;
}

function pauseGame(scene) {
    if (scene.gameEnded || scene.gamePaused) {
        return;
    }

    scene.gamePaused = true;
    scene.physics.pause();
    scene.monkeySprite.anims.pause();

    document.getElementById("pause-button").disabled = true;

    showOverlay(scene, "GAME PAUSED", "Take your time!", "Resume Game",
        () => resumeGame(scene), true);
}

function resumeGame(scene) {
    scene.gamePaused = false;
    scene.physics.resume();
    scene.monkeySprite.anims.resume();

    document.getElementById("game-over-overlay").hidden = true;
    document.getElementById("pause-button").disabled = false;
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
            document.getElementById("game-over-overlay").hidden = true;
            scene.scene.restart({ autoStart: true });
        },
        true
    );
    return saveGameResult(scene);
}
