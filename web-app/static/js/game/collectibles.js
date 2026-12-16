function preloadCollectibles(scene) {
    scene.load.image(
        "banana",
        "assets/collectibles/Banana.png"
    );
}

function createCollectibles(scene, bananas) {
    scene.score = 0;
    scene.bananasCollected = 0;
    scene.collectedBananaIds = [];
    updateGameHUD({
        score: scene.score,
        bananas: scene.bananasCollected
    });

    scene.bananas = scene.physics.add.staticGroup();

    for (const item of bananas) {
        const banana = scene.bananas.create(
            item.x,
            item.y,
            "banana"
        );

        // Preserve the original banana ID from the game engine.
        banana.bananaId = item.id;

        banana.setDisplaySize(item.w, item.h);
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
    if (this.gameEnded || !banana.active) {
        return;
    }
    this.collectedBananaIds.push(banana.bananaId);
    banana.disableBody(true, true);

    this.bananasCollected += 1;
    this.score += 10;

    updateGameHUD({
        score: this.score,
        bananas: this.bananasCollected
    });
}
