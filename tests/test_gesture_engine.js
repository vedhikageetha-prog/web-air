const assert = require("node:assert/strict");
const G = require("../static/gesture_engine.js");

function makeHand(indexX, indexY, thumbX, thumbY, scale = 0.25) {
  const lm = Array.from({ length: 21 }, () => ({ x: 0.5, y: 0.5 }));
  lm[0] = { x: 0.5, y: 0.5 + scale }; // wrist
  lm[9] = { x: 0.5, y: 0.5 };         // middle MCP -> palmLen = scale
  lm[5] = { x: 0.42, y: 0.5 };
  lm[17] = { x: 0.58, y: 0.5 };
  lm[4] = { x: thumbX, y: thumbY };
  lm[8] = { x: indexX, y: indexY };
  return lm;
}

// 1. Scale-invariant hand metrics & pinch hysteresis
{
  const openHand = makeHand(0.5, 0.4, 0.35, 0.55, 0.25);
  const mOpen = G.extractHandMetrics(openHand);
  assert(mOpen.pinchRatio > 0.7, "open hand ratio should be high");

  const pinchHand = makeHand(0.5, 0.4, 0.51, 0.41, 0.25);
  const mPinch = G.extractHandMetrics(pinchHand);
  assert(mPinch.pinchRatio < 0.2, "pinched hand ratio should be low");

  const detector = new G.PinchDetector(0.6, 300);
  assert.equal(detector.update(0.8, 1000), false);
  assert.equal(detector.update(0.2, 1100), true, "triggers once on pinch");
  assert.equal(detector.update(0.18, 1200), false, "no repeat while held");
  assert.equal(detector.update(0.38, 1500), false, "hysteresis band holds pinch");
  assert.equal(detector.update(0.7, 1600), false, "release opens pinch");
  assert.equal(detector.update(0.2, 1650), true, "valid second pinch after cooldown");
  assert.equal(detector.update(0.7, 1700), false);
  assert.equal(detector.update(0.2, 1750), false, "blocked inside 300ms cooldown");
}

// 2. Cursor smoother mirrors X, freezes on pre-pinch, and suppresses deadband jitter
{
  const smoother = new G.CursorSmoother({ sensitivity: 0.6 });
  const p1 = smoother.update(0.2, 0.5, { mirrorX: true, timestampSec: 1.0 });
  assert(p1.x > 0.7, "mirrored x=0.2 maps to high pad x");

  const pJitter = smoother.update(0.2004, 0.5004, { mirrorX: true, timestampSec: 1.03 });
  assert.deepEqual(pJitter, p1, "micro-jitter stays locked");

  const pFrozen = smoother.update(0.7, 0.7, { mirrorX: true, freeze: true, timestampSec: 1.06 });
  assert.deepEqual(pFrozen, p1, "freeze keeps reticle steady during pinch curl");
}

// 3. Dwell detector triggers once per steady hold and resets on key change
{
  const dwell = new G.DwellDetector(500);
  assert.equal(dwell.update("k:a:0", 1000).triggered, false);
  const mid = dwell.update("k:a:0", 1250);
  assert(mid.progress >= 0.45 && mid.progress <= 0.55);
  assert.equal(dwell.update("k:a:0", 1520).triggered, true);
  assert.equal(dwell.update("k:a:0", 1700).triggered, false, "only triggers once per hold");
  assert.equal(dwell.update("k:b:1", 1750).progress, 0, "resets when moving to new key");
}

// 4. Pad rect hit testing + edge hysteresis across keyboard & emoji tray
{
  const items = [
    { id: "k:q:0", rect: { left: 10, right: 50, top: 10, bottom: 50 } },
    { id: "k:w:1", rect: { left: 56, right: 96, top: 10, bottom: 50 } },
    { id: "e:🚀:2", rect: { left: 10, right: 50, top: 60, bottom: 100 } },
  ];
  const hitQ = G.hitTestPadRects(0.15, 0.25, 200, 120, items, null, 5);
  assert.equal(hitQ.id, "k:q:0");

  // Gutter at x=53 stays locked on Q instead of flickering to W
  const hitGutter = G.hitTestPadRects(53 / 200, 30 / 120, 200, 120, items, "k:q:0", 5);
  assert.equal(hitGutter.id, "k:q:0");

  // Emoji target inside #airPad
  const hitEmoji = G.hitTestPadRects(30 / 200, 80 / 120, 200, 120, items, null, 5);
  assert.equal(hitEmoji.id, "e:🚀:2");
}

console.log("All gesture_engine.js tests passed!");
