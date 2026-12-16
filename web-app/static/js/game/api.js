async function requestGameRun() {
    const response = await fetch("/api/runs", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({})
    });

    if (response.status === 401) {
        return requestGuestLevel();
    }

    if (!response.ok) {
        throw new Error("Unable to create a game session.");
    }

    const run = await response.json();

    if (
        !run ||
        typeof run.run_id !== "string" ||
        run.run_id.length === 0 ||
        !isValidLevel(run.level)
    ) {
        throw new Error("Invalid game session.");
    }

    return run;
}

async function requestGuestLevel() {
    const response = await fetch("/api/levels", {
        cache: "no-store"
    });

    if (!response.ok) {
        throw new Error("Unable to retrieve a guest level.");
    }

    const level = await response.json();

    if (!isValidLevel(level)) {
        throw new Error("Invalid generated level.");
    }

    return {
        run_id: null,
        level: level
    };
}

async function submitGameResult(runId, bananaIds) {
    const response = await fetch(
        `/api/runs/${encodeURIComponent(runId)}/result`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                banana_ids: bananaIds
            })
        }
    );

    if (!response.ok) {
        const error = new Error("Unable to save game results.");
        error.status = response.status;
        throw error;
    }

    const data = await response.json();
    const result = data.result;

    if (
        data.run_id !== runId ||
        !result ||
        !Number.isInteger(result.score) ||
        result.score < 0 ||
        !Number.isInteger(result.bananas_collected) ||
        result.bananas_collected !== bananaIds.length ||
        !Number.isInteger(result.xp_awarded) ||
        result.xp_awarded < 0
    ) {
        throw new Error("Invalid game result response.");
    }

    return result;
}