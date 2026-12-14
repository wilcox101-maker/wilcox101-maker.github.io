// The Dock (public): flash a released, bench-verified Poseidon ADV image from the browser.
// Loaded only when tools/pages.py has both gates open (board test passed + images built from the release tag).
// Before writing it checks, in the browser, that firmware.json still names the release commit and that each
// downloaded image matches its SHA-256 and size. After writing, esptool-js compares the chip's MD5 readback.
import { ESPLoader, Transport } from "./vendor/esptool-js/esptool.bundle.js";
import { md5 } from "./md5.js";

const $ = s => document.querySelector(s);
const box = $("#dock"), out = $("#dk-log"), bar = $("#dk-bar");
const term = {
  clean: () => (out.textContent = ""),
  writeLine: d => { out.textContent += d + "\n"; out.scrollTop = out.scrollHeight; },
  write: d => { out.textContent += d; out.scrollTop = out.scrollHeight; },
};
let index = null, transport = null, loader = null;

const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
const state = on => { $("#dk-write").disabled = !on; $("#dk-reset").disabled = !on; $("#dk-connect").disabled = on; };
async function busy(what, fn) {
  $("#dk-connect").disabled = $("#dk-write").disabled = $("#dk-reset").disabled = true;
  try { await fn(); } catch (e) { term.writeLine("[" + what + " failed] " + (e && e.message || e)); }
  state(!!loader);
}

async function loadIndex() {
  const r = await fetch(box.dataset.index, { cache: "no-store" });
  if (!r.ok) throw new Error("firmware index: HTTP " + r.status);
  const d = await r.json();
  if (d.commit !== box.dataset.commit)
    throw new Error("the web images changed since this page was built and are no longer the release build. Try again later.");
  return d;
}

if (!("serial" in navigator)) {
  $("#dk-connect").disabled = true;
  term.writeLine("This browser has no Web Serial. Use desktop Chrome or Edge.");
}

$("#dk-connect").addEventListener("click", () => busy("connect", async () => {
  index = await loadIndex();
  const t = index.targets[$("#dk-target").value];
  const port = await navigator.serial.requestPort();
  const tr = new Transport(port, false);
  const l = new ESPLoader({ transport: tr, baudrate: Number(t.baud) || 921600, terminal: term });
  try {
    const chip = await l.main();
    if (!String(chip).toUpperCase().startsWith(t.chip.toUpperCase()))
      throw new Error("this board is " + chip + ", but " + t.name + " needs an " + t.chip);
    transport = tr; loader = l;
    term.writeLine("Connected: " + chip);
  } catch (e) {
    await tr.disconnect().catch(() => {});
    throw new Error((e && e.message || e) + ". If the board wasn't found: hold BOOT, tap RESET, release BOOT, then Connect again.");
  }
}));

$("#dk-write").addEventListener("click", () => busy("flash", async () => {
  index = await loadIndex();
  const t = index.targets[$("#dk-target").value];
  if (!t || !t.verified) throw new Error("that target is not bench-verified");
  const base = new URL(box.dataset.index, location.href);
  const files = [];
  for (const p of t.parts) {
    term.writeLine("Downloading " + p.url.split("/").pop() + "…");
    const r = await fetch(new URL(p.url, base), { cache: "no-store" });
    if (!r.ok) throw new Error("download: HTTP " + r.status);
    const buf = await r.arrayBuffer();
    const sum = hex(await crypto.subtle.digest("SHA-256", buf));
    if (buf.byteLength !== p.size || sum !== p.sha256) throw new Error("checksum mismatch, nothing written (got " + sum + ")");
    term.writeLine("SHA-256 OK " + sum);
    files.push({ data: new Uint8Array(buf), address: p.offset });
  }
  if (!confirm("Flash " + t.name + " (" + index.version + ") to the connected board? This replaces its firmware.")) return;
  const total = files.reduce((n, f) => n + f.data.length, 0), done = files.map(() => 0);
  await loader.writeFlash({
    fileArray: files,
    flashSize: t.flashSize || "keep", flashMode: t.flashMode || "keep", flashFreq: t.flashFreq || "keep",
    eraseAll: false, compress: true,
    calculateMD5Hash: image => md5(image),
    reportProgress: (i, w, s) => { done[i] = w / s * files[i].data.length; bar.style.width = (100 * done.reduce((a, b) => a + b, 0) / total).toFixed(1) + "%"; },
  });
  bar.style.width = "100%";
  term.writeLine("Done: the board's MD5 readback matches. Press Reset & disconnect to boot it.");
}));

$("#dk-reset").addEventListener("click", () => busy("reset", async () => {
  try { await loader.after("hard_reset"); }
  finally { await transport.disconnect(); loader = null; transport = null; term.writeLine("Board reset, port closed."); }
}));
