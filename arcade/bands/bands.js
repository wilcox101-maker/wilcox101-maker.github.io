/* Band Rush: resistor colour-code quiz for benchtested.dev. MIT licence. */
(function () {
  var COL = [["black", "#111"], ["brown", "#7B4A21"], ["red", "#E02A2A"], ["orange", "#F28A1A"], ["yellow", "#F2D21A"],
    ["green", "#22A84A"], ["blue", "#2A6BE0"], ["violet", "#8B3FD9"], ["grey", "#8C8C8C"], ["white", "#F4F4F4"]];
  var GOLD = ["gold", "#C9A227"], SILVER = ["silver", "#C0C6CC"];
  var E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82];
  var E24 = [10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91];
  var el = function (id) { return document.getElementById(id); }, cv = el("c"), cx = cv.getContext("2d");
  var q = null, score = 0, streak = 0, left = 60, timer = 0, playing = false, practice = false, locked = false;

  function fmt(v) {
    var u = [[1e6, "M"], [1e3, "k"], [1, ""]];
    for (var i = 0; i < u.length; i++) if (v >= u[i][0]) { var n = +(v / u[i][0]).toPrecision(3); return String(n) + " " + u[i][1] + "Ω"; }
    return +v.toPrecision(3) + " Ω";
  }
  function pick(a) { return a[Math.floor(Math.random() * a.length)]; }
  function make() {
    var five = streak >= 5 && Math.random() < .5, base, digits, mexp, bands;
    if (five) { base = pick(E24) * 10 + (Math.random() < .3 ? pick([1, 2, 5]) : 0); digits = String(base).split("").map(Number); mexp = Math.floor(Math.random() * 5) - 1; }
    else { base = pick(E12); digits = String(base).split("").map(Number); mexp = Math.floor(Math.random() * 7) - 1; }
    var value = base * Math.pow(10, mexp);
    bands = digits.map(function (d) { return COL[d]; });
    bands.push(mexp === -1 ? GOLD : mexp === -2 ? SILVER : COL[mexp]);
    bands.push(five ? COL[1] : pick([GOLD, GOLD, SILVER]));
    // distractors: wrong decade, swapped digits, neighbouring standard value
    var opts = [value], tries = 0;
    var cands = [value * 10, value / 10, value * 100, +(String(base).split("").reverse().join("")) * Math.pow(10, mexp)];
    var series = five ? E24 : E12, k = series.indexOf(five ? Math.floor(base / 10) : base);
    if (k >= 0) { cands.push(series[(k + 1) % series.length] * (five ? 10 : 1) * Math.pow(10, mexp)); cands.push(series[(k + series.length - 1) % series.length] * (five ? 10 : 1) * Math.pow(10, mexp)); }
    cands.sort(function () { return Math.random() - .5; });
    while (opts.length < 4 && tries++ < 40) { var c = cands.length ? cands.pop() : value * pick([1000, .01, 3.3]);
      if (c >= .1 && c < 1e9 && opts.every(function (o) { return fmt(o) !== fmt(c); })) opts.push(c); }
    opts.sort(function () { return Math.random() - .5; });
    return { value: value, bands: bands, opts: opts };
  }
  function draw() {
    var W = cv.width, H = cv.height, bg = BT.css("--ink3");
    cx.fillStyle = bg; cx.fillRect(0, 0, W, H);
    cx.strokeStyle = "#B8BEC6"; cx.lineWidth = 8; cx.beginPath(); cx.moveTo(20, H / 2); cx.lineTo(W - 20, H / 2); cx.stroke();
    var x0 = 150, x1 = W - 150, y0 = H / 2 - 52, h = 104;
    cx.fillStyle = "#D9C49A"; cx.beginPath();
    if (cx.roundRect) cx.roundRect(x0, y0, x1 - x0, h, 46); else cx.rect(x0, y0, x1 - x0, h); cx.fill();
    cx.fillStyle = "rgba(255,255,255,.18)"; cx.fillRect(x0 + 30, y0 + 14, x1 - x0 - 60, 12);
    if (!q) return;
    var n = q.bands.length, bw = 26, gap = 22, start = x0 + 60;
    q.bands.forEach(function (b, i) {
      var x = i === n - 1 ? x1 - 60 - bw : start + i * (bw + gap);
      cx.fillStyle = b[1]; cx.fillRect(x, y0 + 2, bw, h - 4);
      cx.strokeStyle = "rgba(0,0,0,.25)"; cx.lineWidth = 1; cx.strokeRect(x + .5, y0 + 2.5, bw - 1, h - 5);
    });
    el("sr").textContent = "Bands: " + q.bands.map(function (b) { return b[0]; }).join(", ");
  }
  function next() {
    q = make(); locked = false; draw();
    var box = el("choices"); box.innerHTML = "";
    q.opts.forEach(function (v) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = fmt(v);
      b.onclick = function () { answer(v, b); }; box.appendChild(b);
    });
  }
  function answer(v, b) {
    if (locked || (!playing && !practice)) return; locked = true;
    var right = fmt(v) === fmt(q.value);
    if (right) { streak++; score += 1 + Math.floor(streak / 5); b.className = "ok"; }
    else { streak = 0; if (!practice) left = Math.max(0, left - 2); b.className = "no";
      Array.prototype.forEach.call(el("choices").children, function (x) { if (x.textContent === fmt(q.value)) x.className = "ok"; }); }
    hud(); setTimeout(next, right ? 280 : 1100);
  }
  function hud() {
    el("score").textContent = score; el("streak").textContent = streak; el("time").textContent = practice ? "∞" : left;
    var b = BT.best("bands"); el("best").textContent = b == null ? "–" : b;
  }
  function start(prac) {
    practice = prac; playing = !prac; score = 0; streak = 0; left = 60; clearInterval(timer);
    el("practice").setAttribute("aria-pressed", prac); el("chartbox").open = prac;
    if (!prac) timer = setInterval(function () { left--; hud(); if (left <= 0) stop(); }, 1000);
    hud(); next();
  }
  function stop() {
    clearInterval(timer); playing = false; locked = true; var b = BT.best("bands", score); hud();
    el("choices").innerHTML = '<p style="grid-column:1/-1;text-align:center">Time. ' + score + " points" + (b === score && score > 0 ? ", a new best." : ". Best " + b + ".") + "</p>";
  }
  el("chart").innerHTML = COL.concat([GOLD, SILVER]).map(function (c, i) {
    return '<span><i style="background:' + c[1] + '"></i>' + c[0] + " " + (i < 10 ? i : i === 10 ? "×0.1 ±5%" : "×0.01 ±10%") + "</span>";
  }).join("");
  el("go").onclick = function () { start(false); };
  el("practice").onclick = function () { start(true); };
  document.addEventListener("keydown", function (e) { var n = +e.key; if (n >= 1 && n <= 4) { var b = el("choices").children[n - 1]; if (b && b.tagName === "BUTTON") b.click(); } });
  document.addEventListener("skin", draw);
  hud(); draw();
})();
