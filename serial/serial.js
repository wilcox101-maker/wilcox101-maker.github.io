// benchtested.dev serial monitor: Web Serial, all local. No network calls.
(() => {
  const $ = s => document.querySelector(s);
  if (!("serial" in navigator)) { $("#unsupported").hidden = false; $("#connect").disabled = true; return; }
  const term = $("#term"), dec = new TextDecoder();
  let port = null, reader = null, keep = false, atStart = true, log = [];
  const MAX = 20000;
  const now = () => new Date().toISOString().slice(11, 23);
  const hex = b => Array.from(b, x => x.toString(16).padStart(2, "0")).join(" ");
  function add(text, cls) {
    let t = text;
    if ($("#ts").checked) {
      t = t.split(/(\n)/).map(p => { if (p === "\n") { atStart = true; return p; } if (!p) return p;
        const s = (atStart ? "[" + now() + "] " : "") + p; atStart = false; return s; }).join("");
    } else if (text.endsWith("\n")) atStart = true; else if (text) atStart = false;
    log.push(t);
    const span = document.createElement("span"); if (cls) span.className = cls; span.textContent = t;
    term.appendChild(span);
    while (term.childNodes.length > MAX) term.removeChild(term.firstChild);
    if (log.length > MAX * 2) log = log.slice(-MAX);
    if ($("#scroll").checked) term.scrollTop = term.scrollHeight;
  }
  const sys = m => add((atStart ? "" : "\n") + "-- " + m + " --\n", "sys");
  function ui(on) {
    $("#connect").textContent = on ? "Disconnect" : "Connect";
    for (const id of ["#reset", "#line", "#sendbtn"]) $(id).disabled = !on;
    $("#baud").disabled = on;
    $("#state").textContent = on ? "Connected at " + $("#baud").value + " baud." : "Not connected.";
  }
  async function readLoop() {
    while (port && port.readable && keep) {
      reader = port.readable.getReader();
      try {
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          if (value) add($("#hex").checked ? hex(value) + "\n" : dec.decode(value, { stream: true }));
        }
      } catch (e) { sys("read error: " + e.message); }
      finally { reader.releaseLock(); reader = null; }
    }
  }
  async function connect() {
    try {
      port = await navigator.serial.requestPort();
      await port.open({ baudRate: Number($("#baud").value), bufferSize: 65536 });
      keep = true; ui(true);
      const i = port.getInfo();
      sys("connected" + (i.usbVendorId ? ", USB " + i.usbVendorId.toString(16).padStart(4, "0") + ":" +
        (i.usbProductId || 0).toString(16).padStart(4, "0") : "") + ", " + $("#baud").value + " baud");
      readLoop().then(async () => { try { await port.close(); } catch (_) {} port = null; ui(false); sys("disconnected"); });
    } catch (e) { if (e.name !== "NotFoundError") sys("could not open the port: " + e.message); port = null; }
  }
  async function disconnect() { keep = false; try { await reader.cancel(); } catch (_) {} }
  $("#connect").addEventListener("click", () => (port ? disconnect() : connect()));
  navigator.serial.addEventListener("disconnect", e => { if (port && e.target === port) disconnect(); });
  $("#send").addEventListener("submit", async ev => {
    ev.preventDefault();
    if (!port || !port.writable) return;
    const text = $("#line").value; let bytes;
    if ($("#sendhex").checked) {
      const c = text.replace(/0x|[\s,]/gi, "");
      if (!/^([0-9a-f]{2})*$/i.test(c)) { sys("hex send: use pairs like 01 a0 ff"); return; }
      bytes = Uint8Array.from(c.match(/../g) || [], h => parseInt(h, 16));
    } else bytes = new TextEncoder().encode(text + $("#eol").value.replace(/\\r/g, "\r").replace(/\\n/g, "\n"));
    const w = port.writable.getWriter();
    try { await w.write(bytes); add((atStart ? "" : "\n") + "> " + ($("#sendhex").checked ? hex(bytes) : text) + "\n", "tx"); }
    finally { w.releaseLock(); }
    $("#line").value = "";
  });
  $("#reset").addEventListener("click", async () => {
    if (!port) return;
    await port.setSignals({ dataTerminalReady: false, requestToSend: true });
    await new Promise(r => setTimeout(r, 120));
    await port.setSignals({ dataTerminalReady: false, requestToSend: false });
    sys("reset pulse sent");
  });
  $("#clear").addEventListener("click", () => { term.replaceChildren(); log = []; atStart = true; });
  $("#save").addEventListener("click", () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([log.join("")], { type: "text/plain" }));
    a.download = "serial-" + new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19) + ".log";
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
})();
