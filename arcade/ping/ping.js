/* Ping: an original sonar reflex game for benchtested.dev. MIT licence. */
(function () {
  var cv = document.getElementById("c"), cx = cv.getContext("2d"), S = cv.width, R = S / 2 - 18, C = S / 2;
  var el = function (id) { return document.getElementById(id); };
  var ang = 0, speed = 1.5, contacts = [], fx = [], score = 0, lost = 0, tags = 0, level = 1, running = false, last = 0, spawnT = 0;
  var sound = false, ac = null;

  function beep(f, d, v) {
    if (!sound) return;
    try { ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      var o = ac.createOscillator(), g = ac.createGain(); o.type = "sine"; o.frequency.value = f;
      g.gain.setValueAtTime(v || .12, ac.currentTime); g.gain.exponentialRampToValueAtTime(.0001, ac.currentTime + d);
      o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + d); } catch (e) {}
  }
  function spawn() {
    var a = Math.random() * Math.PI * 2, r = R * (.18 + Math.random() * .76);
    // a contact lives for about 2.2 sweeps; drifting slowly
    contacts.push({ a: a, r: r, life: (Math.PI * 2 / speed) * (2.4 - Math.min(1.2, level * .12)), age: 0, glow: 0,
      da: (Math.random() - .5) * .08, size: 10 + Math.random() * 8 });
  }
  function reset() {
    ang = 0; speed = 1.5; contacts = []; fx = []; score = 0; lost = 0; tags = 0; level = 1; spawnT = 0; hud();
  }
  function hud() {
    el("score").textContent = score; el("lvl").textContent = level; el("lost").textContent = lost + "/5";
    var b = BT.best("ping"); el("best").textContent = b == null ? "–" : b;
  }
  function angDiff(a, b) { var d = (a - b) % (Math.PI * 2); if (d < 0) d += Math.PI * 2; return d; }

  function step(t) {
    var dt = Math.min(.05, (t - last) / 1000 || 0); last = t;
    if (running) {
      var prev = ang; ang = (ang + speed * dt) % (Math.PI * 2);
      spawnT -= dt; if (spawnT <= 0) { spawn(); spawnT = Math.max(.5, 1.4 - level * .1) * (0.6 + Math.random() * .8); }
      contacts.forEach(function (c) {
        c.age += dt; c.a += c.da * dt; c.glow = Math.max(0, c.glow - dt * (0.6 + level * .06));
        if (angDiff(ang, c.a) < speed * dt + .001 || (prev > ang && angDiff(ang, c.a) < ang + .001)) { c.glow = 1; beep(880 + (1 - c.r / R) * 500, .18, .06); }
      });
      contacts = contacts.filter(function (c) {
        if (c.age > c.life) { lost++; fx.push({ x: C + Math.cos(c.a) * c.r, y: C + Math.sin(c.a) * c.r, t: 0, bad: true }); beep(180, .3, .1); hud(); return false; }
        return true;
      });
      if (lost >= 5) end();
    }
    fx.forEach(function (f) { f.t += dt; }); fx = fx.filter(function (f) { return f.t < .8; });
    draw(); requestAnimationFrame(step);
  }
  function draw() {
    var a = BT.css("--a"), bg = BT.css("--ink3"), rule = BT.css("--rule"), muted = BT.css("--muted"), ok = BT.css("--ok"), bad = BT.css("--bad");
    cx.fillStyle = bg; cx.fillRect(0, 0, S, S);
    cx.strokeStyle = rule; cx.lineWidth = 2;
    for (var i = 1; i <= 4; i++) { cx.beginPath(); cx.arc(C, C, R * i / 4, 0, 7); cx.stroke(); }
    cx.beginPath(); cx.moveTo(C - R, C); cx.lineTo(C + R, C); cx.moveTo(C, C - R); cx.lineTo(C, C + R); cx.stroke();
    cx.fillStyle = muted; cx.font = "600 16px " + BT.css("--mono"); cx.textAlign = "center";
    ["000", "090", "180", "270"].forEach(function (s, k) { var q = -Math.PI / 2 + k * Math.PI / 2;
      cx.fillText(s, C + Math.cos(q) * (R + 1) , C + Math.sin(q) * (R + 1) + (k === 0 ? -4 : k === 2 ? 14 : 5)); });
    // sweep wedge with afterglow
    var steps = BT.reduced ? 1 : 28;
    for (var j = 0; j < steps; j++) {
      cx.beginPath(); cx.moveTo(C, C); cx.arc(C, C, R, ang - (j + 1) * .02, ang - j * .02); cx.closePath();
      cx.fillStyle = a; cx.globalAlpha = .28 * (1 - j / steps); cx.fill();
    }
    cx.globalAlpha = 1; cx.strokeStyle = a; cx.lineWidth = 3; cx.beginPath(); cx.moveTo(C, C); cx.lineTo(C + Math.cos(ang) * R, C + Math.sin(ang) * R); cx.stroke();
    contacts.forEach(function (c) {
      if (c.glow <= 0) return;
      var x = C + Math.cos(c.a) * c.r, y = C + Math.sin(c.a) * c.r;
      cx.globalAlpha = c.glow; cx.fillStyle = a; if (!BT.reduced) { cx.shadowColor = a; cx.shadowBlur = 18; }
      cx.beginPath(); cx.arc(x, y, c.size * (.6 + .4 * c.glow), 0, 7); cx.fill(); cx.shadowBlur = 0;
    });
    cx.globalAlpha = 1;
    fx.forEach(function (f) {
      cx.strokeStyle = f.bad ? bad : ok; cx.globalAlpha = 1 - f.t / .8; cx.lineWidth = 3;
      cx.beginPath(); cx.arc(f.x, f.y, 14 + f.t * 60, 0, 7); cx.stroke();
      if (f.txt) { cx.fillStyle = ok; cx.font = "700 22px " + BT.css("--mono"); cx.fillText(f.txt, f.x, f.y - 20 - f.t * 30); }
    });
    cx.globalAlpha = 1; cx.fillStyle = a; cx.beginPath(); cx.arc(C, C, 5, 0, 7); cx.fill();
  }
  function tap(ev) {
    if (!running) return;
    var r = cv.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width * S, y = (ev.clientY - r.top) / r.height * S;
    var hit = null, hd = 1e9;
    contacts.forEach(function (c) { if (c.glow <= .02) return; var dx = C + Math.cos(c.a) * c.r - x, dy = C + Math.sin(c.a) * c.r - y, d = Math.hypot(dx, dy);
      if (d < 46 && d < hd) { hd = d; hit = c; } });
    if (hit) {
      var pts = Math.round(10 + hit.glow * 40) * level; score += pts; tags++;
      fx.push({ x: C + Math.cos(hit.a) * hit.r, y: C + Math.sin(hit.a) * hit.r, t: 0, txt: "+" + pts });
      contacts.splice(contacts.indexOf(hit), 1); beep(1320, .12, .1);
      if (tags % 10 === 0) { level++; speed += .2; beep(660, .25, .1); }
    } else { score = Math.max(0, score - 15); fx.push({ x: x, y: y, t: 0, bad: true }); }
    hud(); ev.preventDefault();
  }
  function end() {
    running = false; var b = BT.best("ping", score); hud();
    el("ovh").textContent = "Watch over"; el("ovp").textContent = "Score " + score + " at depth " + level + (b === score && score > 0 ? ". New best." : ". Best: " + b + ".");
    el("go").textContent = "Dive again"; el("ov").hidden = false; el("go").focus();
  }
  el("go").onclick = function () { reset(); el("ov").hidden = true; running = true; };
  el("snd").onclick = function () { sound = !sound; this.setAttribute("aria-pressed", sound); this.textContent = sound ? "Sound on" : "Sound off"; if (sound) beep(880, .15); };
  cv.addEventListener("pointerdown", tap);
  hud(); requestAnimationFrame(step);
})();
