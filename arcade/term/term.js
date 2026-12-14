/* Bench Terminal: retro terminal + "diag" fault-finding game for benchtested.dev. MIT licence. */
(function () {
  var out = document.getElementById("out"), inp = document.getElementById("in"), term = document.getElementById("term");
  var hist = [], hi = 0, board = null, wins = 0;

  function line(t, cls) { var d = document.createElement("div"); d.className = "l" + (cls ? " " + cls : ""); d.textContent = t; out.appendChild(d); term.scrollTop = term.scrollHeight; }
  function lines(t, cls) { t.split("\n").forEach(function (s) { line(s, cls); }); }

  var SCHEM = [
    " 12V >--[F1]--TP1--|>|--TP2--[ U1 5V ]--TP3--[R1]--TP4--(LED1)--GND",
    "                   D1    |               |          |",
    "                        C1              C2         R2",
    "                         |               |          +--TP5--> MCU sense",
    "                        GND             GND        R3",
    "                                                    |",
    "                                                   GND"].join("\n");
  var NORMAL = { TP1: 12.0, TP2: 11.3, TP3: 5.0, TP4: 2.02, TP5: 2.5 };
  var PARTS = ["F1", "D1", "C1", "U1", "C2", "R1", "LED1", "R2", "R3"];
  var FAULTS = {
    F1: { sym: "Board is dead. Nothing lights.", tp: { TP1: 0, TP2: 0, TP3: 0, TP4: 0, TP5: 0 } },
    D1: { sym: "Board is dead. Nothing lights.", tp: { TP2: 0, TP3: 0, TP4: 0, TP5: 0 } },
    U1: { sym: "LED is dark and the MCU won't boot.", tp: { TP3: 0, TP4: 0, TP5: 0 } },
    C2: { sym: "LED is dark, the MCU won't boot, and something smells warm.", tp: { TP3: .03, TP4: 0, TP5: .01 }, hot: "U1" },
    C1: { sym: "Board is dead and the input supply is current-limiting.", tp: { TP1: .41, TP2: 0, TP3: 0, TP4: 0, TP5: 0 }, hot: "D1" },
    R1: { sym: "MCU runs, but the power LED is dark.", tp: { TP4: 0 } },
    LED1: { sym: "MCU runs, but the power LED is dark.", tp: { TP4: 5.0 } },
    R2: { sym: "LED is on, but the MCU reports 0 V on its supply sense.", tp: { TP5: 0 } },
    R3: { sym: "LED is on, but the MCU reports 5 V on a 2.5 V sense line.", tp: { TP5: 5.0 } }
  };
  function noise(v) { return v === 0 ? (Math.random() * .004).toFixed(3) : (v + (Math.random() - .5) * v * .01).toFixed(2); }

  var FILES = {
    "readme.txt": "benchtested.dev arcade terminal.\nBreak what works. Fix what breaks. Build what's missing.\nTry: diag, play trace, ls, fortune",
    "motto.txt": "Break what works. Fix what breaks. Build what's missing.\nIf it passes, it ships to benchtested.dev.",
    "projects.txt": "ReduxOS ............ /ReduxOS-Allwinner-H700/\nPoseidon ADV ....... /poseidon_adv/\nOBD-II Scan Tool ... github.com/wilcox101-maker/Open-Source-OBDII-Scan-Tool\nLED light bar ...... /KITT-LED-Strip-Car-Mod/simulator/\nType: open <name> (redux, poseidon, obd, lightbar)",
    "games.txt": "play trace   Trace Fix, rotate traces until every LED lights\nplay ping    Ping, tag sonar contacts before they fade\nplay bands   Band Rush, read resistor colour codes\ndiag         right here: find the fault on a dead board"
  };
  var FORTUNES = ["Measure twice, solder once.", "If the board is warm and the LED is dark, check what's shorting the rail.",
    "A fuse that blows twice is telling you something.", "Flux is cheap. Lifted pads are not.", "Ground your scope probe before you trust it.",
    "Check the cable before you check the code.", "Every 'it worked yesterday' has a diff.", "Read the datasheet. Then read the errata.",
    "Decouple close to the pin.", "Write down the result, even when it fails."];
  var OPEN = { redux: "/ReduxOS-Allwinner-H700/", poseidon: "/poseidon_adv/", obd: "https://github.com/wilcox101-maker/Open-Source-OBDII-Scan-Tool",
    lightbar: "/KITT-LED-Strip-Car-Mod/simulator/", workshop: "/workshop/", arcade: "/arcade/", home: "/" };

  function newBoard() {
    var f = PARTS[Math.floor(Math.random() * PARTS.length)];
    board = { fault: f, probes: 0, done: false };
    lines("── new board on the bench ─────────────────", "a");
    line("Ticket: " + FAULTS[f].sym);
    line("Commands: schem, probe TP1..TP5, touch <part>, fix <part>. Each probe or touch costs 1, a wrong fix costs 3.", "m");
  }
  function probe(tp) {
    if (!board || board.done) return line("No board on the bench. Type diag.", "m");
    tp = (tp || "").toUpperCase(); if (!(tp in NORMAL)) return line("Probe where? TP1 to TP5.", "bad");
    board.probes++; var F = FAULTS[board.fault], v = tp in F.tp ? F.tp[tp] : NORMAL[tp];
    line(tp + " = " + noise(v) + " V  (probe " + board.probes + ")", "ok");
  }
  function touch(p) {
    if (!board || board.done) return line("No board on the bench. Type diag.", "m");
    p = (p || "").toUpperCase(); if (PARTS.indexOf(p) < 0) return line("Touch what? Parts: " + PARTS.join(" "), "bad");
    board.probes++; var F = FAULTS[board.fault];
    line(p + (F.hot === p ? " is hot. Don't hold it." : " feels cool.") + "  (probe " + board.probes + ")", F.hot === p ? "bad" : "ok");
  }
  function fix(p) {
    if (!board || board.done) return line("No board on the bench. Type diag.", "m");
    p = (p || "").toUpperCase(); if (PARTS.indexOf(p) < 0) return line("Fix what? Parts: " + PARTS.join(" "), "bad");
    if (p === board.fault) {
      board.done = true; wins++; var best = BT.best("diag", board.probes, true);
      line("Swapped " + p + ". Power on... LED lit, MCU reports 2.50 V. Fixed in " + board.probes + " probe" + (board.probes === 1 ? "" : "s") + ".", "ok");
      line(best === board.probes ? "New best." : "Best so far: " + best + ".", "m"); line("Type diag for another board.", "m");
    } else { board.probes += 3; line("Swapped " + p + ". Power on... still broken. (+3, now " + board.probes + ")", "bad"); }
  }

  var CMDS = {
    help: function () { lines("help            this list\nls, cat <file>  read the files\ndiag            get a broken board to fix\nschem           show the board schematic\nprobe <TPn>     measure a test point to ground\ntouch <part>    feel a part for heat\nfix <part>      replace a part\nplay <game>     trace, ping, bands\nopen <name>     redux, poseidon, obd, lightbar, workshop\nskin <name>     bench, phosphor, amber\nfortune, date, whoami, echo, history, clear"); },
    ls: function () { line(Object.keys(FILES).join("  ")); },
    cat: function (a) { var f = FILES[(a[0] || "").toLowerCase()]; f ? lines(f) : line("cat: " + (a[0] || "") + ": no such file", "bad"); },
    diag: newBoard, schem: function () { lines(SCHEM, "a"); line("Normal: TP1 12 V, TP2 about 11.3 V, TP3 5 V, TP4 about 2 V, TP5 2.5 V", "m"); },
    probe: function (a) { probe(a[0]); }, touch: function (a) { touch(a[0]); }, fix: function (a) { fix(a[0]); },
    play: function (a) { var g = (a[0] || "").toLowerCase(); if (["trace", "ping", "bands"].indexOf(g) < 0) return line("play what? trace, ping or bands", "bad"); line("Loading " + g + "...", "m"); setTimeout(function () { location.href = "/arcade/" + g + "/"; }, 400); },
    open: function (a) { var u = OPEN[(a[0] || "").toLowerCase()]; if (!u) return line("open what? " + Object.keys(OPEN).join(", "), "bad"); line("Opening " + u, "m"); setTimeout(function () { location.href = u; }, 400); },
    skin: function (a) { var m = { bench: "workbench", phosphor: "phosphor", amber: "amber" }[(a[0] || "").toLowerCase()];
      var b = m && document.querySelector('.skins button[data-skin="' + m + '"]'); b ? (b.click(), line("Look: " + a[0], "ok")) : line("skin bench | phosphor | amber", "bad"); },
    fortune: function () { line(FORTUNES[Math.floor(Math.random() * FORTUNES.length)], "a"); },
    date: function () { line(new Date().toString()); }, whoami: function () { line("guest (boards fixed this visit: " + wins + ")"); },
    echo: function (a) { line(a.join(" ")); }, history: function () { hist.forEach(function (h, i) { line(String(i + 1).padStart(3) + "  " + h); }); },
    clear: function () { out.innerHTML = ""; },
    sudo: function () { line("guest is not in the sudoers file. This incident will be reported to the bench.", "bad"); },
    exit: function () { line("There is no escape. Try: open home", "m"); }
  };
  function run(s) {
    line("guest@bench:~$ " + s, "m"); s = s.trim(); if (!s) return;
    hist.push(s); hi = hist.length;
    var p = s.split(/\s+/), c = p.shift().toLowerCase();
    (CMDS[c] || function () { line(c + ": command not found. Try help.", "bad"); })(p);
  }
  document.getElementById("f").addEventListener("submit", function (e) { e.preventDefault(); run(inp.value); inp.value = ""; });
  inp.addEventListener("keydown", function (e) {
    if (e.key === "ArrowUp") { if (hi > 0) inp.value = hist[--hi]; e.preventDefault(); }
    else if (e.key === "ArrowDown") { hi = Math.min(hist.length, hi + 1); inp.value = hist[hi] || ""; e.preventDefault(); }
    else if (e.key === "Tab") { var v = inp.value.toLowerCase(), m = Object.keys(CMDS).filter(function (k) { return k.indexOf(v) === 0; });
      if (v && m.length === 1) inp.value = m[0] + " "; else if (m.length > 1 && v) line(m.join("  "), "m"); e.preventDefault(); }
  });
  term.addEventListener("click", function () { if (!getSelection().toString()) inp.focus({ preventScroll: true }); });
  document.querySelectorAll(".keys button").forEach(function (b) { b.addEventListener("click", function () {
    var k = b.getAttribute("data-k"); if (/ $/.test(k)) { inp.value = k; inp.focus(); } else run(k); }); });
  lines("BENCH-OS 1.0  (c) wilcox101-maker  ·  type help\n" + FILES["motto.txt"].split("\n")[0], "a");
  line("");
})();
