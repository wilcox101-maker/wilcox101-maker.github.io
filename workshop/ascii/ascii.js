/* ASCII Studio for benchtested.dev: text banners and image-to-text art, fully client-side. MIT licence.
   The "Bench 5x7" pixel font below is original to this site. */
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var tab = "text", img = null, last = { rows: [], colors: null };

  // Bench 5x7: '#' = on. Original glyphs.
  var G = {
    A: ".###.|#...#|#...#|#####|#...#|#...#|#...#", B: "####.|#...#|#...#|####.|#...#|#...#|####.", C: ".###.|#...#|#....|#....|#....|#...#|.###.",
    D: "####.|#...#|#...#|#...#|#...#|#...#|####.", E: "#####|#....|#....|####.|#....|#....|#####", F: "#####|#....|#....|####.|#....|#....|#....",
    G: ".###.|#...#|#....|#.###|#...#|#...#|.####", H: "#...#|#...#|#...#|#####|#...#|#...#|#...#", I: "#####|..#..|..#..|..#..|..#..|..#..|#####",
    J: "..###|...#.|...#.|...#.|#..#.|#..#.|.##..", K: "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", L: "#....|#....|#....|#....|#....|#....|#####",
    M: "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", N: "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#", O: ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    P: "####.|#...#|#...#|####.|#....|#....|#....", Q: ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", R: "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    S: ".####|#....|#....|.###.|....#|....#|####.", T: "#####|..#..|..#..|..#..|..#..|..#..|..#..", U: "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    V: "#...#|#...#|#...#|#...#|.#.#.|.#.#.|..#..", W: "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#", X: "#...#|.#.#.|..#..|..#..|..#..|.#.#.|#...#",
    Y: "#...#|.#.#.|..#..|..#..|..#..|..#..|..#..", Z: "#####|....#|...#.|..#..|.#...|#....|#####",
    0: ".###.|#..##|#.#.#|#.#.#|#.#.#|##..#|.###.", 1: "..#..|.##..|..#..|..#..|..#..|..#..|.###.", 2: ".###.|#...#|....#|...#.|..#..|.#...|#####",
    3: "####.|....#|....#|.###.|....#|....#|####.", 4: "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", 5: "#####|#....|####.|....#|....#|#...#|.###.",
    6: ".###.|#....|#....|####.|#...#|#...#|.###.", 7: "#####|....#|...#.|..#..|..#..|..#..|..#..", 8: ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    9: ".###.|#...#|#...#|.####|....#|....#|.###.", " ": ".....|.....|.....|.....|.....|.....|.....",
    ".": ".|.|.|.|.|.|#", ",": "..|..|..|..|..|.#|#.", "!": "#|#|#|#|#|.|#", "?": ".###.|#...#|....#|...#.|..#..|.....|..#..",
    ":": ".|#|.|.|.|#|.", "-": ".....|.....|.....|#####|.....|.....|.....", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "_": ".....|.....|.....|.....|.....|.....|#####", "/": "....#|....#|...#.|..#..|.#...|#....|#....", "'": "#|#|.|.|.|.|.",
    "(": ".#|#.|#.|#.|#.|#.|.#", ")": "#.|.#|.#|.#|.#|.#|#.", "#": ".#.#.|#####|.#.#.|.#.#.|.#.#.|#####|.#.#.",
    "&": ".##..|#..#.|.##..|.#...|#.#.#|#..#.|.##.#", "@": ".###.|#...#|#.###|#.#.#|#.###|#....|.###.", "*": ".....|#.#.#|.###.|#####|.###.|#.#.#|.....",
    "<": "...#|..#.|.#..|#...|.#..|..#.|...#", ">": "#...|.#..|..#.|...#|..#.|.#..|#...", "=": ".....|.....|#####|.....|#####|.....|....."
  };

  function px5Grid(text, scale) {
    var cols = [], up = text.toUpperCase();
    for (var i = 0; i < up.length; i++) {
      var g = (G[up[i]] || G["?"]).split("|"), w = g[0].length;
      for (var x = 0; x < w; x++) cols.push(g.map(function (r) { return r[x] === "#" ? 1 : 0; }));
      if (i < up.length - 1) cols.push([0, 0, 0, 0, 0, 0, 0]);
    }
    var W = cols.length * scale, H = 7 * scale, d = new Float32Array(W * H);
    for (var y = 0; y < H; y++) for (var x2 = 0; x2 < W; x2++) d[y * W + x2] = cols[(x2 / scale) | 0][(y / scale) | 0];
    return { w: W, h: H, d: d };
  }
  function fontGrid(text, family, hpx, xs) {
    var fam = family === "sans" ? "700 " + hpx + "px system-ui,Arial,sans-serif" : hpx + "px \"" + family + "\"";
    var c = document.createElement("canvas"), x = c.getContext("2d"); x.font = fam;
    var tw = Math.ceil(x.measureText(text).width) + 4;
    c.width = Math.max(1, Math.ceil(tw * xs)); c.height = Math.ceil(hpx * 1.5);
    x.font = fam; x.textBaseline = "middle"; x.fillStyle = "#fff"; x.scale(xs, 1); x.fillText(text, 2, c.height / 2);
    var id = x.getImageData(0, 0, c.width, c.height).data, d = new Float32Array(c.width * c.height);
    for (var i = 0; i < d.length; i++) d[i] = id[i * 4 + 3] / 255;
    return crop({ w: c.width, h: c.height, d: d });
  }
  function crop(g) {
    var x0 = g.w, x1 = -1, y0 = g.h, y1 = -1;
    for (var y = 0; y < g.h; y++) for (var x = 0; x < g.w; x++) if (g.d[y * g.w + x] > .4) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (x1 < 0) return { w: 1, h: 1, d: new Float32Array(1) };
    var w = x1 - x0 + 1, h = y1 - y0 + 1, d = new Float32Array(w * h);
    for (var yy = 0; yy < h; yy++) for (var xx = 0; xx < w; xx++) d[yy * w + xx] = g.d[(yy + y0) * g.w + xx + x0];
    return { w: w, h: h, d: d };
  }
  var BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  function toText(g, style, invert, dither, rgb) {
    var rows = [], colors = rgb ? [] : null, ch = $("custom").value || "#";
    var v = function (x, y) { if (x >= g.w || y >= g.h) return invert ? 1 : 0; var t = g.d[y * g.w + x]; return invert ? 1 - t : t; };
    if (style === "braille") {
      var map = [[0, 0, 1], [0, 1, 2], [0, 2, 4], [1, 0, 8], [1, 1, 16], [1, 2, 32], [0, 3, 64], [1, 3, 128]];
      for (var y = 0; y < g.h; y += 4) { var s = "", cr = [];
        for (var x = 0; x < g.w; x += 2) { var b = 0;
          map.forEach(function (m) { var xx = x + m[0], yy = y + m[1], th = dither ? (BAYER[(yy % 4) * 4 + (xx % 4)] + .5) / 16 : .5; if (v(xx, yy) > th) b |= m[2]; });
          s += String.fromCharCode(0x2800 + b); if (rgb) cr.push(rgb[Math.min(g.h - 1, y + 1) * g.w + Math.min(g.w - 1, x)]); }
        rows.push(s); if (rgb) colors.push(cr); }
    } else {
      var R = { hash: " #", ramp: " .:-=+*#%@", block: " █", shade: " ░▒▓█", custom: " " + ch }[style];
      for (var y2 = 0; y2 < g.h; y2++) { var s2 = "", cr2 = [];
        for (var x2 = 0; x2 < g.w; x2++) { var t = v(x2, y2), i;
          if (R.length === 2) i = t > (dither ? (BAYER[(y2 % 4) * 4 + (x2 % 4)] + .5) / 16 : .5) ? 1 : 0; else i = Math.min(R.length - 1, Math.floor(t * R.length));
          s2 += R[i]; if (rgb) cr2.push(rgb[y2 * g.w + x2]); }
        rows.push(s2); if (rgb) colors.push(cr2); }
    }
    return { rows: rows, colors: colors };
  }
  function imgGrid(style) {
    var cols = +$("cols").value, braille = style === "braille", w = braille ? cols * 2 : cols;
    var h = Math.max(1, Math.round(w * img.height / img.width * (braille ? 1 : .5)));
    if (braille) h = Math.ceil(h / 4) * 4;
    var c = document.createElement("canvas"); c.width = w; c.height = h; var x = c.getContext("2d");
    x.drawImage(img, 0, 0, w, h); var id = x.getImageData(0, 0, w, h).data, d = new Float32Array(w * h), rgb = [];
    var k = +$("contrast").value / 100, lo = 1, hi = 0;
    for (var i = 0; i < w * h; i++) { var r = id[i * 4], g = id[i * 4 + 1], b = id[i * 4 + 2], a = id[i * 4 + 3] / 255;
      var l = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 * a; d[i] = l; if (l < lo) lo = l; if (l > hi) hi = l;
      rgb.push("rgb(" + r + "," + g + "," + b + ")"); }
    var span = Math.max(.05, hi - lo); // auto levels, then contrast around mid-grey
    for (var j = 0; j < d.length; j++) d[j] = Math.max(0, Math.min(1, ((d[j] - lo) / span - .5) * k + .5));
    return { g: { w: w, h: h, d: d }, rgb: $("color").checked ? rgb : null };
  }
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;"); }

  var busy = false;
  function render() {
    var style = $("style").value, inv = $("invert").checked, out = $("out");
    $("customRow").hidden = style !== "custom"; $("tsizev").textContent = $("tsize").value; $("colsv").textContent = $("cols").value; $("contrastv").textContent = $("contrast").value + "%";
    if (tab === "text") {
      var t = $("txt").value || " ", f = $("font").value, n = +$("tsize").value, g;
      if (f === "px5") g = px5Grid(t, Math.max(1, Math.floor(n / 7)) * (style === "braille" ? 2 : 1));
      else g = fontGrid(t, f, style === "braille" ? n * 4 : n, style === "braille" ? 1 : 2);
      if (f === "px5" && style !== "braille") { // double width so pixels look square
        var w2 = g.w * 2, d2 = new Float32Array(w2 * g.h); for (var i = 0; i < d2.length; i++) d2[i] = g.d[Math.floor(i / w2) * g.w + ((i % w2) >> 1)]; g = { w: w2, h: g.h, d: d2 }; }
      last = toText(g, style, inv, false, null);
    } else {
      if (!img) { out.textContent = "Choose a picture to start."; $("dims").textContent = ""; return; }
      var r = imgGrid(style); last = toText(r.g, style, inv, style === "braille" || style === "hash" || style === "block" || style === "custom", r.rgb);
    }
    last.rows = last.rows.map(function (s) { return s.replace(/[\s⠀]+$/, function (m) { return style === "braille" ? m : ""; }); });
    if (last.colors) { out.classList.add("color");
      out.innerHTML = last.rows.map(function (s, y) { return Array.from(s).map(function (c, x) { return '<span style="color:' + last.colors[y][x] + '">' + esc(c) + "</span>"; }).join(""); }).join("\n"); }
    else { out.classList.remove("color"); out.textContent = last.rows.join("\n"); }
    var wmax = Math.max.apply(null, last.rows.map(function (s) { return Array.from(s).length; }));
    $("dims").textContent = wmax + " × " + last.rows.length + " characters" + (wmax > 120 ? ". Wider than most terminals (80 to 120)." : "");
  }
  function plain() { return last.rows.join("\n") + "\n"; }
  function msg(t) { $("msg").textContent = t; setTimeout(function () { if ($("msg").textContent === t) $("msg").textContent = ""; }, 2500); }
  function save(name, blob) { var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000); }
  function copy(t) { (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { msg("Copied."); }, function () { msg("Copy blocked; select the text and copy it by hand."); }); }

  $("copy").onclick = function () { copy(plain()); };
  $("copymd").onclick = function () { copy("```text\n" + plain() + "```\n"); };
  $("dltxt").onclick = function () { save("ascii-art.txt", new Blob([plain()], { type: "text/plain;charset=utf-8" })); };
  $("dlhtml").onclick = function () {
    var body = last.colors ? $("out").innerHTML : esc(last.rows.join("\n"));
    save("ascii-art.html", new Blob(['<!DOCTYPE html><meta charset="utf-8"><title>ASCII art</title><pre style="background:#0E1013;color:#ECEEF0;font:12px/1 monospace;padding:16px">' + body + "</pre>"], { type: "text/html" }));
  };
  $("dlpng").onclick = function () {
    var fs = 14, lh = 14, cw, c = document.createElement("canvas"), x = c.getContext("2d"), font = fs + "px ui-monospace,Menlo,Consolas,monospace";
    x.font = font; cw = x.measureText("M").width;
    var W = Math.max.apply(null, last.rows.map(function (s) { return Array.from(s).length; }));
    c.width = Math.ceil(W * cw + 32); c.height = last.rows.length * lh + 32; x.fillStyle = $("invert").checked ? "#F4F5F6" : "#0E1013"; x.fillRect(0, 0, c.width, c.height);
    x.font = font; x.textBaseline = "top";
    last.rows.forEach(function (s, y) { Array.from(s).forEach(function (ch, i) {
      x.fillStyle = last.colors ? last.colors[y][i] : ($("invert").checked ? "#0E1013" : BT.css("--a") || "#2FD4C4"); x.fillText(ch, 16 + i * cw, 16 + y * lh); }); });
    c.toBlob(function (b) { save("ascii-art.png", b); });
  };
  document.querySelectorAll("[data-tab]").forEach(function (b) { b.onclick = function () {
    tab = b.getAttribute("data-tab");
    document.querySelectorAll("[data-tab]").forEach(function (o) { var on = o === b; o.className = on ? "btn" : "btn ghost"; o.setAttribute("aria-selected", on); o.setAttribute("aria-pressed", on); });
    document.querySelectorAll("[data-pane]").forEach(function (p) { p.hidden = p.getAttribute("data-pane") !== tab; });
    if (tab === "img" && $("style").value === "hash") $("style").value = "ramp";
    render(); }; });
  ["txt", "font", "tsize", "style", "custom", "invert", "cols", "contrast", "color"].forEach(function (id) { $(id).addEventListener("input", go); });
  function go() { if (busy) return; busy = true; requestAnimationFrame(function () { busy = false; render(); }); }
  function load(file) {
    if (!file || !/^image\//.test(file.type)) return msg("That isn't an image.");
    var u = URL.createObjectURL(file), im = new Image(); im.onload = function () { img = im; render(); msg("Loaded " + im.width + " × " + im.height + ". It stays on your device."); }; im.src = u;
  }
  var drop = $("drop");
  drop.onclick = function () { $("file").click(); }; drop.onkeydown = function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("file").click(); } };
  $("file").onchange = function () { load(this.files[0]); };
  drop.ondragover = function (e) { e.preventDefault(); drop.classList.add("on"); }; drop.ondragleave = function () { drop.classList.remove("on"); };
  drop.ondrop = function (e) { e.preventDefault(); drop.classList.remove("on"); load(e.dataTransfer.files[0]); };
  document.addEventListener("paste", function (e) { var it = Array.from(e.clipboardData.items || []).find(function (i) { return i.type.indexOf("image") === 0; });
    if (it) { if (tab !== "img") document.querySelector('[data-tab="img"]').click(); load(it.getAsFile()); } });
  Promise.all(["Silkscreen", "Press Start 2P", "VT323"].map(function (f) { return document.fonts.load("16px \"" + f + "\"").catch(function () {}); })).then(render);
  render();
})();
