/* Trace Fix: an original tile-rotation circuit puzzle for benchtested.dev. MIT licence. */
(function () {
  var N = 1, E = 2, S = 4, W = 8, DIRS = [[N, 0, -1, S], [E, 1, 0, W], [S, 0, 1, N], [W, -1, 0, E]];
  var cv = document.getElementById("c"), cx = cv.getContext("2d");
  var el = function (id) { return document.getElementById(id); };
  var size = 6, grid = [], sol = [], src = 0, moves = 0, t0 = 0, timer = 0, done = false, cur = 0, daily = false, lit = [];

  function rng(seed) { // mulberry32
    return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }
  function rot(m, k) { k = ((k % 4) + 4) % 4; while (k--) m = ((m << 1) | (m >> 3)) & 15; return m; }
  function bits(m) { var c = 0; while (m) { c += m & 1; m >>= 1; } return c; }

  function generate(r) {
    var n = size * size; sol = new Array(n).fill(0);
    src = Math.floor(r() * n);
    var seen = new Array(n).fill(false), stack = [src]; seen[src] = true;
    while (stack.length) { // randomised DFS spanning tree, biased to branch so boards have several LEDs
      var i = r() < 0.35 ? Math.floor(r() * stack.length) : stack.length - 1, c = stack[i];
      var x = c % size, y = (c / size) | 0, opts = [];
      DIRS.forEach(function (d) { var nx = x + d[1], ny = y + d[2];
        if (nx >= 0 && ny >= 0 && nx < size && ny < size && !seen[ny * size + nx]) opts.push(d); });
      if (!opts.length) { stack.splice(i, 1); continue; }
      var d = opts[Math.floor(r() * opts.length)], nc = (y + d[2]) * size + x + d[1];
      // cap a tile at 3 links so no "+" tiles (keeps it readable)
      if (bits(sol[c]) >= 3) { stack.splice(i, 1); continue; }
      sol[c] |= d[0]; sol[nc] |= d[3]; seen[nc] = true; stack.push(nc);
    }
    if (seen.indexOf(false) !== -1) return generate(r); // rare: a 3-link cap stranded a cell; retry
    grid = sol.map(function (m, i) {
      var g = rot(m, 1 + Math.floor(r() * 3));
      if (g === m) g = rot(m, 1);
      return g;
    });
    if (powered().every(Boolean)) grid[(src + 1) % n] = rot(grid[(src + 1) % n], 1);
  }

  function powered() {
    var p = new Array(size * size).fill(false), q = [src]; p[src] = true;
    while (q.length) { var c = q.shift(), x = c % size, y = (c / size) | 0;
      DIRS.forEach(function (d) { if (!(grid[c] & d[0])) return; var nx = x + d[1], ny = y + d[2];
        if (nx < 0 || ny < 0 || nx >= size || ny >= size) return; var nc = ny * size + nx;
        if (!p[nc] && (grid[nc] & d[3])) { p[nc] = true; q.push(nc); } }); }
    return p;
  }

  function start(useDaily) {
    daily = !!useDaily; el("daily").setAttribute("aria-pressed", daily);
    var seed = Math.floor(Math.random() * 1e9);
    if (daily) { var d = new Date(); seed = d.getUTCFullYear() * 10000 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate() + size * 7919; }
    generate(rng(seed)); moves = 0; done = false; t0 = Date.now(); cur = src; el("win").hidden = true;
    clearInterval(timer); timer = setInterval(hud, 500); update();
  }
  function hud() {
    var s = done ? done : Math.floor((Date.now() - t0) / 1000);
    el("time").textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    el("moves").textContent = moves;
    var b = BT.best("trace" + size); el("best").textContent = b == null ? "–" : b + " turns";
  }
  function leaves() { var o = []; for (var i = 0; i < grid.length; i++) if (i !== src && bits(grid[i]) === 1) o.push(i); return o; }
  function update() {
    lit = powered(); var lv = leaves();
    el("lit").textContent = lv.filter(function (i) { return lit[i]; }).length + "/" + lv.length;
    hud(); draw();
    if (!done && lit.every(Boolean)) {
      done = Math.max(1, Math.floor((Date.now() - t0) / 1000)); clearInterval(timer);
      var best = BT.best("trace" + size, moves, true); hud();
      el("winmsg").textContent = moves + " turns in " + el("time").textContent + (best === moves ? ". New best for this size." : ". Best: " + best + " turns.");
      setTimeout(function () { el("win").hidden = false; el("again").focus(); }, BT.reduced ? 0 : 600);
    }
  }
  function turn(i, back) { if (done) return; grid[i] = rot(grid[i], back ? 3 : 1); moves++; update(); }

  function draw() {
    var W0 = cv.width, cs = W0 / size, bg = BT.css("--ink3"), rule = BT.css("--rule"), a = BT.css("--a"),
      copper = BT.css("--a2"), muted = BT.css("--muted"), ok = BT.css("--ok");
    cx.fillStyle = bg; cx.fillRect(0, 0, W0, W0);
    // solder-mask texture: faint grid of vias
    cx.fillStyle = rule;
    for (var gy = 0; gy < size; gy++) for (var gx = 0; gx < size; gx++) {
      cx.globalAlpha = .55; cx.fillRect(gx * cs + 1, gy * cs + 1, cs - 2, cs - 2); cx.globalAlpha = 1;
    }
    cx.lineCap = "round";
    for (var i = 0; i < grid.length; i++) {
      var x = (i % size) * cs + cs / 2, y = ((i / size) | 0) * cs + cs / 2, m = grid[i], on = lit[i];
      cx.fillStyle = bg; cx.fillRect(x - cs / 2 + 3, y - cs / 2 + 3, cs - 6, cs - 6);
      cx.strokeStyle = on ? a : copper; cx.globalAlpha = on ? 1 : .55; cx.lineWidth = cs * .16;
      if (on && !BT.reduced) { cx.shadowColor = a; cx.shadowBlur = cs * .25; }
      DIRS.forEach(function (d) { if (m & d[0]) { cx.beginPath(); cx.moveTo(x, y); cx.lineTo(x + d[1] * cs / 2, y + d[2] * cs / 2); cx.stroke(); } });
      cx.shadowBlur = 0; cx.globalAlpha = 1;
      if (i === src) { // battery
        cx.fillStyle = a; cx.fillRect(x - cs * .26, y - cs * .18, cs * .52, cs * .36);
        cx.fillRect(x + cs * .26, y - cs * .08, cs * .06, cs * .16);
        cx.fillStyle = bg; cx.font = "700 " + Math.round(cs * .22) + "px " + BT.css("--mono");
        cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillText("+  −", x, y + 1);
      } else if (bits(m) === 1) { // LED
        cx.beginPath(); cx.arc(x, y, cs * .2, 0, 7);
        cx.fillStyle = on ? ok : bg; if (on && !BT.reduced) { cx.shadowColor = ok; cx.shadowBlur = cs * .45; }
        cx.fill(); cx.shadowBlur = 0; cx.lineWidth = cs * .05; cx.strokeStyle = on ? ok : muted; cx.stroke();
      } else { // solder pad
        cx.beginPath(); cx.arc(x, y, cs * .11, 0, 7); cx.fillStyle = on ? a : copper; cx.globalAlpha = on ? 1 : .7; cx.fill(); cx.globalAlpha = 1;
      }
    }
    if (document.activeElement === cv) {
      var cxp = (cur % size) * cs, cyp = ((cur / size) | 0) * cs;
      cx.strokeStyle = BT.css("--paper"); cx.lineWidth = 3; cx.setLineDash([8, 6]); cx.strokeRect(cxp + 4, cyp + 4, cs - 8, cs - 8); cx.setLineDash([]);
    }
  }

  cv.addEventListener("pointerdown", function (ev) {
    var r = cv.getBoundingClientRect(), x = Math.floor((ev.clientX - r.left) / r.width * size), y = Math.floor((ev.clientY - r.top) / r.height * size);
    if (x < 0 || y < 0 || x >= size || y >= size) return;
    cur = y * size + x; turn(cur, ev.button === 2 || ev.shiftKey); ev.preventDefault();
  });
  cv.addEventListener("contextmenu", function (e) { e.preventDefault(); });
  cv.addEventListener("keydown", function (e) {
    var x = cur % size, y = (cur / size) | 0, k = e.key;
    if (k === "ArrowLeft") x = Math.max(0, x - 1); else if (k === "ArrowRight") x = Math.min(size - 1, x + 1);
    else if (k === "ArrowUp") y = Math.max(0, y - 1); else if (k === "ArrowDown") y = Math.min(size - 1, y + 1);
    else if (k === " " || k === "Enter") { turn(cur, e.shiftKey); e.preventDefault(); return; } else return;
    cur = y * size + x; e.preventDefault(); draw();
  });
  cv.addEventListener("focus", draw); cv.addEventListener("blur", draw);
  el("new").onclick = function () { start(false); };
  el("daily").onclick = function () { start(true); };
  el("again").onclick = function () { start(false); cv.focus(); };
  el("size").onchange = function () { size = +this.value; start(daily); };
  document.addEventListener("skin", draw);
  start(false);
})();
