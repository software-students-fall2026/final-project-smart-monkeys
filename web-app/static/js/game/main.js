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

function createPlatform(scene, x, y, width) {
    const collisionWidth = width*0.94 - 32;

    const platform = scene.add.rectangle(
        x, y, collisionWidth, 60, 0x567d46
    );

    scene.physics.add.existing(platform, true);
    decoratePlatform(scene, platform, x, y, width);
    scene.physics.add.collider(scene.player, platform);
}

function preload() {
    preloadMonkeyAnimations(this);
    preloadEnvironment(this);
    preloadCollectibles(this);

// Generate a new random seed for each game.
const seed = crypto.getRandomValues(new Uint32Array(1))[0];

// Remove the previous cached level when restarting.
this.cache.json.remove("generated-level");

// Request the new level from the Flask API.
this.load.json("generated-level", `/api/levels?seed=${seed}`);
}

function create(data = {}) {
    const level = this.cache.json.get("generated-level");

    if (!level ||
        !Array.isArray(level.platforms) ||
        !Array.isArray(level.bananas) ||
        !Array.isArray(level.hazards) ||
        !level.spawn) {
        throw new Error("Generated level unavailable. Check the game-engine API.");
    }

    this.generatedLevel = level;
    console.log("Generated level from API:", level);

    createEnvironment(this);

    this.physics.world.setBounds(
        0, 0, 2600, 540, true, true, true, false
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
        createPlatform(this, platform.x, platform.y, platform.w);
    }

    createCollectibles(this, level.bananas);
    createObstacles(this, level.hazards);
    this.cameras.main.setBounds(0, 0, 2600, 540);
    this.cameras.main.startFollow(this.player);

    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasLoud = false;
    this.inputMethod = this.inputMethod;
    this.jumpRequestedAt = null;

    setupLifecycle(this, data.autoStart);
}

function update(time) {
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
        body.setVelocityX(walk ? 150 : 0);

        if (this.jumpRequestedAt !== null) {
            body.setVelocityX(150);
            body.setVelocityY(-400);
            this.jumpRequestedAt = null;
        }
    }

    this.wasLoud = loud;

    if (this.player.y > 580) {
        endGame(this, "You fell into a gap!");
        return;
    }

    if (this.player.x >= this.generatedLevel.finish_x && body.blocked.down) {
        endGame(this, "You reached the end of the jungle!", true);
        return;
    }

    updateMonkeyAnimation(this);
    updateEnvironment(this);
}

const game = new Phaser.Game(config);