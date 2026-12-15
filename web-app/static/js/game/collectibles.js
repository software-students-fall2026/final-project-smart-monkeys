function preloadCollectibles(scene) {
    scene.load.image(
        "banana",
        "assets/collectibles/Banana.png"
    );
}

function createCollectibles(scene, positions) {
    scene.score = 0;
    scene.bananasCollected = 0;

    updateGameHUD({
        score: scene.score,
        bananas: scene.bananasCollected
    });

    scene.bananas = scene.physics.add.staticGroup();


    for (const {x, y} of positions) {
        const banana = scene.bananas.create(x, y, "banana");

        banana.setDisplaySize(28, 28);
        banana.refreshBody();
    }

    scene.physics.add.overlap(
        scene.player,
        scene.bananas,
        collectBanana,
        null,
        scene
    );
}

function collectBanana(player, banana) {
    if (!banana.active) {
        return;
    }

    banana.disableBody(true, true);

    this.bananasCollected += 1;
    this.score += 10;

    updateGameHUD({
        score: this.score,
        bananas: this.bananasCollected
    });
}