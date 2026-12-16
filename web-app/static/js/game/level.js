function getPlatformCollisionWidth(width) {
    return width * 0.94 - 32;
}

function isValidPosition(position) {
    return position &&
        Number.isFinite(position.x) &&
        Number.isFinite(position.y);
}

function isValidRectangle(rectangle) {
    return isValidPosition(rectangle) &&
        Number.isFinite(rectangle.w) &&
        Number.isFinite(rectangle.h) &&
        rectangle.w > 0 &&
        rectangle.h > 0;
}

function isValidLevel(level) {
    if (!level) {
        return false;
    }

    if (
        !Number.isFinite(level.width) ||
        level.width <= 0 ||
        !Number.isFinite(level.finish_x) ||
        level.finish_x < 0 ||
        level.finish_x > level.width
    ) {
        return false;
    }

    if (
        !isValidPosition(level.spawn) ||
        level.spawn.x < 0 ||
        level.spawn.x >= level.width ||
        level.spawn.y < 0 ||
        level.spawn.y >= 540 ||
        level.finish_x <= level.spawn.x
    ) {
        return false;
    }

    if (
        !Array.isArray(level.platforms) ||
        level.platforms.length === 0 ||
        !Array.isArray(level.bananas) ||
        !Array.isArray(level.hazards)
    ) {
        return false;
    }

    for (const platform of level.platforms) {
        if (
            !isValidRectangle(platform) ||
            getPlatformCollisionWidth(platform.w) <= 0
        ) {
            return false;
        }
    }

    const bananaIds = new Set();

    for (const banana of level.bananas) {
        if (
            !isValidRectangle(banana) ||
            typeof banana.id !== "string" ||
            banana.id.length === 0 ||
            bananaIds.has(banana.id)
        ) {
            return false;
        }

        bananaIds.add(banana.id);
    }

    for (const hazard of level.hazards) {
        if (!isValidRectangle(hazard)) {
            return false;
        }
    }

    return true;
}