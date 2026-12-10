(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const G = window.AirTypeGesture;

  const titleInput = $("noteTitle");
  const contentInput = $("noteContent");
  const airPad = $("airPad");
  const keyboardEl = $("keyboard");
  const padOverlay = $("padOverlay");
  const padCtx = padOverlay.getContext("2d");
  const trackpadSurface = $("trackpadSurface");
  const trackpadDot = $("trackpadDot");
  const trackpadStatus = $("trackpadStatus");
  const fingerTrackpad = $("fingerTrackpad");

  const ALPHA_ROWS = [
    ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"],
    ["a", "s", "d", "f", "g", "h", "j", "k", "l"],
    [
      { key: "⇧", label: "⇧", cls: "special" },
      "z",
      "x",
      "c",
      "v",
      "b",
      "n",
      "m",
      { key: "⌫", label: "⌫", cls: "special" },
    ],
    [
      { key: "LAYOUT_123", label: "123", cls: "special" },
      { key: "CAPS", label: "Caps", cls: "special" },
      { key: "😊", label: "😊", cls: "special emoji-key" },
      { key: "space", label: "SPACE", cls: "space-key" },
      { key: ".", label: ".", cls: "special" },
      { key: ",", label: ",", cls: "special" },
      { key: "enter", label: "↵", cls: "special enter-key" },
    ],
  ];

  const SYMBOL_ROWS = [
    ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
    ["@", "#", "$", "%", "&", "-", "+", "(", ")"],
    [
      "_",
      '"',
      "'",
      ":",
      ";",
      "!",
      "?",
      "/",
      { key: "⌫", label: "⌫", cls: "special" },
    ],
    [
      { key: "LAYOUT_123", label: "ABC", cls: "special" },
      { key: "CAPS", label: "Caps", cls: "special" },
      { key: "✨", label: "✨", cls: "special emoji-key" },
      { key: "space", label: "SPACE", cls: "space-key" },
      { key: ".", label: ".", cls: "special" },
      { key: "=", label: "=", cls: "special" },
      { key: "enter", label: "↵", cls: "special enter-key" },
    ],
  ];

  let activeId = null;
  let saveTimer = null;
  let hands = null;
  let stream = null;
  let rafId = null;
  let cameraOn = false;
  let processingFrame = false;
  let consecutiveFrameErrors = 0;

  let shift = false;
  let capsLock = false;
  let layoutMode = "alpha";
  let airTriggerMode = "pinch"; // "pinch" | "dwell"
  let mirrorCameraX = true;
  let soundEnabled = false;
  let audioCtx = null;
  let storageMode = "detecting"; // "flask" | "local"
  const LOCAL_NOTES_KEY = "airtype_studio.notes.v1";
  const memoryNotes = new Map();
  let hoveredEl = null;
  let hoveredId = null;
  let padItemsCache = [];

  const HAND_CONNECTIONS = [
    [0, 1], [1, 2], [2, 3], [3, 4],
    [0, 5], [5, 6], [6, 7], [7, 8],
    [5, 9], [9, 10], [10, 11], [11, 12],
    [9, 13], [13, 14], [14, 15], [15, 16],
    [13, 17], [17, 18], [18, 19], [19, 20],
    [0, 17],
  ];

  const smoother = new G.CursorSmoother({ sensitivity: 0.6 });
  const pinchDetector = new G.PinchDetector(0.6, 380);
  const dwellDetector = new G.DwellDetector(680);

  const reticle = {
    visible: false,
    targetX: 0.5,
    targetY: 0.5,
    drawX: 0.5,
    drawY: 0.5,
    progress: 0,
    pinched: false,
    pulseAlpha: 0,
    animRaf: null,
  };

  function toast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => t.classList.remove("show"), 2300);
  }

  function effectiveUpper() {
    return Boolean(capsLock ^ shift);
  }

  function renderKeyboard() {
    const rows = layoutMode === "symbols" ? SYMBOL_ROWS : ALPHA_ROWS;
    const upper = effectiveUpper();
    keyboardEl.innerHTML = "";

    for (const row of rows) {
      const rowEl = document.createElement("div");
      rowEl.className = "key-row";
      for (const spec of row) {
        const btn = document.createElement("button");
        btn.type = "button";
        if (typeof spec === "string") {
          const isAlpha = layoutMode === "alpha" && /^[a-z]$/.test(spec);
          btn.dataset.key = spec;
          btn.textContent = isAlpha ? (upper ? spec.toUpperCase() : spec.toLowerCase()) : spec;
        } else {
          btn.dataset.key = spec.key;
          btn.textContent = spec.label;
          if (spec.cls) btn.className = spec.cls;
          if (spec.key === "⇧" && shift) btn.classList.add("active-mod");
          if (spec.key === "CAPS" && capsLock) btn.classList.add("active-mod");
        }
        rowEl.appendChild(btn);
      }
      keyboardEl.appendChild(rowEl);
    }

    $("layoutToggleBtn").textContent = layoutMode === "symbols" ? "ABC" : "123";
    refreshPadCache();
  }

  function refreshModifierVisuals() {
    const upper = effectiveUpper();
    keyboardEl.querySelectorAll("button[data-key]").forEach((btn) => {
      const k = btn.dataset.key;
      if (layoutMode === "alpha" && /^[a-z]$/.test(k)) {
        btn.textContent = upper ? k.toUpperCase() : k.toLowerCase();
      } else if (k === "⇧") {
        btn.classList.toggle("active-mod", shift);
      } else if (k === "CAPS") {
        btn.classList.toggle("active-mod", capsLock);
      }
    });
  }

  function refreshPadCache() {
    const padRect = airPad.getBoundingClientRect();
    padOverlay.width = Math.max(1, Math.round(padRect.width));
    padOverlay.height = Math.max(1, Math.round(padRect.height));

    const buttons = Array.from(airPad.querySelectorAll("[data-key], [data-emoji]"));
    padItemsCache = buttons.map((btn, idx) => {
      const r = btn.getBoundingClientRect();
      return {
        id: btn.dataset.key ? `k:${btn.dataset.key}:${idx}` : `e:${btn.dataset.emoji}:${idx}`,
        el: btn,
        rect: {
          left: r.left - padRect.left,
          right: r.right - padRect.left,
          top: r.top - padRect.top,
          bottom: r.bottom - padRect.top,
        },
      };
    });
  }

  function updateCounts() {
    const s = contentInput.value.trim();
    $("wordCount").textContent = s ? s.split(/\s+/).length : 0;
    $("charCount").textContent = contentInput.value.length;
  }

  function insertText(text) {
    const start = contentInput.selectionStart ?? contentInput.value.length;
    const end = contentInput.selectionEnd ?? contentInput.value.length;
    contentInput.setRangeText(text, start, end, "end");
    contentInput.focus();
    updateCounts();
    scheduleSave();
  }

  function playTapSound(isPress = true) {
    if (!soundEnabled) return;
    const AudioCtor = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtor) return;
    try {
      if (!audioCtx) audioCtx = new AudioCtor();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = "sine";
      osc.frequency.value = isPress ? 540 : 420;
      gain.gain.setValueAtTime(0.035, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 0.045);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.05);
    } catch (_) {}
  }

  function flashButton(btn) {
    if (!btn) return;
    btn.classList.add("pressed");
    setTimeout(() => btn.classList.remove("pressed"), 140);
  }

  function activatePadElement(el) {
    if (!el) return;
    flashButton(el);
    playTapSound(true);
    if (el.dataset.emoji) {
      insertText(el.dataset.emoji);
      return;
    }
    if (el.dataset.key) {
      pressKey(el.dataset.key);
    }
  }

  function pressKey(k) {
    if (k === "⇧") {
      shift = !shift;
      refreshModifierVisuals();
      return;
    }
    if (k === "CAPS") {
      capsLock = !capsLock;
      refreshModifierVisuals();
      toast(capsLock ? "Caps Lock on" : "Caps Lock off");
      return;
    }
    if (k === "LAYOUT_123") {
      layoutMode = layoutMode === "alpha" ? "symbols" : "alpha";
      shift = false;
      renderKeyboard();
      return;
    }
    if (k === "space") {
      insertText(" ");
    } else if (k === "enter") {
      insertText("\n");
    } else if (k === "⌫") {
      const a = contentInput.selectionStart ?? contentInput.value.length;
      const b = contentInput.selectionEnd ?? contentInput.value.length;
      if (a !== b) {
        contentInput.setRangeText("", a, b, "end");
      } else if (a > 0) {
        contentInput.setRangeText("", a - 1, a, "end");
      }
      contentInput.focus();
      updateCounts();
      scheduleSave();
    } else {
      const isAlpha = /^[a-z]$/.test(k);
      const out = isAlpha ? (effectiveUpper() ? k.toUpperCase() : k.toLowerCase()) : k;
      insertText(out);
    }

    if (shift) {
      shift = false;
      refreshModifierVisuals();
    }
  }

  function setHoveredPadItem(item) {
    const nextEl = item ? item.el : null;
    if (hoveredEl && hoveredEl !== nextEl) {
      hoveredEl.classList.remove("hovered");
    }
    hoveredEl = nextEl;
    hoveredId = item ? item.id : null;
    if (hoveredEl) {
      hoveredEl.classList.add("hovered");
    }
  }

  function clearHoveredPadItem() {
    setHoveredPadItem(null);
  }

  function setReticle(visible, nx = 0.5, ny = 0.5, progress = 0, pinched = false) {
    const wasVisible = reticle.visible;
    reticle.visible = visible;
    reticle.targetX = G.clamp(nx, 0, 1);
    reticle.targetY = G.clamp(ny, 0, 1);
    reticle.progress = G.clamp(progress, 0, 1);
    reticle.pinched = pinched;
    if (visible && !wasVisible) {
      reticle.drawX = reticle.targetX;
      reticle.drawY = reticle.targetY;
    }
    ensureReticleAnim();
  }

  function triggerReticlePulse() {
    reticle.pulseAlpha = 1.0;
    ensureReticleAnim();
  }

  function ensureReticleAnim() {
    if (reticle.animRaf !== null) return;
    const tick = () => {
      reticle.animRaf = null;
      let needsMore = false;
      if (reticle.visible) {
        const dx = reticle.targetX - reticle.drawX;
        const dy = reticle.targetY - reticle.drawY;
        if (Math.hypot(dx, dy) > 0.001) {
          reticle.drawX += dx * 0.48;
          reticle.drawY += dy * 0.48;
          needsMore = true;
        } else {
          reticle.drawX = reticle.targetX;
          reticle.drawY = reticle.targetY;
        }
        needsMore = true;
      }
      if (reticle.pulseAlpha > 0.02) {
        reticle.pulseAlpha = Math.max(0, reticle.pulseAlpha - 0.1);
        needsMore = true;
      } else {
        reticle.pulseAlpha = 0;
      }

      drawReticleOverlay();
      if (needsMore) {
        reticle.animRaf = requestAnimationFrame(tick);
      }
    };
    reticle.animRaf = requestAnimationFrame(tick);
  }

  function drawReticleOverlay() {
    const w = padOverlay.width;
    const h = padOverlay.height;
    padCtx.clearRect(0, 0, w, h);
    if (!reticle.visible && reticle.pulseAlpha <= 0) return;

    const cx = reticle.drawX * w;
    const cy = reticle.drawY * h;
    const color = reticle.pinched ? "#16a34a" : "#7357e8";

    if (reticle.pulseAlpha > 0) {
      padCtx.save();
      padCtx.globalAlpha = reticle.pulseAlpha * 0.45;
      padCtx.fillStyle = "#21b68b";
      padCtx.beginPath();
      padCtx.arc(cx, cy, 22, 0, Math.PI * 2);
      padCtx.fill();
      padCtx.restore();
    }

    if (reticle.visible) {
      const radius = 14 - 4 * reticle.progress;
      padCtx.strokeStyle = reticle.pinched ? "rgba(22, 163, 74, 0.45)" : "rgba(115, 87, 232, 0.35)";
      padCtx.lineWidth = 2;
      padCtx.beginPath();
      padCtx.arc(cx, cy, radius, 0, Math.PI * 2);
      padCtx.stroke();

      if (reticle.progress > 0.03) {
        padCtx.strokeStyle = reticle.progress >= 0.99 ? "#16a34a" : "#21b68b";
        padCtx.lineWidth = 3;
        padCtx.lineCap = "round";
        padCtx.beginPath();
        padCtx.arc(cx, cy, radius, -Math.PI / 2, -Math.PI / 2 + reticle.progress * Math.PI * 2);
        padCtx.stroke();
      }

      padCtx.fillStyle = color;
      padCtx.strokeStyle = "#ffffff";
      padCtx.lineWidth = 2;
      padCtx.beginPath();
      padCtx.arc(cx, cy, 5.2, 0, Math.PI * 2);
      padCtx.fill();
      padCtx.stroke();
    }
  }

  // Direct finger touch / pointer-slide typing on #airPad without stealing editor focus
  let padPointerId = null;

  function itemAtClientPoint(clientX, clientY) {
    const padRect = airPad.getBoundingClientRect();
    const nx = G.clamp((clientX - padRect.left) / Math.max(1, padRect.width), 0, 1);
    const ny = G.clamp((clientY - padRect.top) / Math.max(1, padRect.height), 0, 1);
    return {
      nx,
      ny,
      item: G.hitTestPadRects(nx, ny, padRect.width, padRect.height, padItemsCache, hoveredId, 4),
    };
  }

  airPad.addEventListener("pointerdown", (e) => {
    const targetBtn = e.target.closest("[data-key], [data-emoji]");
    if (!targetBtn) return;
    e.preventDefault();
    refreshPadCache();
    padPointerId = e.pointerId;
    try {
      airPad.setPointerCapture(e.pointerId);
    } catch (_) {}
    const res = itemAtClientPoint(e.clientX, e.clientY);
    setHoveredPadItem(res.item || padItemsCache.find((it) => it.el === targetBtn) || null);
    setReticle(true, res.nx, res.ny, 0.4, false);
  });

  airPad.addEventListener("pointermove", (e) => {
    if (padPointerId !== e.pointerId) return;
    const res = itemAtClientPoint(e.clientX, e.clientY);
    const padRect = airPad.getBoundingClientRect();
    const inside =
      e.clientX >= padRect.left - 12 &&
      e.clientX <= padRect.right + 12 &&
      e.clientY >= padRect.top - 12 &&
      e.clientY <= padRect.bottom + 12;
    if (!inside) {
      clearHoveredPadItem();
      setReticle(false);
      return;
    }
    setHoveredPadItem(res.item);
    setReticle(true, res.nx, res.ny, 0.4, false);
  });

  function finishPadPointer(e, commit) {
    if (padPointerId !== e.pointerId) return;
    padPointerId = null;
    try {
      airPad.releasePointerCapture(e.pointerId);
    } catch (_) {}
    if (commit && hoveredEl) {
      triggerReticlePulse();
      activatePadElement(hoveredEl);
    }
    clearHoveredPadItem();
    if (!cameraOn) {
      setReticle(false);
    }
  }

  airPad.addEventListener("pointerup", (e) => finishPadPointer(e, true));
  airPad.addEventListener("pointercancel", (e) => finishPadPointer(e, false));

  // Dedicated Finger Touchpad surface steering the pad reticle 1:1
  let tpState = null;

  function updateTrackpadFromEvent(e) {
    const rect = trackpadSurface.getBoundingClientRect();
    const nx = G.clamp((e.clientX - rect.left) / Math.max(1, rect.width), 0, 1);
    const ny = G.clamp((e.clientY - rect.top) / Math.max(1, rect.height), 0, 1);
    trackpadDot.style.left = `${nx * 100}%`;
    trackpadDot.style.top = `${ny * 100}%`;

    const padRect = airPad.getBoundingClientRect();
    const hit = G.hitTestPadRects(nx, ny, padRect.width, padRect.height, padItemsCache, hoveredId, 5);
    setHoveredPadItem(hit);
    setReticle(true, nx, ny, 0.25, false);

    if (hit) {
      const label = hit.el.textContent.trim();
      trackpadStatus.textContent = `Aiming: ${label} · Release or tap pad to type`;
    } else {
      trackpadStatus.textContent = "Slide finger to aim across keys";
    }
    return hit;
  }

  trackpadSurface.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    refreshPadCache();
    trackpadSurface.classList.add("active");
    try {
      trackpadSurface.setPointerCapture(e.pointerId);
    } catch (_) {}
    const hit = updateTrackpadFromEvent(e);
    tpState = {
      pointerId: e.pointerId,
      startX: e.clientX,
      startY: e.clientY,
      startAt: performance.now(),
      moved: false,
      lastHit: hit,
    };
  });

  trackpadSurface.addEventListener("pointermove", (e) => {
    if (!tpState || tpState.pointerId !== e.pointerId) return;
    if (Math.hypot(e.clientX - tpState.startX, e.clientY - tpState.startY) > 10) {
      tpState.moved = true;
    }
    tpState.lastHit = updateTrackpadFromEvent(e);
  });

  function finishTrackpadPointer(e, commit) {
    if (!tpState || tpState.pointerId !== e.pointerId) return;
    const targetHit = tpState.lastHit;
    tpState = null;
    trackpadSurface.classList.remove("active");
    try {
      trackpadSurface.releasePointerCapture(e.pointerId);
    } catch (_) {}

    if (commit && targetHit) {
      triggerReticlePulse();
      activatePadElement(targetHit.el);
      trackpadStatus.textContent = `Typed "${targetHit.el.textContent.trim()}"`;
    }
    clearHoveredPadItem();
    if (!cameraOn) {
      setReticle(false);
    }
  }

  trackpadSurface.addEventListener("pointerup", (e) => finishTrackpadPointer(e, true));
  trackpadSurface.addEventListener("pointercancel", (e) => finishTrackpadPointer(e, false));

  document.querySelectorAll("[data-tp-key]").forEach((btn) => {
    btn.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      flashButton(btn);
      pressKey(btn.dataset.tpKey);
    });
  });

  // Formatting, editor counters, & local SavedNotes CRUD
  $("clearBtn").onclick = () => {
    if (!contentInput.value) return;
    contentInput.value = "";
    updateCounts();
    scheduleSave();
    contentInput.focus();
  };
  $("bulletBtn").onclick = () => insertText("\n• ");
  $("dateBtn").onclick = () => insertText(new Date().toLocaleDateString());

  document.querySelectorAll("[data-wrap]").forEach((b) => {
    b.onclick = () => {
      const mark = b.dataset.wrap;
      const a = contentInput.selectionStart ?? 0;
      const z = contentInput.selectionEnd ?? 0;
      const selected = contentInput.value.slice(a, z);
      contentInput.setRangeText(mark + selected + mark, a, z, a === z ? "end" : "select");
      if (a === z) {
        contentInput.setSelectionRange(a + mark.length, a + mark.length);
      }
      contentInput.focus();
      updateCounts();
      scheduleSave();
    };
  });

  contentInput.addEventListener("input", () => {
    updateCounts();
    scheduleSave();
  });
  titleInput.addEventListener("input", scheduleSave);

  function readLocalNotes() {
    try {
      const raw = window.localStorage.getItem(LOCAL_NOTES_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (_) {
      return Object.fromEntries(memoryNotes.entries());
    }
  }

  function writeLocalNotes(notesMap) {
    memoryNotes.clear();
    Object.entries(notesMap).forEach(([k, v]) => memoryNotes.set(k, v));
    try {
      window.localStorage.setItem(LOCAL_NOTES_KEY, JSON.stringify(notesMap));
    } catch (_) {}
  }

  function setStorageBanner(mode) {
    storageMode = mode;
    const titleEl = $("storageTitle");
    const subEl = $("storageSubtitle");
    if (!titleEl || !subEl) return;
    if (mode === "flask") {
      titleEl.textContent = "Local workspace";
      subEl.textContent = "Saved to SavedNotes/";
    } else {
      titleEl.textContent = "Browser workspace";
      subEl.textContent = "Saved locally in browser";
    }
  }

  async function detectStorageBackend() {
    const isGitHubPages = window.location.hostname.endsWith("github.io");
    if (isGitHubPages || window.location.protocol === "file:") {
      setStorageBanner("local");
      return;
    }
    try {
      const r = await fetch("/api/notes", { method: "GET" });
      const ct = r.headers.get("content-type") || "";
      if (r.ok && ct.includes("application/json")) {
        setStorageBanner("flask");
        return;
      }
    } catch (_) {}
    setStorageBanner("local");
  }

  function scheduleSave() {
    $("saveState").textContent = "Unsaved changes";
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      if (activeId) saveNote(true);
    }, 1300);
  }

  async function saveNote(quiet = false) {
    const title = titleInput.value.trim() || "Untitled note";
    const content = contentInput.value;
    if (storageMode === "detecting") {
      await detectStorageBackend();
    }

    if (storageMode === "local") {
      const id = activeId || (typeof crypto !== "undefined" && crypto.randomUUID ? crypto.randomUUID() : `note-${Date.now()}`);
      const updated = new Date().toISOString();
      const map = readLocalNotes();
      map[id] = { id, title, content, updated };
      writeLocalNotes(map);
      activeId = id;
      $("saveState").textContent = "Saved in browser";
      await loadNotes();
      if (!quiet) toast("Note saved locally in your browser");
      return;
    }

    const payload = { id: activeId, title, content };
    try {
      const r = await fetch("/api/notes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!r.ok) throw Error("Save rejected");
      const d = await r.json();
      activeId = d.id;
      $("saveState").textContent = "Saved just now";
      await loadNotes();
      if (!quiet) toast("Note saved to SavedNotes/");
    } catch (_) {
      setStorageBanner("local");
      await saveNote(quiet);
    }
  }

  $("saveBtn").onclick = () => saveNote(false);

  $("exportBtn").onclick = async () => {
    const title = (titleInput.value.trim() || "Untitled_note").replace(/[\\/:*?"<>|]+/g, "_");
    const blob = new Blob([contentInput.value], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${title}.txt`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    toast(`Exported ${title}.txt`);
  };

  function renderNotesList(notes) {
    $("noteCount").textContent = notes.length;
    const list = $("notesList");
    list.innerHTML = "";
    if (!notes.length) {
      list.innerHTML = '<div class="empty-list">Your saved notes will appear here.</div>';
      return;
    }
    notes.forEach((n) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "note-item" + (n.id === activeId ? " selected" : "");
      b.textContent = "▤  " + n.title;
      b.title = n.title;
      b.onclick = () => openNote(n.id);
      list.appendChild(b);
    });
  }

  async function loadNotes() {
    if (storageMode === "detecting") {
      await detectStorageBackend();
    }
    if (storageMode === "local") {
      const notes = Object.values(readLocalNotes()).sort((a, b) =>
        String(b.updated || "").localeCompare(String(a.updated || ""))
      );
      renderNotesList(notes);
      return;
    }
    try {
      const r = await fetch("/api/notes");
      if (!r.ok) throw Error();
      const notes = await r.json();
      renderNotesList(notes);
    } catch (_) {
      setStorageBanner("local");
      await loadNotes();
    }
  }

  async function openNote(id) {
    if (storageMode === "local") {
      const n = readLocalNotes()[id];
      if (!n) {
        toast("Could not open note");
        return;
      }
      activeId = n.id;
      titleInput.value = n.title;
      contentInput.value = n.content;
      updateCounts();
      $("saveState").textContent = "Saved note";
      loadNotes();
      return;
    }
    try {
      const r = await fetch("/api/notes/" + encodeURIComponent(id));
      if (!r.ok) throw Error();
      const n = await r.json();
      activeId = n.id;
      titleInput.value = n.title;
      contentInput.value = n.content;
      updateCounts();
      $("saveState").textContent = "Saved note";
      loadNotes();
    } catch (_) {
      toast("Could not open note");
    }
  }

  function newNote() {
    activeId = null;
    titleInput.value = "";
    contentInput.value = "";
    updateCounts();
    $("saveState").textContent = "New note";
    loadNotes();
    titleInput.focus();
  }

  $("newNoteBtn").onclick = newNote;
  $("deleteBtn").onclick = async () => {
    if (!activeId) {
      newNote();
      toast("Draft cleared");
      return;
    }
    if (!confirm("Delete this saved note permanently?")) return;
    if (storageMode === "local") {
      const map = readLocalNotes();
      delete map[activeId];
      writeLocalNotes(map);
      newNote();
      toast("Note deleted");
      loadNotes();
      return;
    }
    const r = await fetch("/api/notes/" + encodeURIComponent(activeId), { method: "DELETE" });
    if (r.ok) {
      newNote();
      toast("Note deleted");
      loadNotes();
    }
  };

  // Layout, Touchpad & Help modal controls
  $("layoutToggleBtn").onclick = () => {
    layoutMode = layoutMode === "alpha" ? "symbols" : "alpha";
    shift = false;
    renderKeyboard();
  };

  function toggleTrackpad() {
    const hidden = fingerTrackpad.classList.toggle("hidden");
    $("touchpadToggleBtn").classList.toggle("active", !hidden);
    $("togglePadSide").classList.toggle("active", !hidden);
    setTimeout(refreshPadCache, 20);
  }
  $("touchpadToggleBtn").onclick = toggleTrackpad;
  $("togglePadSide").onclick = toggleTrackpad;

  function showHelp() {
    $("helpModal").classList.add("show");
  }
  $("helpBtn").onclick = showHelp;
  $("closeHelp").onclick = $("gotIt").onclick = () => $("helpModal").classList.remove("show");

  // Air mode & sensitivity controls
  function setAirMode(mode) {
    airTriggerMode = mode;
    $("modePinchBtn").classList.toggle("active", mode === "pinch");
    $("modeDwellBtn").classList.toggle("active", mode === "dwell");
    dwellDetector.reset();
    pinchDetector.reset();
    toast(mode === "dwell" ? "Hold-to-type air mode active" : "Pinch-to-type air mode active");
  }
  $("modePinchBtn").onclick = () => setAirMode("pinch");
  $("modeDwellBtn").onclick = () => setAirMode("dwell");

  $("mirrorToggleBtn").onclick = () => {
    mirrorCameraX = !mirrorCameraX;
    $("mirrorToggleBtn").classList.toggle("active", mirrorCameraX);
    $("cameraVideo").style.transform = mirrorCameraX ? "scaleX(-1)" : "none";
    $("cameraCanvas").style.transform = mirrorCameraX ? "scaleX(-1)" : "none";
    toast(mirrorCameraX ? "Mirrored camera enabled" : "Unmirrored camera enabled");
  };

  $("soundToggleBtn").onclick = () => {
    soundEnabled = !soundEnabled;
    $("soundToggleBtn").classList.toggle("active", soundEnabled);
    $("soundToggleBtn").textContent = soundEnabled ? "🔊" : "🔇";
    if (soundEnabled) playTapSound(true);
    toast(soundEnabled ? "Soft key tap sound on" : "Key tap sound muted");
  };

  function updatePinchMeter(progress = 0, label = "", triggered = false) {
    const fill = $("pinchMeterFill");
    const badge = $("aimedKeyBadge");
    if (fill) fill.style.width = `${Math.round(G.clamp(progress, 0, 1) * 100)}%`;
    if (badge) {
      badge.textContent = label || "No key";
      badge.classList.toggle("active", Boolean(label) && !triggered);
      badge.classList.toggle("triggered", Boolean(triggered));
    }
  }

  $("pinchSensitivity").addEventListener("input", (e) => {
    const val = Number(e.target.value) / 100;
    pinchDetector.setSensitivity(val);
    smoother.setSensitivity(Math.max(0.35, val));
    dwellDetector.setDwellMs(Math.round(920 - val * 420));
  });

  // Dynamic MediaPipe Hands loader with CDN fallback
  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src;
      s.crossOrigin = "anonymous";
      s.onload = () => resolve(src);
      s.onerror = () => reject(new Error(`Failed to load ${src}`));
      document.head.appendChild(s);
    });
  }

  function setHudState(label, mode) {
    const hudEl = $("cameraHudState");
    if (!hudEl) return;
    hudEl.textContent = label;
    hudEl.classList.remove("tracking", "searching");
    if (mode) hudEl.classList.add(mode);
  }

  function syncTrackpadIndicator(visible, nx = 0.5, ny = 0.5, label = "") {
    if (!trackpadSurface || !trackpadDot) return;
    if (!visible) {
      if (!tpState) {
        trackpadSurface.classList.remove("active");
        trackpadStatus.textContent = "Slide finger to aim across keys · Tap pad to type";
      }
      return;
    }
    trackpadSurface.classList.add("active");
    trackpadDot.style.left = `${G.clamp(nx, 0, 1) * 100}%`;
    trackpadDot.style.top = `${G.clamp(ny, 0, 1) * 100}%`;
    if (label) {
      trackpadStatus.textContent = `Hand tracking → ${label}`;
    }
  }

  let mediapipeBaseUrl = "https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1675469240";
  async function ensureHandsLibrary() {
    if (typeof window.Hands === "function") return true;
    const sources = [
      "https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1675469240/hands.js",
      "https://cdn.jsdelivr.net/npm/@mediapipe/hands/hands.js",
      "https://unpkg.com/@mediapipe/hands@0.4.1675469240/hands.js",
    ];
    for (const src of sources) {
      try {
        await loadScript(src);
        if (typeof window.Hands === "function") {
          mediapipeBaseUrl = src.replace(/\/hands\.js$/, "");
          return true;
        }
      } catch (_) {}
    }
    return false;
  }

  // Webcam & MediaPipe finger air typing loop
  $("toggleCameraSide").onclick = () => (cameraOn ? stopCamera() : startCamera());
  $("startCameraBtn").onclick = startCamera;
  $("stopCameraBtn").onclick = stopCamera;

  async function startCamera() {
    if (cameraOn) return;
    $("cameraTag").textContent = "STARTING";
    $("systemStatus").textContent = "Requesting camera access…";
    setHudState("● STARTING", "searching");
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Camera API unavailable. Open via http://127.0.0.1:5000 or HTTPS.");
      }

      const libReady = await ensureHandsLibrary();
      if (!libReady) {
        throw new Error("Could not load MediaPipe Hands library. Check internet connection.");
      }

      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      });

      const video = $("cameraVideo");
      video.srcObject = stream;
      await video.play();

      cameraOn = true;
      consecutiveFrameErrors = 0;
      $("cameraPlaceholder").style.display = "none";
      $("stopCameraBtn").disabled = false;
      $("cameraTag").textContent = "LOADING";
      $("systemStatus").textContent = "Loading hand tracker…";
      $("gestureReadout").textContent = "Loading hand model…";
      setHudState("● LOADING MODEL", "searching");

      hands = new window.Hands({
        locateFile: (file) => `${mediapipeBaseUrl}/${file}`,
      });
      hands.setOptions({
        maxNumHands: 1,
        modelComplexity: 1,
        minDetectionConfidence: 0.58,
        minTrackingConfidence: 0.58,
      });
      hands.onResults(onHandResults);
      if (typeof hands.initialize === "function") {
        await hands.initialize();
      }
      if (!cameraOn) return;

      smoother.reset();
      pinchDetector.reset();
      dwellDetector.reset();
      refreshPadCache();

      $("cameraTag").textContent = "LIVE";
      $("cameraTag").classList.add("on");
      $("toggleCameraSide").classList.add("active");
      $("systemStatus").textContent = "Webcam hand tracking active";
      $("gestureReadout").textContent = "Show your hand";
      setHudState("● NO HAND", "searching");

      const pumpFrame = async () => {
        if (!cameraOn) return;
        if (!processingFrame && video.readyState >= 2 && hands) {
          processingFrame = true;
          try {
            await hands.send({ image: video });
            consecutiveFrameErrors = 0;
          } catch (err) {
            consecutiveFrameErrors += 1;
            if (cameraOn && consecutiveFrameErrors >= 5) {
              const msg = err?.message || "Hand tracking failed to process video frames.";
              stopCamera();
              toast(msg);
              return;
            }
          } finally {
            processingFrame = false;
          }
        }
        if (cameraOn) {
          rafId = requestAnimationFrame(pumpFrame);
        }
      };
      rafId = requestAnimationFrame(pumpFrame);
      toast("Webcam hand tracking enabled — move your index finger over the pad");
    } catch (err) {
      stopCamera();
      const msg = err?.message || "Unable to start camera";
      toast(msg.includes("Permission") || msg.includes("NotAllowed") ? "Camera permission denied" : msg);
    }
  }

  function stopCamera() {
    cameraOn = false;
    processingFrame = false;
    consecutiveFrameErrors = 0;
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (hands) {
      try {
        hands.close();
      } catch (_) {}
      hands = null;
    }
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    const video = $("cameraVideo");
    video.srcObject = null;

    const c = $("cameraCanvas");
    c.getContext("2d").clearRect(0, 0, c.width, c.height);

    $("cameraPlaceholder").style.display = "flex";
    $("stopCameraBtn").disabled = true;
    $("cameraTag").textContent = "OFFLINE";
    $("cameraTag").classList.remove("on");
    $("toggleCameraSide").classList.remove("active");
    $("systemStatus").textContent = "Touch & air pad ready";
    $("gestureReadout").textContent = "Waiting for hand";
    setHudState("● STANDBY", null);

    smoother.reset();
    pinchDetector.reset();
    dwellDetector.reset();
    clearHoveredPadItem();
    syncTrackpadIndicator(false);
    updatePinchMeter(0, "", false);
    setReticle(false);
  }

  function drawHandPreview(ctx, w, h, lm, pinched, progress) {
    ctx.strokeStyle = "rgba(180, 195, 230, 0.42)";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(
      smoother.xMin * w,
      smoother.yMin * h,
      (smoother.xMax - smoother.xMin) * w,
      (smoother.yMax - smoother.yMin) * h
    );

    ctx.strokeStyle = "rgba(147, 197, 253, 0.85)";
    ctx.lineWidth = 1.8;
    for (const [a, b] of HAND_CONNECTIONS) {
      ctx.beginPath();
      ctx.moveTo(lm[a].x * w, lm[a].y * h);
      ctx.lineTo(lm[b].x * w, lm[b].y * h);
      ctx.stroke();
    }

    ctx.fillStyle = "rgba(226, 232, 240, 0.78)";
    for (let i = 0; i < lm.length; i++) {
      if (i === 4 || i === 8) continue;
      ctx.beginPath();
      ctx.arc(lm[i].x * w, lm[i].y * h, 2.3, 0, Math.PI * 2);
      ctx.fill();
    }

    const ix = lm[8].x * w;
    const iy = lm[8].y * h;
    const tx = lm[4].x * w;
    const ty = lm[4].y * h;
    const activeColor = pinched ? "#4ade80" : progress > 0.45 ? "#fbbf24" : "#a855f7";

    ctx.strokeStyle = activeColor;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.moveTo(tx, ty);
    ctx.lineTo(ix, iy);
    ctx.stroke();

    ctx.fillStyle = "#f8fafc";
    ctx.beginPath();
    ctx.arc(tx, ty, 4.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = activeColor;
    ctx.beginPath();
    ctx.arc(ix, iy, 7, 0, Math.PI * 2);
    ctx.fill();
  }

  function onHandResults(results) {
    if (!cameraOn) return;
    const canvas = $("cameraCanvas");
    const ctx = canvas.getContext("2d");
    const video = $("cameraVideo");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const lm = results?.multiHandLandmarks?.[0];
    const metrics = G.extractHandMetrics(lm);
    if (!metrics) {
      setHudState("● NO HAND", "searching");
      $("gestureReadout").textContent = "No hand detected";
      smoother.reset();
      pinchDetector.reset();
      dwellDetector.reset();
      clearHoveredPadItem();
      syncTrackpadIndicator(false);
      updatePinchMeter(0, "", false);
      setReticle(false);
      return;
    }

    setHudState("● HAND TRACKED", "tracking");
    const nowMs = performance.now();
    const smoothRatio = pinchDetector.smoothRatio(metrics.pinchRatio);
    const palmSteady = smoother.isPalmSteady(metrics.palmCenter);
    const freeze = airTriggerMode === "pinch" && pinchDetector.inPrePinchStabilize(smoothRatio, palmSteady);

    const pos = smoother.update(metrics.indexTip.x, metrics.indexTip.y, {
      mirrorX: mirrorCameraX,
      freeze,
      timestampSec: nowMs / 1000,
    });

    const padRect = airPad.getBoundingClientRect();
    const hit = G.hitTestPadRects(pos.x, pos.y, padRect.width, padRect.height, padItemsCache, hoveredId, 6);
    setHoveredPadItem(hit);

    let progress = 0;
    let triggered = false;
    let pinched = false;

    if (airTriggerMode === "dwell") {
      const res = dwellDetector.update(hit ? hit.id : null, nowMs);
      progress = res.progress;
      triggered = res.triggered;
      pinched = res.triggered;
    } else {
      progress = pinchDetector.progress(smoothRatio);
      triggered = pinchDetector.update(smoothRatio, nowMs);
      pinched = pinchDetector.isPinched;
    }

    drawHandPreview(ctx, canvas.width, canvas.height, lm, pinched, progress);
    setReticle(true, pos.x, pos.y, progress, pinched);

    const keyLabel = hit ? hit.el.textContent.trim() : "";
    syncTrackpadIndicator(true, pos.x, pos.y, keyLabel);
    updatePinchMeter(progress, keyLabel, triggered || pinched);

    if (triggered && hit) {
      triggerReticlePulse();
      activatePadElement(hit.el);
      $("gestureReadout").textContent = `TYPED: ${keyLabel}`;
    } else if (pinched) {
      $("gestureReadout").textContent = keyLabel ? `Pinch: ${keyLabel}` : "Pinch detected";
    } else if (hit) {
      $("gestureReadout").textContent =
        airTriggerMode === "dwell"
          ? `Hold on ${keyLabel} (${Math.round(progress * 100)}%)`
          : `Aiming: ${keyLabel}`;
    } else {
      $("gestureReadout").textContent = "Move finger over pad";
    }
  }

  if (typeof ResizeObserver === "function") {
    new ResizeObserver(() => refreshPadCache()).observe(airPad);
  }
  window.addEventListener("resize", refreshPadCache);
  window.addEventListener("scroll", refreshPadCache, { passive: true });
  window.addEventListener("beforeunload", stopCamera);

  renderKeyboard();
  updateCounts();
  loadNotes();
})();
