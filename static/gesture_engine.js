/* Pure gesture smoothing, scale-invariant pinch detection, dwell typing, and pad hit-testing. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AirTypeGesture = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  function clamp(val, min, max) {
    return Math.max(min, Math.min(max, val));
  }

  class OneEuroFilter1D {
    constructor(minCutoff = 1.2, beta = 0.08, dCutoff = 1.0) {
      this.minCutoff = minCutoff;
      this.beta = beta;
      this.dCutoff = dCutoff;
      this.xPrev = null;
      this.dxPrev = 0;
      this.tPrev = null;
    }

    static alpha(cutoff, dt) {
      const tau = 1.0 / (2.0 * Math.PI * Math.max(1e-4, cutoff));
      return 1.0 / (1.0 + tau / Math.max(1e-4, dt));
    }

    reset() {
      this.xPrev = null;
      this.dxPrev = 0;
      this.tPrev = null;
    }

    filter(x, timestampSec) {
      if (this.xPrev === null || this.tPrev === null) {
        this.xPrev = x;
        this.dxPrev = 0;
        this.tPrev = timestampSec;
        return x;
      }
      const dt = clamp(timestampSec - this.tPrev, 0.001, 0.25);
      const dx = (x - this.xPrev) / dt;
      const aD = OneEuroFilter1D.alpha(this.dCutoff, dt);
      const edx = aD * dx + (1.0 - aD) * this.dxPrev;
      const cutoff = this.minCutoff + this.beta * Math.abs(edx);
      const a = OneEuroFilter1D.alpha(cutoff, dt);
      const xHat = a * x + (1.0 - a) * this.xPrev;
      this.xPrev = xHat;
      this.dxPrev = edx;
      this.tPrev = timestampSec;
      return xHat;
    }
  }

  class CursorSmoother {
    constructor(opts = {}) {
      this.xMin = opts.xMin ?? 0.14;
      this.xMax = opts.xMax ?? 0.86;
      this.yMin = opts.yMin ?? 0.16;
      this.yMax = opts.yMax ?? 0.84;
      this.deadband = opts.deadband ?? 0.0025;
      this.fx = new OneEuroFilter1D();
      this.fy = new OneEuroFilter1D();
      this.sx = null;
      this.sy = null;
      this.lastPalm = null;
      this.setSensitivity(opts.sensitivity ?? 0.6);
    }

    setSensitivity(sensitivity) {
      const s = clamp(Number(sensitivity) || 0.6, 0.1, 1.0);
      this.sensitivity = s;
      const minCutoff = 0.75 + 1.35 * s;
      const beta = 0.02 + 0.14 * s;
      this.fx.minCutoff = minCutoff;
      this.fy.minCutoff = minCutoff;
      this.fx.beta = beta;
      this.fy.beta = beta;
    }

    reset() {
      this.fx.reset();
      this.fy.reset();
      this.sx = null;
      this.sy = null;
      this.lastPalm = null;
    }

    isPalmSteady(palmCenter) {
      if (!palmCenter) return false;
      if (!this.lastPalm) {
        this.lastPalm = { x: palmCenter.x, y: palmCenter.y };
        return false;
      }
      const delta = Math.hypot(palmCenter.x - this.lastPalm.x, palmCenter.y - this.lastPalm.y);
      this.lastPalm = { x: palmCenter.x, y: palmCenter.y };
      return delta < 0.018;
    }

    update(rawX, rawY, options = {}) {
      const mirrorX = options.mirrorX !== false;
      const freeze = Boolean(options.freeze);
      if (freeze && this.sx !== null && this.sy !== null) {
        return { x: this.sx, y: this.sy };
      }

      const x = mirrorX ? 1.0 - rawX : rawX;
      const y = rawY;
      const spanX = Math.max(0.2, this.xMax - this.xMin);
      const spanY = Math.max(0.2, this.yMax - this.yMin);
      const nx = clamp((x - this.xMin) / spanX, 0.0, 1.0);
      const ny = clamp((y - this.yMin) / spanY, 0.0, 1.0);

      const ts = options.timestampSec ?? (typeof performance !== "undefined" ? performance.now() / 1000 : Date.now() / 1000);
      const fx = clamp(this.fx.filter(nx, ts), 0.0, 1.0);
      const fy = clamp(this.fy.filter(ny, ts), 0.0, 1.0);

      if (this.sx === null || this.sy === null) {
        this.sx = fx;
        this.sy = fy;
        return { x: fx, y: fy };
      }
      if (Math.hypot(fx - this.sx, fy - this.sy) < this.deadband) {
        return { x: this.sx, y: this.sy };
      }
      this.sx = fx;
      this.sy = fy;
      return { x: fx, y: fy };
    }
  }

  class PinchDetector {
    constructor(sensitivity = 0.6, debounceMs = 380) {
      this.isPinched = false;
      this.lastTriggerMs = -10000;
      this.prevRatio = null;
      this.filteredRatio = null;
      this.setSensitivity(sensitivity);
      this.setDebounceMs(debounceMs);
    }

    setSensitivity(sensitivity) {
      const s = clamp(Number(sensitivity) || 0.6, 0.1, 1.0);
      this.pressThreshold = 0.22 + 0.20 * s;
      this.releaseThreshold = this.pressThreshold + 0.14;
    }

    setDebounceMs(ms) {
      this.debounceMs = Math.max(120, Math.round(Number(ms) || 380));
    }

    reset() {
      this.isPinched = false;
      this.prevRatio = null;
      this.filteredRatio = null;
    }

    smoothRatio(rawRatio) {
      if (this.filteredRatio === null) {
        this.filteredRatio = rawRatio;
      } else {
        this.filteredRatio = 0.80 * rawRatio + 0.20 * this.filteredRatio;
      }
      return this.filteredRatio;
    }

    progress(ratio) {
      const openRef = this.releaseThreshold + 0.26;
      if (ratio >= openRef) return 0.0;
      if (ratio <= this.pressThreshold) return 1.0;
      return clamp((openRef - ratio) / Math.max(0.05, openRef - this.pressThreshold), 0.0, 1.0);
    }

    inPrePinchStabilize(ratio, palmSteady = true) {
      if (this.isPinched) return true;
      if (ratio <= this.pressThreshold + 0.09) return true;
      if (palmSteady && this.prevRatio !== null) {
        const closingVel = this.prevRatio - ratio;
        if (ratio <= this.pressThreshold + 0.20 && closingVel > 0.03) {
          return true;
        }
      }
      return false;
    }

    update(ratio, timestampMs) {
      this.prevRatio = ratio;
      if (!this.isPinched) {
        if (ratio <= this.pressThreshold) {
          this.isPinched = true;
          if (timestampMs - this.lastTriggerMs >= this.debounceMs) {
            this.lastTriggerMs = timestampMs;
            return true;
          }
        }
        return false;
      }
      if (ratio >= this.releaseThreshold) {
        this.isPinched = false;
      }
      return false;
    }
  }

  class DwellDetector {
    constructor(dwellMs = 680) {
      this.dwellMs = Math.max(250, dwellMs);
      this.targetId = null;
      this.startMs = 0;
      this.triggeredForCurrentHold = false;
    }

    setDwellMs(ms) {
      this.dwellMs = Math.max(250, Math.round(Number(ms) || 680));
    }

    reset() {
      this.targetId = null;
      this.startMs = 0;
      this.triggeredForCurrentHold = false;
    }

    update(targetId, timestampMs) {
      if (!targetId) {
        this.reset();
        return { triggered: false, progress: 0 };
      }
      if (targetId !== this.targetId) {
        this.targetId = targetId;
        this.startMs = timestampMs;
        this.triggeredForCurrentHold = false;
        return { triggered: false, progress: 0 };
      }
      if (this.triggeredForCurrentHold) {
        return { triggered: false, progress: 1 };
      }
      const elapsed = Math.max(0, timestampMs - this.startMs);
      const progress = clamp(elapsed / this.dwellMs, 0, 1);
      if (elapsed >= this.dwellMs) {
        this.triggeredForCurrentHold = true;
        return { triggered: true, progress: 1 };
      }
      return { triggered: false, progress };
    }
  }

  function extractHandMetrics(landmarks) {
    if (!landmarks || landmarks.length < 21) return null;
    const wrist = landmarks[0];
    const thumbTip = landmarks[4];
    const indexMcp = landmarks[5];
    const indexTip = landmarks[8];
    const middleMcp = landmarks[9];
    const pinkyMcp = landmarks[17];

    const palmLen = Math.hypot(middleMcp.x - wrist.x, middleMcp.y - wrist.y);
    const palmWidth = Math.hypot(pinkyMcp.x - indexMcp.x, pinkyMcp.y - indexMcp.y);
    const handScale = Math.max(0.05, palmLen, palmWidth * 1.25);
    const pinchDist = Math.hypot(thumbTip.x - indexTip.x, thumbTip.y - indexTip.y);
    const pinchRatio = pinchDist / handScale;
    const palmCenter = {
      x: (wrist.x + indexMcp.x + pinkyMcp.x) / 3.0,
      y: (wrist.y + indexMcp.y + pinkyMcp.y) / 3.0,
    };

    return { indexTip, thumbTip, palmCenter, handScale, pinchRatio };
  }

  /**
   * Find the button rect containing normalized (nx, ny) inside a pad of dimensions (width, height),
   * keeping the previously hovered item within a small gutter margin for zero border flicker.
   */
  function hitTestPadRects(nx, ny, width, height, items, currentId = null, gutterPx = 5) {
    if (!items || !items.length || width <= 0 || height <= 0) return null;
    const px = clamp(nx, 0, 1) * width;
    const py = clamp(ny, 0, 1) * height;

    let currentItem = null;
    if (currentId !== null) {
      currentItem = items.find((it) => it.id === currentId) || null;
    }

    for (const item of items) {
      const r = item.rect;
      if (px >= r.left - 1 && px <= r.right + 1 && py >= r.top - 1 && py <= r.bottom + 1) {
        if (currentItem && item.id !== currentItem.id) {
          const inCore =
            px >= r.left + 3 && px <= r.right - 3 && py >= r.top + 3 && py <= r.bottom - 3;
          const cr = currentItem.rect;
          const stillNearCurrent =
            px >= cr.left - gutterPx &&
            px <= cr.right + gutterPx &&
            py >= cr.top - gutterPx &&
            py <= cr.bottom + gutterPx;
          if (!inCore && stillNearCurrent) {
            return currentItem;
          }
        }
        return item;
      }
    }

    if (currentItem) {
      const cr = currentItem.rect;
      if (
        px >= cr.left - gutterPx &&
        px <= cr.right + gutterPx &&
        py >= cr.top - gutterPx &&
        py <= cr.bottom + gutterPx
      ) {
        return currentItem;
      }
    }

    let best = null;
    let bestDist = Infinity;
    for (const item of items) {
      const r = item.rect;
      const cx = (r.left + r.right) * 0.5;
      const cy = (r.top + r.bottom) * 0.5;
      const d = Math.abs(cx - px) + Math.abs(cy - py);
      if (d < bestDist) {
        bestDist = d;
        best = item;
      }
    }
    return best;
  }

  return {
    clamp,
    OneEuroFilter1D,
    CursorSmoother,
    PinchDetector,
    DwellDetector,
    extractHandMetrics,
    hitTestPadRects,
  };
});
