"""Public bench resources on benchtested.dev: the bench board (/bench/), Ask the bench (/ask/), pin cards
(/pinouts/), a browser serial monitor (/serial/), rig files (/rigs/) and their index (/resources/).
Called from tools/pages.py build(); uses its page shell, fetch helpers and switches.

Sources, all public:
- content/bench-history.json: recorded bench runs, each row naming its source file in the project repo. A project's
  own docs/bench.json can carry a "history" array of the same rows; when it does, that wins.
- content/pinouts.json: pin cards, only pins a project repo states, each tagged bench or source.
- GitHub's git trees API: print and wiring files that already exist in the public repos (nothing is invented here).
"""
import hashlib, json, pathlib
from datetime import date

import pages
from pages import e, GH, SITE, Missing

ROOT = pages.ROOT
RAW = "https://raw.githubusercontent.com/wilcox101-maker/"

# Repos scanned for rig files (3D-print models and wiring diagrams) on their default branch.
RIG_REPOS = [("poseidon_adv", "Poseidon ADV"), ("ReduxOS-Allwinner-H700", "ReduxOS"),
             ("Open-Source-OBDII-Scan-Tool", "OBD-II Scan Tool"), ("KITT-LED-Strip-Car-Mod", "LED light bar"),
             ("Cardputer-ADV-CardUI", "CardUI Launcher"), ("ESP32-S3-ADV-Max", "ADV Max")]
PRINT_EXT = (".stl", ".3mf", ".step", ".stp", ".scad", ".obj", ".f3d", ".f3z")
CAD_EXT = (".kicad_sch", ".kicad_pcb", ".fzz", ".sch", ".brd")
WIRING_WORDS = ("wiring", "schematic", "pinout", "harness", "wire-diagram", "hookup")
WIRING_EXT = (".svg", ".png", ".jpg", ".jpeg", ".webp", ".pdf")
SKIP_DIRS = ("node_modules/", "vendor/", "third_party/", ".pio/", "build/")
MAX_HASH = 25 * 1024 * 1024

# Validated palette (dataviz validator, dark surface #15181D): pass, fix, fail. Never colour alone: every mark
# also carries its counts as text in the tooltip and the table.
C_PASS, C_FIX, C_FAIL = "#2DB870", "#4C8DFF", "#F0544A"

EXTRA_CSS = """
<style>
.ev{font:600 .68rem var(--mono);padding:1px 6px;border-radius:999px;border:1px solid var(--rule);white-space:nowrap}
.ev.bench{border-color:#2DB870;color:#2DB870}.ev.source{color:var(--muted)}
.board{margin:26px 0;break-inside:avoid;page-break-inside:avoid}
.board table td:nth-child(2){font-family:var(--mono);white-space:nowrap}
.runs td:first-child{white-space:nowrap}
.board table{table-layout:fixed}.board th:nth-child(1){width:52%}.board th:nth-child(3){width:20%}
.board .meta{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:4px 18px;font-size:.9rem;margin:6px 0 10px}
.board .meta b{display:block;font:600 .7rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.board h4{margin:14px 0 4px;font-size:.95rem}
.board ul{margin:10px 0 0;padding-left:18px;color:var(--muted);font-size:.88rem}
.tally{display:flex;gap:14px;flex-wrap:wrap;font:600 .85rem var(--mono)}
.tally span{white-space:nowrap}.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.chart{position:relative;overflow-x:auto}.chart svg{display:block;min-width:640px}
.tip{position:absolute;pointer-events:none;background:#090B0E;border:1px solid var(--rule);border-radius:8px;padding:8px 10px;
font-size:.82rem;max-width:300px;display:none;z-index:2}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:.85rem;color:var(--muted);margin:8px 0}
#term{background:#090B0E;border:1px solid var(--rule);border-radius:10px;height:52vh;min-height:280px;overflow:auto;
padding:10px 12px;font:.84rem/1.45 var(--mono);white-space:pre-wrap;word-break:break-all}
#term .tx{color:var(--a)}#term .sys{color:var(--muted);font-style:italic}#term .ts{color:#6B7380}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0}
.row select,.row input[type=text]{width:auto}.row input[type=text]{flex:1;min-width:200px;max-width:none}
.row label{display:inline-flex;gap:6px;align-items:center;margin:0;font-weight:400}
@media print{
 body{background:#fff;color:#000;font-size:11pt}.top,.foot,.hero .lede,.noprint{display:none}
 .hero{padding:0;border:0}.card{background:#fff;border:1px solid #999;border-top:3px solid #000;color:#000}
 th{color:#333}td,th{border-color:#bbb}.ev.bench{color:#000;border-color:#000}.ev.source{color:#444}
 .board{page-break-after:always}.board ul{color:#333}a{text-decoration:none}
}
</style>"""


def _fetch_json(url):
    return json.loads(pages._get(url))


# ------------------------------------------------------------------ bench board
def bench_data():
    seed = json.loads((ROOT / "content/bench-history.json").read_text(encoding="utf-8"))
    projects, runs = seed["projects"], list(seed["runs"])
    live = {}
    for p in projects:
        try:
            b = _fetch_json(f"{RAW}{p['repo']}/HEAD/docs/bench.json")
        except (Missing, ValueError):
            continue
        live[p["repo"]] = b
        if isinstance(b.get("history"), list) and b["history"]:
            runs = [r for r in runs if r["repo"] != p["repo"]]
            runs += [dict(r, repo=p["repo"]) for r in b["history"] if r.get("date") and r.get("source")]
    runs.sort(key=lambda r: (r["date"], r["label"]))
    return projects, runs, live


def _n(v):
    return 0 if v is None else int(v)


def _src(r):
    return f"{GH}{r['repo']}/blob/HEAD/{r['source']}"


def bench_chart(projects, runs):
    """One row per project, one mark per run on a shared date axis: a stacked bar (pass, fix, fail) or, for a
    diagnosis run with no counts, a hollow diamond. Single y meaning (count), no second axis."""
    dated = [p for p in projects if any(r["repo"] == p["repo"] for r in runs)]
    if not dated:
        return ""
    d0 = date.fromisoformat(min(r["date"] for r in runs))
    d1 = date.fromisoformat(max(r["date"] for r in runs))
    span = max((d1 - d0).days, 1)
    W, L, R, ROW, TOP = 920, 150, 40, 104, 16
    top = max(max(_n(r["pass"]) + _n(r["fix"]) + _n(r["fail"]) for r in runs), 1)
    H = TOP + ROW * len(dated) + 34
    x = lambda d: L + (date.fromisoformat(d) - d0).days / span * (W - L - R)
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="bc-t"><title id="bc-t">Bench runs '
           f'per project over time; each bar stacks passes, fixes and fails. The table below has every number.</title>']
    # month gridlines (recessive)
    m = date(d0.year, d0.month, 1)
    while m <= d1:
        if m >= d0:
            xm = x(m.isoformat())
            out.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{TOP}" y2="{H-30}" stroke="#242830"/>'
                       f'<text x="{xm:.1f}" y="{H-12}" fill="#9AA1AB" font-size="12" text-anchor="middle">'
                       f'{m.strftime("%b %Y")}</text>')
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    for i, p in enumerate(dated):
        base = TOP + ROW * (i + 1) - 12
        out.append(f'<line x1="{L}" x2="{W-R}" y1="{base}" y2="{base}" stroke="#2C313A"/>'
                   f'<text x="{L-12}" y="{base-4}" fill="#ECEEF0" font-size="13" text-anchor="end">{e(p["name"])}</text>')
        prev = -99.0
        for r in (r for r in runs if r["repo"] == p["repo"]):
            cx = max(x(r["date"]), prev + 16)  # keep close runs (same or next day) from overlapping
            prev = cx
            tip = (f'<b>{e(p["name"])} · {e(r["label"])}</b><br>{e(r["date"])}<br>'
                   + ("diagnosis run, no pass/fail count" if r["pass"] is None and r["fail"] is None else
                      f'{_n(r["pass"])} pass · {_n(r["fail"])} fail') + f' · {_n(r["fix"])} fixed<br>{e(r["summary"])}')
            g = f'<g class="mk" tabindex="0" data-tip="{e(tip)}">'
            if r["pass"] is None and r["fail"] is None:
                y = base - 8
                g += (f'<rect x="{cx-12}" y="{base-30}" width="24" height="30" fill="transparent"/>'
                      f'<path d="M{cx:.1f} {y-6} l6 6 l-6 6 l-6 -6z" fill="none" stroke="{C_FIX}" stroke-width="2"/>')
            else:
                hmax, y = ROW - 26, base
                g += f'<rect x="{cx-12}" y="{base-hmax-4}" width="24" height="{hmax+4}" fill="transparent"/>'
                for v, c in ((_n(r["pass"]), C_PASS), (_n(r["fix"]), C_FIX), (_n(r["fail"]), C_FAIL)):
                    if not v:
                        continue
                    h = max(v / top * hmax, 3)
                    g += f'<rect x="{cx-5:.1f}" y="{y-h:.1f}" width="10" height="{h:.1f}" rx="2" fill="{c}"/>'
                    y -= h + 2  # 2px surface gap between segments
            out.append(g + "</g>")
    out.append("</svg>")
    return "".join(out)


BENCH_JS = """<script>
(()=>{const c=document.querySelector('.chart'),t=c&&c.querySelector('.tip');if(!t)return;
const show=(g,ev)=>{t.innerHTML=g.dataset.tip;t.style.display='block';const b=c.getBoundingClientRect(),
r=g.getBoundingClientRect();let x=(ev&&ev.clientX||r.x+r.width/2)-b.left+c.scrollLeft+14,y=r.y-b.top-8;
if(x+t.offsetWidth>c.scrollLeft+c.clientWidth)x-=t.offsetWidth+28;t.style.left=x+'px';t.style.top=Math.max(0,y)+'px'};
c.querySelectorAll('.mk').forEach(g=>{g.addEventListener('mousemove',ev=>show(g,ev));g.addEventListener('focus',()=>show(g));
g.addEventListener('mouseleave',()=>t.style.display='none');g.addEventListener('blur',()=>t.style.display='none')})})();
</script>"""


def bench_page(projects, runs, live):
    rows = []
    for p in projects:
        mine = [r for r in runs if r["repo"] == p["repo"]]
        pa, fa, fx = (sum(_n(r[k]) for r in mine) for k in ("pass", "fail", "fix"))
        chip = e(live.get(p["repo"], {}).get("chip", ""))
        last = mine[-1]["date"] if mine else "—"
        rows.append((len(mine), last, f'<tr><td><a href="{GH}{p["repo"]}">{e(p["name"])}</a>'
                     + (f'<br><span class="pill">{chip}</span>' if chip else "") + f'</td><td>{len(mine) or "—"}</td>'
                     f'<td>{pa if mine else "—"}</td><td>{fx if mine else "—"}</td><td>{fa if mine else "—"}</td>'
                     f'<td>{last}</td></tr>'))
    rows.sort(key=lambda t: (-t[0], t[1]))
    board = ("<table><thead><tr><th>Project</th><th>Runs</th><th>Passes</th><th>Fixed</th><th>Fails</th>"
             "<th>Last run</th></tr></thead><tbody>" + "".join(r[2] for r in rows) + "</tbody></table>")
    nones = "".join(f'<li><b>{e(p["name"])}:</b> {e(p["none"])}</li>' for p in projects if p.get("none")
                    and not any(r["repo"] == p["repo"] for r in runs))
    log = "".join(
        f'<tr><td>{e(r["date"])}</td><td>{e(next(p["name"] for p in projects if p["repo"] == r["repo"]))}</td>'
        f'<td>{e(r["label"])}<br><span class="muted">{e(r["summary"])}</span></td>'
        f'<td>{"—" if r["pass"] is None else r["pass"]}</td><td>{_n(r["fix"])}</td>'
        f'<td>{"—" if r["fail"] is None else r["fail"]}</td>'
        f'<td><a href="{_src(r)}">{e(r["source"])}</a></td></tr>' for r in reversed(runs))
    legend = (f'<div class="legend"><span><i class="sw" style="background:{C_PASS}"></i>Pass</span>'
              f'<span><i class="sw" style="background:{C_FIX}"></i>Fixed on the bench</span>'
              f'<span><i class="sw" style="background:{C_FAIL}"></i>Fail</span>'
              f'<span>◇ Diagnosis run (no pass/fail count)</span></div>')
    body = f"""
<h2>The board</h2>
<p class="muted">Counted from each project's own bench notes. Only recorded results count: nothing tested in CI or on a
desk is here. Sorted by number of bench runs.</p>
{board}
{f'<ul class="muted">{nones}</ul>' if nones else ''}
<h2>Over time</h2>
{legend}
<div class="chart"><div class="tip" role="tooltip"></div>{bench_chart(projects, runs)}</div>
<h2>Every run</h2>
<p class="muted">Newest first. Each row links to the note it was copied from.</p>
<table class="runs"><thead><tr><th>Date</th><th>Project</th><th>Run</th><th>Pass</th><th>Fixed</th><th>Fail</th><th>Source</th></tr>
</thead><tbody>{log}</tbody></table>
<h2>How it is counted</h2>
<p><b>Pass</b> and <b>fail</b> are rows the source marks that way. <b>Fixed</b> is an earlier failure that the source
says now works on hardware; a fix made only on the desk does not count until a bench shows it. A diagnosis run that
gives no pass or fail count shows as a diamond. Live badges come from each repo's <code>docs/bench.json</code>.
Something wrong? <a href="/ask/">Tell the bench</a>.</p>
{BENCH_JS}"""
    return pages.page("/bench/", "Bench board", "Passes, fails and fixes per project, from recorded bench runs only.",
                      body, kicker="Recorded results", extra_head=EXTRA_CSS,
                      lede="Every pass, fail and fix that has been recorded on a real bench, per project, with the "
                           "note it came from.")


# ------------------------------------------------------------------ ask the bench
ASK_PROJECTS = ["Poseidon ADV", "ReduxOS", "OBD-II Scan Tool", "LED light bar", "CardUI Launcher",
                "A new board or project"]


def ask_page():
    on = bool(pages.TURNSTILE_SITEKEY)
    opts = "".join(f"<option>{e(p)}</option>" for p in ASK_PROJECTS)
    issues = "".join(
        f'<li><a href="{GH}{repo}/issues/new?title=' + "Bench%20request%3A%20" + f'">{e(name)}</a></li>'
        for repo, name in RIG_REPOS)
    form = f"""
<form id="ask" data-endpoint="{e(pages.CONTACT_ENDPOINT)}" novalidate>
<label for="a-project">Project</label><select id="a-project" name="project">{opts}</select>
<label for="a-board">Board or device</label>
<input type="text" id="a-board" name="board" maxlength="120" placeholder="e.g. Waveshare ESP32-S3 1.85in, RG35XX Plus">
<label for="a-what">What should be tested?</label>
<textarea id="a-what" name="what" maxlength="2500" required placeholder="The feature, what you expect to happen, and what you see now."></textarea>
<label for="a-name">Name or handle (optional)</label><input type="text" id="a-name" name="name" maxlength="80" autocomplete="nickname">
<label for="a-email">Email, if you want an answer (optional)</label><input type="email" id="a-email" name="email" maxlength="200" autocomplete="email">
<div class="hp" aria-hidden="true"><label for="a-web">Leave this empty</label><input type="text" id="a-web" name="website" tabindex="-1" autocomplete="off"></div>
<div class="cf-turnstile" data-sitekey="{e(pages.TURNSTILE_SITEKEY)}" style="margin:16px 0"></div>
<button class="btn" type="submit">Send the request</button> <span id="a-status" role="status" class="muted"></span>
</form>
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>
<script src="/ask/ask.js" defer></script>""" if on else f"""
<div class="card"><h3>The form opens soon</h3><p>Until then, email <a href="mailto:{e(pages.CONTACT_EMAIL)}?subject=Bench%20request">{e(pages.CONTACT_EMAIL)}</a>
with "Bench request" in the subject, or open an issue on GitHub (below).</p></div>"""
    body = f"""
<h2>Request a test</h2>
<p>Want a board supported, or a feature checked on real hardware? Say what and on which device. Requests go to the
bench queue; there is no promise of a date, and only boards on hand can be tested.</p>
{form}
<h2>Or open a GitHub issue</h2>
<p class="muted">Public, and anyone can follow it. Pick the project:</p>
<ul>{issues}</ul>
<h2>What happens next</h2>
<p>A request is read, then either queued for a bench, answered, or turned down with a reason. Anything that passes
shows up on the <a href="/bench/">bench board</a> with its notes. Security tools are only tested for authorised use on
equipment we own; requests to test against other people's devices or networks are declined.</p>
<p class="muted">The form sends your text, and your email if you give one, to the inbox. Nothing else is kept.</p>"""
    return pages.page("/ask/", "Ask the bench", "Request a board or feature to be tested on real hardware.", body,
                      kicker="Requests", extra_head=EXTRA_CSS,
                      lede="Suggest a board to support or a feature to check, and it joins the bench queue.")


ASK_JS = """// Ask the bench: posts to the same benchtestlab.dev endpoint as the contact form, topic "Bench request".
(() => {
  const f = document.getElementById("ask"), status = document.getElementById("a-status");
  if (!f) return;
  f.addEventListener("submit", async ev => {
    ev.preventDefault();
    const v = k => f.elements.namedItem(k).value.trim();
    if (v("what").length < 5) { status.textContent = "Please say what should be tested."; return; }
    const token = (f.querySelector("[name=cf-turnstile-response]") || {}).value || "";
    if (!token) { status.textContent = "Please wait for the spam check to finish, then send again."; return; }
    const message = ["Project: " + v("project"), "Board: " + (v("board") || "(not given)"), "", v("what")].join("\\n");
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
"""


# ------------------------------------------------------------------ pin cards
def pinouts_page():
    d = json.loads((ROOT / "content/pinouts.json").read_text(encoding="utf-8"))
    toc = " · ".join(f'<a href="#{b["id"]}">{e(b["name"])}</a>' for b in d["boards"])
    cards = []
    for b in d["boards"]:
        files = ", ".join(f'<a href="{GH}{b["repo"]}/blob/HEAD/{f.strip()}">{e(f.strip())}</a>' for f in b["file"].split(","))
        groups = "".join(
            f'<h4>{e(g["name"])}</h4><table><thead><tr><th>Signal</th><th>Pin</th><th>Evidence</th></tr></thead><tbody>'
            + "".join(f'<tr><td>{e(s)}</td><td>{e(pn)}</td><td><span class="ev {ev}">{"bench" if ev == "bench" else "source"}'
                      f'</span></td></tr>' for s, pn, ev in g["pins"]) + "</tbody></table>" for g in b["groups"])
        notes = "".join(f"<li>{e(n)}</li>" for n in b.get("notes", []))
        cards.append(f"""<article class="card board" id="{b['id']}"><h3>{e(b['name'])}</h3>
<div class="meta"><div><b>Used as</b>{e(b['role'])}</div><div><b>Chip</b>{e(b['soc'])}</div><div><b>Panel and input</b>{e(b['panel'])}</div>
<div><b>Pins from</b>{files}</div><div><b>Also checked against</b>{e(b['vendor'])}</div><div><b>Bench</b>{e(b['bench'])}</div></div>
{groups}<ul>{notes}</ul>
<p class="noprint"><button class="btn ghost" type="button" onclick="printOne('{b['id']}')">Print this card</button></p></article>""")
    body = f"""
<p class="noprint">{toc}</p>
<p class="noprint muted"><span class="ev bench">bench</span> the function on that pin is part of a recorded bench pass.
<span class="ev source">source</span> taken from the firmware, device tree or vendor page and not measured by us.
Pins that are only guessed are left off. Boards are shown for compatibility; no affiliation with their makers.</p>
<p class="noprint"><button class="btn" type="button" onclick="window.print()">Print all cards</button></p>
{''.join(cards)}
<script>function printOne(id){{document.querySelectorAll('.board').forEach(b=>b.classList.toggle('noprint',b.id!==id));
window.print();document.querySelectorAll('.board').forEach(b=>b.classList.remove('noprint'))}}</script>"""
    return pages.page("/pinouts/", "Pin cards", "Printable pin cards for the boards on the bench, each pin with its source.",
                      body, kicker="Boards on the bench", extra_head=EXTRA_CSS,
                      lede="The pins each project actually uses, with where each one comes from. Print them for the bench.")


# ------------------------------------------------------------------ serial monitor
def serial_page():
    bauds = "".join(f'<option{" selected" if b == 115200 else ""}>{b}</option>'
                    for b in (9600, 19200, 38400, 57600, 74880, 115200, 230400, 460800, 921600, 1500000))
    body = f"""
<div id="unsupported" class="card" hidden><h3>This browser has no Web Serial</h3><p>Use Chrome, Edge or Opera on a
desktop computer. Firefox, Safari and phones do not offer it.</p></div>
<div class="row">
<label>Baud <select id="baud">{bauds}</select></label>
<label>Line end <select id="eol"><option value="\\n">LF</option><option value="\\r\\n" selected>CR LF</option><option value="\\r">CR</option><option value="">None</option></select></label>
<button class="btn" id="connect" type="button">Connect</button>
<button class="btn ghost" id="reset" type="button" disabled title="Pulse RTS: a normal ESP32 reboot, not download mode">Reset board</button>
<label><input type="checkbox" id="ts"> Timestamps</label>
<label><input type="checkbox" id="hex"> Hex view</label>
<label><input type="checkbox" id="scroll" checked> Auto-scroll</label>
<button class="btn ghost" id="clear" type="button">Clear</button>
<button class="btn ghost" id="save" type="button">Save log</button>
</div>
<div id="term" aria-live="off" tabindex="0"></div>
<form class="row" id="send"><input type="text" id="line" autocomplete="off" placeholder="Type and press Enter to send" disabled>
<label><input type="checkbox" id="sendhex"> Send hex</label><button class="btn" type="submit" id="sendbtn" disabled>Send</button></form>
<p class="muted" id="state" role="status">Not connected.</p>
<h2>Good to know</h2>
<ul>
<li>Everything stays in your browser. Nothing you read or type is sent anywhere; Save log writes a file on your computer.</li>
<li>Boot logs: ESP32-family boot ROMs print at 115200 (the older ESP8266 uses 74880). <b>Reset board</b> pulses RTS for a normal reboot, so you can catch the first lines.</li>
<li>No port in the list? Try another cable (many are charge-only) and check the USB driver for your adapter (CP210x, CH340, FTDI).</li>
<li>Only connect boards you own. A serial console can change a device's settings.</li>
</ul>
<script src="/serial/serial.js" defer></script>"""
    return pages.page("/serial/", "Serial monitor", "A serial monitor in your browser for debugging your own builds.",
                      body, kicker="Bench tool", extra_head=EXTRA_CSS,
                      lede="Plug in a board, pick the baud rate and read its log. Runs in Chrome or Edge on a desktop, "
                           "with nothing to install.")


SERIAL_JS = r"""// benchtested.dev serial monitor: Web Serial, all local. No network calls.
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
"""


# ------------------------------------------------------------------ rig files
def _kind(path):
    p = path.lower()
    if p.endswith(PRINT_EXT):
        return "3D print"
    if p.endswith(CAD_EXT):
        return "Schematic / PCB"
    name = p.rsplit("/", 1)[-1]
    if p.endswith(WIRING_EXT) and any(w in name for w in WIRING_WORDS):
        return "Wiring diagram"
    return None


def rig_data():
    """Files that already exist in the public repos. Any repo that can't be read makes the whole page skip this
    run (the committed copy stays), so a GitHub hiccup never hides files."""
    out = []
    for repo, name in RIG_REPOS:
        meta = pages.gh_json(repo)
        lic = (meta.get("license") or {}).get("spdx_id") or "none stated"
        tree = pages.gh_json(f"{repo}/git/trees/{meta['default_branch']}?recursive=1")
        for t in tree.get("tree", []):
            if t.get("type") != "blob" or any(s in t["path"] for s in SKIP_DIRS):
                continue
            k = _kind(t["path"])
            if not k:
                continue
            url = f"{RAW}{repo}/{meta['default_branch']}/{t['path']}"
            sha = hashlib.sha256(pages._get(url, "*/*")).hexdigest() if t.get("size", 0) <= MAX_HASH else ""
            out.append(dict(repo=repo, project=name, path=t["path"], kind=k, size=t.get("size", 0), url=url,
                            sha=sha, licence=lic))
    out.sort(key=lambda f: (f["project"], f["kind"], f["path"]))
    return out


def rigs_page(files):
    if files:
        rows = "".join(
            f'<tr><td>{e(f["project"])}</td><td>{e(f["kind"])}</td><td><a href="{e(f["url"])}" download>'
            f'{e(f["path"].rsplit("/", 1)[-1])}</a><br><span class="muted">{e(f["path"])}</span></td>'
            f'<td>{pages._size(f["size"])}</td><td>{e(f["licence"])}</td><td class="hash">{e(f["sha"])}</td></tr>'
            for f in files)
        listing = ("<table><thead><tr><th>Project</th><th>Kind</th><th>File</th><th>Size</th><th>Licence</th>"
                   f"<th>SHA-256</th></tr></thead><tbody>{rows}</tbody></table>")
    else:
        listing = ('<div class="card"><h3>Nothing published yet</h3><p>None of the public repos has a print file or '
                   'a wiring diagram in it yet. When one is added to a repo, it appears here on the next hourly '
                   'update, with its licence and SHA-256.</p></div>')
    body = f"""
<h2>Files</h2>
{listing}
<h2>Wiring notes you can use now</h2>
<p class="muted">Written references, not drawings:</p>
<ul>
<li><a href="/pinouts/">Pin cards</a> for the GODZILLA ES3C28P, the Cardputer ADV and the RG34XX-SP.</li>
<li><a href="{GH}ReduxOS-Allwinner-H700/blob/HEAD/docs/hardware/uarts.md">RG34XX-SP UART reference</a>
(ReduxOS, GPL-2.0): console and Bluetooth UART pins, voltage levels, with sources.</li>
<li><a href="{GH}KITT-LED-Strip-Car-Mod/blob/HEAD/SAFETY.md">LED light bar safety notes</a>: fuse, switch and
reversible wiring rules to read before you touch a vehicle.</li>
</ul>
<h2>How this list is made</h2>
<p>Every hour the site looks through the public repos for 3D-print models ({', '.join(x.lstrip('.') for x in PRINT_EXT)}),
schematic and PCB files ({', '.join(x.lstrip('.') for x in CAD_EXT)}) and images or PDFs named like a wiring diagram.
It lists only files that are really there, links the copy on GitHub, and shows that repo's licence. Check a download
with its SHA-256 (<a href="/start/">how</a>). Wiring to a vehicle or mains power is at your own risk; follow each
project's safety notes.</p>"""
    return pages.page("/rigs/", "Rig files", "3D-print files and wiring diagrams from the public repos, with licences.",
                      body, kicker="Downloads", extra_head=EXTRA_CSS,
                      lede="Print files and wiring diagrams for the bench rigs, straight from each project's repo.")


# ------------------------------------------------------------------ index
# External references, linked only (no diagrams, text or logos copied). (url, title, our description, who made it)
EXTERNAL = [
    ("https://valleytechsolutions.tech/pages/bwm-technical-reference-guide",
     "Black Wire Maker's Technical Reference Guide",
     "A searchable, in-browser workbench of board pinouts, GPIO maps, displays, sensors and wiring guides for ESP32, "
     "Arduino, Raspberry Pi and RP2040/RP2350 boards. A desktop version is offered for offline use.",
     "By Kal at Valleytech Custom Solutions. External site; no affiliation."),
]

def resources_page():
    items = [("/bench/", "Bench board", "Passes, fails and fixes per project, from recorded bench runs only."),
             ("/ask/", "Ask the bench", "Request a board or feature to be tested on real hardware."),
             ("/pinouts/", "Pin cards", "Printable pin cards for the boards on the bench, each pin with its source."),
             ("/serial/", "Serial monitor", "Read a board's serial log in Chrome or Edge, with nothing to install."),
             ("/rigs/", "Rig files", "3D-print files and wiring diagrams from the public repos, with licences.")]
    cards = "".join(f'<article class="card"><h3><a href="{u}">{e(t)}</a></h3><p class="muted">{e(d)}</p></article>'
                    for u, t, d in items)
    # Other makers' references: a plain outbound link and our own one-line description, nothing copied.
    ext = "".join(f'<article class="card"><h3><a href="{u}" rel="noopener">{e(t)}</a></h3><p class="muted">{e(d)}</p>'
                  f'<p class="muted">{e(by)}</p></article>' for u, t, d, by in EXTERNAL)
    return pages.page("/resources/", "Bench resources", "Tools and references from the bench, free to use.",
                      f'<div class="cards">{cards}</div><h2>From other makers</h2><div class="cards">{ext}</div>',
                      kicker="Free to use",
                      lede="Tools and references from the bench, free to use for your own builds.")


PATHS = ["bench/", "ask/", "pinouts/", "serial/", "rigs/", "resources/"]


def build(put, report=print):
    put("resources/index.html", resources_page())
    put("ask/index.html", ask_page())
    put("ask/ask.js", ASK_JS)
    put("pinouts/index.html", pinouts_page())
    put("serial/index.html", serial_page())
    put("serial/serial.js", SERIAL_JS)
    put("bench/index.html", bench_page(*bench_data()))
    try:
        put("rigs/index.html", rigs_page(rig_data()))
    except Missing as x:
        report(f"skipped rigs: {x}")
