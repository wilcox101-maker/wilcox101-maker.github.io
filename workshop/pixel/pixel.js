/* Splash Pixel Editor for benchtested.dev. Client-side only; saves to localStorage. MIT licence. */
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var PAL = ["#000000", "#FFFFFF", "#0E1013", "#242830", "#9AA1AB", "#ECEEF0", "#2FD4C4", "#1A3A5C",
    "#FFB020", "#FE732D", "#FF5A4E", "#3DDC84", "#4C8DFF", "#8B3FD9", "#F2D21A", "#7B4A21"];
  var W = 240, H = 135, z = 4, tool = "pen", color = [47, 212, 196], brush = 1;
  var art = document.createElement("canvas"), ax = art.getContext("2d", { willReadFrequently: true });
  var cv = $("c"), cx = cv.getContext("2d"), prev = $("prev"), px = prev.getContext("2d");
  var undo = [], redo = [], drawing = false, start = null, base = null, lastP = null, saveT = 0;

  function hex(c) { return "#" + c.map(function (v) { return v.toString(16).padStart(2, "0"); }).join(""); }
  function parse(h) { h = h.replace("#", ""); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function snap(c) { if (!$("snap").checked) return c; return [(c[0] >> 3) << 3 | c[0] >> 5, (c[1] >> 2) << 2 | c[1] >> 6, (c[2] >> 3) << 3 | c[2] >> 5]; }
  function key() { return "bt-pixel-" + W + "x" + H; }

  function setSize(w, h, keep) {
    W = w; H = h; art.width = W; art.height = H; prev.width = W; prev.height = H; prev.style.width = Math.min(W * 2, 480) + "px";
    ax.fillStyle = "#000"; ax.fillRect(0, 0, W, H); undo = []; redo = [];
    var saved = null; try { saved = localStorage.getItem(key()); } catch (e) {}
    if (saved && keep !== false) { var im = new Image(); im.onload = function () { ax.drawImage(im, 0, 0); paint(); }; im.src = saved; }
    fit();
  }
  function fit() { var vw = $("view").clientWidth - 26; z = Math.max(1, Math.min(32, Math.floor(vw / W))); paint(); }
  function paint() {
    cv.width = W * z; cv.height = H * z; cx.imageSmoothingEnabled = false; cx.drawImage(art, 0, 0, W * z, H * z);
    if ($("grid").checked && z >= 6) {
      cx.strokeStyle = "rgba(255,255,255,.08)"; cx.lineWidth = 1; cx.beginPath();
      for (var x = 1; x < W; x++) { cx.moveTo(x * z + .5, 0); cx.lineTo(x * z + .5, H * z); }
      for (var y = 1; y < H; y++) { cx.moveTo(0, y * z + .5); cx.lineTo(W * z, y * z + .5); }
      cx.stroke();
    }
    px.clearRect(0, 0, W, H); px.drawImage(art, 0, 0); $("zv").textContent = z + "×";
  }
  function snapshot() { return ax.getImageData(0, 0, W, H); }
  function pushUndo() { undo.push(snapshot()); if (undo.length > 40) undo.shift(); redo = []; }
  function save() { clearTimeout(saveT); saveT = setTimeout(function () { try { localStorage.setItem(key(), art.toDataURL("image/png")); } catch (e) { msg("Couldn't save in this browser."); } }, 400); }
  function msg(t) { $("msg").textContent = t; }

  function dot(x, y, c) { var b = brush, o = Math.floor((b - 1) / 2); ax.fillStyle = hex(c); ax.fillRect(x - o, y - o, b, b); }
  function lineTo(x0, y0, x1, y1, c) { // Bresenham
    var dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, e = dx + dy;
    for (;;) { dot(x0, y0, c); if (x0 === x1 && y0 === y1) break; var e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
  }
  function rect(x0, y0, x1, y1, c) { lineTo(x0, y0, x1, y0, c); lineTo(x1, y0, x1, y1, c); lineTo(x1, y1, x0, y1, c); lineTo(x0, y1, x0, y0, c); }
  function fill(x, y, c) {
    var id = snapshot(), d = id.data, i0 = (y * W + x) * 4, t = [d[i0], d[i0 + 1], d[i0 + 2]];
    if (t[0] === c[0] && t[1] === c[1] && t[2] === c[2]) return;
    var st = [x, y];
    while (st.length) { var yy = st.pop(), xx = st.pop(); if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
      var i = (yy * W + xx) * 4; if (d[i] !== t[0] || d[i + 1] !== t[1] || d[i + 2] !== t[2]) continue;
      d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2]; d[i + 3] = 255; st.push(xx + 1, yy, xx - 1, yy, xx, yy + 1, xx, yy - 1); }
    ax.putImageData(id, 0, 0);
  }
  function at(ev) { var r = cv.getBoundingClientRect(); return [Math.floor((ev.clientX - r.left) / r.width * W), Math.floor((ev.clientY - r.top) / r.height * H)]; }
  function setColor(c, fromPal) {
    color = snap(c); $("col").value = hex(color);
    document.querySelectorAll("#pal button").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-c").toLowerCase() === hex(color)); });
  }
  function setTool(t) { tool = t; document.querySelectorAll("[data-tool]").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-tool") === t); }); }

  cv.addEventListener("pointerdown", function (ev) {
    var p = at(ev); if (p[0] < 0 || p[1] < 0 || p[0] >= W || p[1] >= H) return;
    var c = (ev.button === 2 || tool === "erase") ? [0, 0, 0] : color;
    if (tool === "pick") { var d = ax.getImageData(p[0], p[1], 1, 1).data; setColor([d[0], d[1], d[2]]); setTool("pen"); return; }
    pushUndo(); cv.setPointerCapture(ev.pointerId); drawing = c; start = p; lastP = p; base = snapshot();
    if (tool === "fill") { fill(p[0], p[1], c); drawing = false; save(); }
    else if (tool === "pen" || tool === "erase" || ev.button === 2) dot(p[0], p[1], c);
    paint(); ev.preventDefault();
  });
  cv.addEventListener("pointermove", function (ev) {
    var p = at(ev); $("pos").textContent = (p[0] >= 0 && p[1] >= 0 && p[0] < W && p[1] < H) ? "x " + p[0] + "  y " + p[1] + "  ·  " + W + "×" + H : W + "×" + H;
    if (!drawing) return;
    if (tool === "line" || tool === "rect") { ax.putImageData(base, 0, 0); (tool === "line" ? lineTo : rect)(start[0], start[1], p[0], p[1], drawing); }
    else { lineTo(lastP[0], lastP[1], p[0], p[1], drawing); lastP = p; }
    paint();
  });
  function up() { if (drawing) { drawing = false; save(); } }
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
  cv.addEventListener("contextmenu", function (e) { e.preventDefault(); });

  PAL.forEach(function (h) { var b = document.createElement("button"); b.type = "button"; b.style.background = h; b.setAttribute("data-c", h); b.setAttribute("aria-label", h);
    b.onclick = function () { setColor(parse(h)); if (tool === "erase" || tool === "pick") setTool("pen"); }; $("pal").appendChild(b); });
  $("col").oninput = function () { setColor(parse(this.value)); };
  document.querySelectorAll("[data-tool]").forEach(function (b) { b.onclick = function () { setTool(b.getAttribute("data-tool")); }; });
  $("brush").oninput = function () { brush = +this.value; $("brushv").textContent = brush + " px"; }; $("brushv").textContent = "1 px";
  $("zin").onclick = function () { z = Math.min(32, z + (z < 4 ? 1 : 2)); paint(); };
  $("zout").onclick = function () { z = Math.max(1, z - (z <= 4 ? 1 : 2)); paint(); };
  $("zfit").onclick = fit; $("grid").onchange = paint;
  function doUndo() { if (!undo.length) return; redo.push(snapshot()); ax.putImageData(undo.pop(), 0, 0); paint(); save(); }
  function doRedo() { if (!redo.length) return; undo.push(snapshot()); ax.putImageData(redo.pop(), 0, 0); paint(); save(); }
  $("undo").onclick = doUndo; $("redo").onclick = doRedo;
  $("clear").onclick = function () { pushUndo(); ax.fillStyle = "#000"; ax.fillRect(0, 0, W, H); paint(); save(); msg("Cleared. Undo brings it back."); };
  $("panel").onchange = function () { var s = this.value.split("x"); setSize(+s[0], +s[1]); };
  $("imp").onclick = function () { $("file").click(); };
  $("file").onchange = function () {
    var f = this.files[0]; if (!f) return; var im = new Image();
    im.onload = function () { pushUndo(); var k = Math.min(W / im.width, H / im.height), w = Math.round(im.width * k), h = Math.round(im.height * k);
      ax.fillStyle = "#000"; ax.fillRect(0, 0, W, H); ax.imageSmoothingEnabled = true; ax.drawImage(im, (W - w) >> 1, (H - h) >> 1, w, h);
      if ($("snap").checked) { var id = snapshot(), d = id.data; for (var i = 0; i < d.length; i += 4) { var s = snap([d[i], d[i + 1], d[i + 2]]); d[i] = s[0]; d[i + 1] = s[1]; d[i + 2] = s[2]; d[i + 3] = 255; } ax.putImageData(id, 0, 0); }
      paint(); save(); msg("Imported and fitted to " + W + "×" + H + "."); URL.revokeObjectURL(im.src); };
    im.src = URL.createObjectURL(f); this.value = "";
  };
  function dl(name, blob) { var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000); }
  $("png").onclick = function () { art.toBlob(function (b) { dl("splash-" + W + "x" + H + ".png", b); }); };
  $("png4").onclick = function () { var c = document.createElement("canvas"); c.width = W * 4; c.height = H * 4; var x = c.getContext("2d"); x.imageSmoothingEnabled = false; x.drawImage(art, 0, 0, W * 4, H * 4); c.toBlob(function (b) { dl("splash-" + W + "x" + H + "@4x.png", b); }); };
  $("hdr").onclick = function () {
    var d = snapshot().data, sw = $("swap").checked, out = [], name = "splash_" + W + "x" + H;
    for (var i = 0; i < d.length; i += 4) { var v = ((d[i] & 0xF8) << 8) | ((d[i + 1] & 0xFC) << 3) | (d[i + 2] >> 3); if (sw) v = ((v & 0xFF) << 8) | (v >> 8); out.push("0x" + v.toString(16).toUpperCase().padStart(4, "0")); }
    var rows = []; for (var r = 0; r < out.length; r += 12) rows.push("  " + out.slice(r, r + 12).join(", "));
    var txt = "// " + W + "x" + H + " RGB565" + (sw ? " (byte-swapped)" : "") + ", made with https://benchtested.dev/workshop/pixel/\n" +
      "// Draw with e.g. tft.pushImage(0, 0, " + name.toUpperCase() + "_W, " + name.toUpperCase() + "_H, " + name + ");\n#pragma once\n#include <stdint.h>\n" +
      "#define " + name.toUpperCase() + "_W " + W + "\n#define " + name.toUpperCase() + "_H " + H + "\n" +
      "static const uint16_t " + name + "[" + W * H + "] = {\n" + rows.join(",\n") + "\n};\n";
    dl(name + ".h", new Blob([txt], { type: "text/plain" })); msg("Header: " + (W * H * 2 / 1024).toFixed(1) + " KB of pixel data.");
  };
  document.addEventListener("keydown", function (e) {
    if (/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName) && document.activeElement.type !== "checkbox" && document.activeElement.type !== "range") return;
    var k = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === "z") { e.shiftKey ? doRedo() : doUndo(); e.preventDefault(); return; }
    if ((e.ctrlKey || e.metaKey) && k === "y") { doRedo(); e.preventDefault(); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var m = { p: "pen", e: "erase", f: "fill", l: "line", r: "rect", i: "pick" }[k]; if (m) setTool(m);
    if (k === "+" || k === "=") $("zin").click(); if (k === "-") $("zout").click();
  });
  var lastVW = 0; addEventListener("resize", function () { clearTimeout(fit.t); fit.t = setTimeout(function () { var vw = $("view").clientWidth; if (vw !== lastVW) { lastVW = vw; fit(); } }, 200); });
  setColor(parse("#2FD4C4")); setSize(240, 135);
})();
