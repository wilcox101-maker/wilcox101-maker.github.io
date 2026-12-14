// Contact form: posts JSON to the benchtestlab.dev endpoint, which checks Turnstile and emails the inbox.
(() => {
  const f = document.getElementById("contact"), status = document.getElementById("c-status");
  if (!f) return;
  f.addEventListener("submit", async ev => {
    ev.preventDefault();
    const v = k => f.elements.namedItem(k).value;
    const msg = v("message").trim();
    if (msg.length < 5) { status.textContent = "Please write a message first."; return; }
    const token = (f.querySelector("[name=cf-turnstile-response]") || {}).value || "";
    if (!token) { status.textContent = "Please wait for the spam check to finish, then send again."; return; }
    const btn = f.querySelector("button[type=submit]");
    btn.disabled = true; status.textContent = "Sending…";
    try {
      const r = await fetch(f.dataset.endpoint, {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ topic: v("topic"), name: v("name"), email: v("email"), message: msg,
                               website: v("website"), token }),
      });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || "HTTP " + r.status);
      f.reset(); status.textContent = "Sent. Thank you!";
    } catch (e) {
      status.textContent = "Not sent: " + e.message + ". You can email hell0w0rld@benchtested.dev instead.";
    } finally {
      btn.disabled = false;
      if (window.turnstile) window.turnstile.reset();
    }
  });
})();
