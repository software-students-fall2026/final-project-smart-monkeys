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

    preloadMonkeyAnimations(this);
    preloadEnvironment(this);
    preloadCollectibles(this);
}

function create(data = {}) {
    document.getElementById("pause-button").disabled = true;
    const start = async () => {
        const button = document.getElementById("restart-button");
        button.disabled = true;
        button.textContent = "Loading…";
        let run;
        try {
            run = await openGameRun();
            if (!isValidLevel(run.level)) throw new Error("Invalid level");
        } catch {
            showOverlay(this, "LEVEL UNAVAILABLE", "Unable to load the generated level.",
                "Try Again", start, false);
            return;
        }
        this.runId = run.runId;
        initializeLevel.call(this, run.level);
    };

    showOverlay(this, "MONKEY MAYHEM", "Collect bananas and avoid obstacles!",
        "Start Game", start, false);
    if (data.autoStart) start();
}

function initializeLevel(level) {
    this.generatedLevel = level;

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

    setupLifecycle(this);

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
