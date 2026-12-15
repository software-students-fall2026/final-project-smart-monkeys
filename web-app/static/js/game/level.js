const DEFAULT_LEVEL = {
    width: 2600,
    finish_x: 2530,

    spawn: {
        x: 100,
        y: 456
    },

    platforms: [
        { x: 240, y: 510, w: 480, h: 60 },
        { x: 760, y: 510, w: 380, h: 60 },
        { x: 1235, y: 490, w: 390, h: 60 },
        { x: 1730, y: 510, w: 420, h: 60 },
        { x: 2315, y: 480, w: 570, h: 60 }
    ],

    bananas: [
        { x: 250, y: 456 },
        { x: 400, y: 456 },
        { x: 680, y: 456 },
        { x: 880, y: 456 },
        { x: 1150, y: 436 },
        { x: 1350, y: 436 },
        { x: 1650, y: 456 },
        { x: 1850, y: 456 },
        { x: 2150, y: 426 },
        { x: 2450, y: 426 }
    ],

    hazards: [
        { x: 330, y: 465, w: 28, h: 30 },
        { x: 780, y: 465, w: 28, h: 30 },
        { x: 1270, y: 445, w: 28, h: 30 },
        { x: 1770, y: 465, w: 28, h: 30 },
        { x: 2320, y: 435, w: 28, h: 30 }
    ]
};

let activeLevel = DEFAULT_LEVEL;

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

    for (const banana of level.bananas) {
        if (!isValidPosition(banana)) {
            return false;
        }
    }

    for (const hazard of level.hazards) {
        if (!isValidRectangle(hazard)) {
            return false;
        }
    }

    return true;
}

function loadLevel(level) {
    if (!isValidLevel(level)) {
        return false;
    }

    activeLevel = level;

    game.scene.scenes[0].scene.restart({
        autoStart: false
    });

    return true;
}