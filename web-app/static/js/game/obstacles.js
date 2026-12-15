function createObstacles(scene, hazards) {
    scene.obstacles = scene.physics.add.staticGroup();

    for (const item of hazards) {
        const obstacle = scene.add.rectangle(
            item.x, item.y, item.w, item.h, 0x654321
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