function postGameData(url, data) {
    return fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
        signal: AbortSignal.timeout(15000)
    });
}

async function openGameRun() {
    const response = await postGameData("/api/runs", {});
    if (response.status === 401) {
        const preview = await fetch("/api/levels", { signal: AbortSignal.timeout(15000) });
        if (!preview.ok) throw new Error("Guest level unavailable");
        return { level: await preview.json(), runId: null };
    }
    if (!response.ok) throw new Error("Run unavailable");
    const { level, run_id: runId } = await response.json();
    if (typeof runId !== "string" || !/^[a-f0-9]{24}$/.test(runId)) {
        throw new Error("Invalid run ID");
    }
    return { level, runId };
}

function saveGameResult(scene) {
    const status = document.getElementById("result-status");
    const replay = document.getElementById("restart-button");
    const retry = document.getElementById("retry-result");
    const runId = scene.runId;
    if (!runId) {
        status.textContent = "Guest game. Sign in before playing to earn XP.";
        return;
    }

    // A lost response may already have been recorded. Retry the same run and pickups.
    const pickups = { banana_ids: [...scene.collectedBananaIds] };
    async function submit() {
        replay.disabled = true;
        retry.hidden = true;
        retry.onclick = null;
        status.textContent = "Saving result…";
        try {
            const response = await postGameData("/api/runs/" + runId + "/result", pickups);
            if (response.status === 401) {
                status.textContent = "Session expired. Sign in again to save games.";
                return;
            }
            if (response.status >= 500) throw new Error("Service unavailable");
            if (!response.ok) {
                status.textContent = "Result rejected. Please start a new game.";
                return;
            }
            const { result, run_id } = await response.json();
            if (run_id !== runId || ![result.score, result.bananas_collected, result.xp_awarded]
                .every(value => Number.isSafeInteger(value) && value >= 0)) {
                throw new Error("Invalid result");
            }
            document.getElementById("final-score").textContent = "Score: " + result.score;
            document.getElementById("final-bananas").textContent =
                "Bananas collected: " + result.bananas_collected;
            status.textContent = "Saved! +" + result.xp_awarded + " XP";
        } catch {
            status.textContent = "Couldn’t confirm your result. Retry before playing again.";
            retry.onclick = submit;
            retry.hidden = false;
        } finally {
            replay.disabled = false;
        }
    }
    return submit();
}
