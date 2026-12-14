// Ask the bench: posts to the same benchtestlab.dev endpoint as the contact form, topic "Bench request".
(() => {
  const f = document.getElementById("ask"), status = document.getElementById("a-status");
  if (!f) return;
  f.addEventListener("submit", async ev => {
    ev.preventDefault();
    const v = k => f.elements.namedItem(k).value.trim();
    if (v("what").length < 5) { status.textContent = "Please say what should be tested."; return; }
    const token = (f.querySelector("[name=cf-turnstile-response]") || {}).value || "";
    if (!token) { status.textContent = "Please wait for the spam check to finish, then send again."; return; }
    const message = ["Project: " + v("project"), "Board: " + (v("board") || "(not given)"), "", v("what")].join("\n");
    const btn = f.querySelector("button[type=submit]");
    btn.disabled = true; status.textContent = "Sending…";
    try {
      const r = await fetch(f.dataset.endpoint, {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ topic: "Bench request", name: v("name"), email: v("email"), message,
                               website: v("website"), token }),
      });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || "HTTP " + r.status);
      f.reset(); status.textContent = "Sent. Thank you! It joins the bench queue.";
    } catch (e) {
      status.textContent = "Not sent: " + e.message + ". You can open a GitHub issue instead (below).";
    } finally {
      btn.disabled = false;
      if (window.turnstile) window.turnstile.reset();
    }
  });
})();
