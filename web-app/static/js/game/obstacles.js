function drawObstacle(scene, x, y, type) {
    const graphic = scene.add.graphics();

    graphic.setPosition(x - 14, y - 15);
    graphic.setDepth(2);

    if (type === "rock") {
        // Mossy jungle rock
        graphic.fillStyle(0x737d70);
        graphic.fillPoints([
            { x: 0, y: 30 },
            { x: 2, y: 13 },
            { x: 10, y: 2 },
            { x: 21, y: 5 },
            { x: 28, y: 18 },
            { x: 28, y: 30 }
        ], true);

        graphic.fillStyle(0x82a84f);
        graphic.fillEllipse(13, 8, 19, 10);

        graphic.fillStyle(0xa5ae98);
        graphic.fillEllipse(9, 19, 7, 10);

    } else if (type === "stump") {
        // Wooden tree stump
        graphic.fillStyle(0x80502e);
        graphic.fillRoundedRect(3, 5, 22, 25, 4);

        graphic.fillStyle(0xb78048);
        graphic.fillRoundedRect(7, 9, 5, 19, 2);

        graphic.fillStyle(0xe2bc80);
        graphic.fillEllipse(14, 6, 24, 12);

        graphic.lineStyle(1, 0x9b693e);
        graphic.strokeEllipse(14, 6, 15, 7);
        graphic.strokeEllipse(14, 6, 7, 3);

        graphic.fillStyle(0x80502e);
        graphic.fillTriangle(0, 30, 7, 20, 10, 30);
        graphic.fillTriangle(18, 30, 22, 20, 28, 30);

    } else {
        // Thorny jungle bush
        graphic.fillStyle(0x315b32);
        graphic.fillEllipse(14, 21, 28, 18);

        graphic.fillStyle(0x527e39);
        graphic.fillTriangle(0, 26, 5, 4, 15, 26);
        graphic.fillTriangle(7, 26, 14, 0, 21, 26);
        graphic.fillTriangle(15, 26, 24, 5, 28, 26);

        graphic.fillStyle(0x91b85b);
        graphic.fillEllipse(10, 23, 13, 8);

        graphic.fillStyle(0xe1c18a);
        graphic.fillTriangle(3, 12, 5, 4, 8, 13);
        graphic.fillTriangle(11, 10, 14, 0, 17, 10);
        graphic.fillTriangle(20, 14, 24, 5, 26, 14);
    }

    return graphic;
}

function createObstacles(scene, hazards) {
    scene.obstacles = scene.physics.add.staticGroup();

    const types = ["rock", "stump", "bush"];

    for (const [index, item] of hazards.entries()) {
        const obstacle = scene.add.rectangle(
            item.x, item.y, item.w, item.h, 0x654321
        );

        obstacle.setAlpha(0);
        obstacle.setDepth(2);

        scene.physics.add.existing(obstacle, true);
        scene.obstacles.add(obstacle);

        const graphic = drawObstacle(
            scene, item.x, item.y, types[index % types.length]
        );

        graphic.setPosition(
            item.x - item.w / 2,
            item.y - item.h / 2
        );

        graphic.setScale(item.w / 28, item.h / 30);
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
