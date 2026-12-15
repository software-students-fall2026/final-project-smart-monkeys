function createObstacles(scene, positions) {
    scene.obstacles = scene.physics.add.staticGroup();

    for (const {x, y, w, h} of positions) {
        const obstacle = scene.add.rectangle(
            x, y, w, h, 0x654321
        );

        obstacle.setStrokeStyle(2, 0x352415);
        obstacle.setDepth(2);

        scene.physics.add.existing(obstacle, true);
        scene.obstacles.add(obstacle);
    }

    scene.physics.add.overlap(
        scene.player,
        scene.obstacles,
        hitObstacle,
        null,
        scene
    );
}

function hitObstacle(player, obstacle) {
    endGame(this, "You hit an obstacle!");
}