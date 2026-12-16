const config = {
    type: Phaser.AUTO,
    width: 800,
    height: 360,
    parent: "game-container",
    backgroundColor: "#b9dfed",
    physics: {
        default: "arcade",
        arcade: {
            gravity: { y: 800 }
        }
    },
    scene: {
        preload: preload,
        create: create,
        update: update
    }
};

function createPlatform(scene, x, y, width, height) {
    const collisionWidth = getPlatformCollisionWidth(width);

    const platform = scene.add.rectangle(
        x, y, collisionWidth, height, 0x567d46
    );

    scene.physics.add.existing(platform, true);
    decoratePlatform(scene, platform, x, y, width);
    scene.physics.add.collider(scene.player, platform);
}

function preload() {
    this.levelReady = false;
    this.runId = null;
    this.generatedLevel = null;

    preloadMonkeyAnimations(this);
    preloadEnvironment(this);
    preloadCollectibles(this);
}

function showLevelLoadError(scene) {
    scene.levelReady = false;

    document.getElementById("pause-button").disabled = true;
    document.getElementById("restart-button").disabled = false;

    showOverlay(
        scene,
        "LEVEL UNAVAILABLE",
        "Unable to load the generated level. Please try again.",
        "Try Again",
        () => {
            scene.scene.restart({ autoStart: false });
        },
        false
    );
}

async function create(data = {}) {
    document.getElementById("pause-button").disabled = true;

    showOverlay(
        this,
        "MONKEY MAYHEM",
        "Loading level...",
        "Loading...",
        () => {},
        false
    );

    const restartButton = document.getElementById("restart-button");
    restartButton.disabled = true;

    let run;

    try {
        run = await requestGameRun();
    } catch (error) {
        console.warn("Could not start game:", error.message);
        showLevelLoadError(this);
        return;
    }

    const level = run.level;

    this.runId = run.run_id;
    this.generatedLevel = level;

    restartButton.disabled = false;

    createEnvironment(this);

    this.physics.world.setBounds(
        0, 0, level.width, 540, true, true, true, false
    );

    this.player = this.add.rectangle(
        level.spawn.x,
        level.spawn.y,
        32,
        48,
        0x8b5a2b
    );

    this.physics.add.existing(this.player);
    this.player.body.setSize(38, 48, false);
    this.player.body.setCollideWorldBounds(true);

    createMonkeyAnimations(this);

    for (const platform of level.platforms) {
        createPlatform(
            this,
            platform.x,
            platform.y,
            platform.w,
            platform.h
        );
    }

    createCollectibles(this, level.bananas);
    createObstacles(this, level.hazards);

    this.cameras.main.setBounds(
        0, 0, level.width, 540
    );

    this.cameras.main.startFollow(this.player);

    this.cursors = this.input.keyboard.createCursorKeys();

    this.wasLoud =
        inputMethod !== "keyboard" &&
        getVoiceState() === "jump";

    this.inputMethod = inputMethod;
    this.jumpRequestedAt = null;

    setupLifecycle(this, data.autoStart);

    this.levelReady = true;
}

function update(time) {
    if (!this.levelReady) {
        return;
    }

    const keyboardMode = inputMethod === "keyboard";
    const voiceState = getVoiceState();

    const loud = !keyboardMode && voiceState === "jump";

    const keyboardJump = Phaser.Input.Keyboard.JustDown(
        this.cursors.space
    );

    if (this.inputMethod !== inputMethod) {
        this.inputMethod = inputMethod;
        this.wasLoud = loud;
        this.jumpRequestedAt = null;
    }

    if (this.gameEnded || this.gamePaused) {
        this.wasLoud = loud;
        this.jumpRequestedAt = null;
        return;
    }

    const body = this.player.body;

    const walk = keyboardMode
        ? this.cursors.right.isDown
        : voiceState === "walk" || loud;

    const jump = keyboardMode
        ? keyboardJump
        : loud && !this.wasLoud;

    if (jump) {
        this.jumpRequestedAt = time;
    }

    if (
        this.jumpRequestedAt !== null &&
        time - this.jumpRequestedAt > 120
    ) {
        this.jumpRequestedAt = null;
    }

    if (body.blocked.down) {
        if (this.jumpRequestedAt !== null) {
            body.setVelocityX(150);
            body.setVelocityY(-400);
            this.jumpRequestedAt = null;
        } else {
            body.setVelocityX(walk ? 150 : 0);
        }
    }

    this.wasLoud = loud;

    if (this.player.y > 580) {
        endGame(this, "You fell into a gap!");
        return;
    }

    if (
        this.player.x >= this.generatedLevel.finish_x &&
        body.blocked.down
    ) {
        endGame(this, "You reached the end of the jungle!", true);
        return;
    }

    updateMonkeyAnimation(this);
    updateEnvironment(this);
}

const game = new Phaser.Game(config);