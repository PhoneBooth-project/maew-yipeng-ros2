#!/bin/bash
# web/picture.sh [file]   a picture of our copy of the web game with ยายสาย from ROS in it (pictures/bridge-web.png). Page and bridge have to run:
#                         web/start-web.sh and the town with web:=true. The kitten stands at Tha Phae; where the tuk-tuk is, the camera looks.
cd "$(dirname "$0")/.." || exit 1
to=${1:-$PWD/pictures/bridge-web.png}; raw=$PWD/out/web/picture.png
ego-browser nodejs <<EOF || exit 1
const task = await createTaskSpace("bridge picture"), page = task.page("p1");
try {
  await page.goto("http://127.0.0.1:8861/?inspect");
  await page.waitForFunction(() => window.game?.readyAt, undefined, { timeout: 90000 });
  await page.evaluate(() => { game.start(); game.walk(800.2, 0, 62.6, 1.9); });
  await page.waitForFunction(() => game.online.near.some(p => p.name === "ยายสาย · ROS"), undefined, { timeout: 20000 });
  await page.evaluate(() => {   // beside the gate as one comes from the plaza, elsewhere over her shoulder
    const p = game.online.near.find(p => p.name === "ยายสาย · ROS"), s = Math.sin(p.yaw), c = Math.cos(p.yaw), home = Math.hypot(p.x - 806.3, p.z - 60.5) < 4;
    if (home) game.setView([815.6, 2.7, 64.6], [801.6, 1.9, 59.2]); else game.setView([p.x - 8 * s - 3 * c, 3.2, p.z - 8 * c + 3 * s], [p.x + 3 * s, 1.4, p.z + 3 * c]);
  });
  await page.waitForTimeout(8000);
  await page.evaluate(() => game.talk.hush()); await page.waitForTimeout(900);
  console.log(JSON.stringify(await page.evaluate(() => ({ from_ROS: game.online.near.filter(p => p.name.endsWith("ROS")).map(p => p.name + " " + p.x.toFixed(1) + " " + (-p.z).toFixed(1)), errors: window.errors }))));
  await page.screenshot({ path: "$raw" });
} finally { await task.finish({ keep: [] }); }
EOF
magick "$raw" +dither -colors 256 -define png:compression-level=9 "PNG8:$to" && ls -l "$to" | awk '{print int($5 / 1000) " kB"}'
