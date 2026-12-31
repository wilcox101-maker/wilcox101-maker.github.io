"""The benchtested.dev pages beside the home page: Start here, The Dock, Downloads, Log (+ RSS), Contact and the
short links. Imported by tools/build.py, which writes them into the repo next to index.html.

Every page is plain static HTML (GitHub Pages). Data is read at build time from public sources only: GitHub's
REST API (releases, tags, and the SHA-256 digest GitHub records for each release file), raw files on each repo's
default branch, and Poseidon's own flasher index (benchtested.dev/poseidon_adv/flash/firmware.json).

If a fetch fails, the page that needed it is not rewritten (the committed copy stays), so a GitHub hiccup never
publishes a half-empty page. Output is deterministic (no build times), so the hourly sync commits only on change.
"""
import hashlib, html, json, os, pathlib, urllib.request
from email.utils import format_datetime
from datetime import datetime, timezone

GH = "https://github.com/wilcox101-maker/"
SITE = "https://benchtested.dev/"
API = "https://api.github.com/repos/wilcox101-maker/"
ROOT = pathlib.Path(__file__).resolve().parent.parent
e = html.escape

# ------------------------------------------------------------------ switches (change by PR)
# The Dock flashes from this site only when BOTH gates are open:
#  1. DOCK_BENCH_PASSED: a full flash from the browser has passed on a real board. Set True by PR, naming the
#     recorded result in DOCK_BENCH_SOURCE. Until then the page says it is untested and loads no flasher code.
#  2. Release match (checked at build time and again in the browser): Poseidon's web images must be built from
#     the commit of its newest release tag. Images built from newer, unreleased code are never offered here.
DOCK_BENCH_PASSED = False
DOCK_BENCH_SOURCE = ""
# Contact form: Cloudflare Turnstile site key (public, not a secret) for a widget that allows benchtested.dev.
# Empty = the form stays hidden and the page shows the email address instead.
TURNSTILE_SITEKEY = "0x4AAAAAAGulLsO-bNfexjUB"
CONTACT_ENDPOINT = "https://benchtestlab.dev/api/contact"
CONTACT_EMAIL = "hell0w0rld@benchtested.dev"
# Cloudflare Web Analytics beacon token (public). Empty = no analytics script on any page.
CF_BEACON_TOKEN = "aac9d596fd1e4379b23c431409d7771a"

NAV = [("Projects", "/"), ("Start here", "/start/"), ("Dock", "/dock/"), ("Downloads", "/downloads/"),
       ("Log", "/log/"), ("Bench", "/bench/"), ("Resources", "/resources/"),
       ("Arcade", "/arcade/"), ("Workshop", "/workshop/"), ("Contact", "/contact/")]

# Short links (benchtested.dev/<key>) for posts, slides and stickers. Keep keys short and never reuse one.
SHORT = [
    ("p", SITE + "poseidon_adv/", "Poseidon ADV"),
    ("w", SITE + "poseidon_adv/wiki/", "Poseidon ADV wiki"),
    ("r", SITE + "ReduxOS-Allwinner-H700/", "ReduxOS"),
    ("o", GH + "Open-Source-OBDII-Scan-Tool", "OBD-II Scan Tool"),
    ("l", SITE + "KITT-LED-Strip-Car-Mod/simulator/", "LED light bar simulator"),
    ("c", GH + "Cardputer-ADV-CardUI", "CardUI Launcher"),
    ("b", SITE + "baremetal-lab/", "Baremetal Lab"),
    ("d", SITE + "dock/", "The Dock"),
    ("dl", SITE + "downloads/", "Downloads"),
    ("rss", SITE + "log/feed.xml", "Log RSS feed"),
    ("hi", SITE + "contact/", "Contact"),
    ("a", SITE + "arcade/", "Arcade"),
    ("ws", SITE + "workshop/", "Workshop"),
]

# Repos whose GitHub releases go in the release ledger and the feed.
LEDGER = [("poseidon_adv", "Poseidon ADV"), ("ReduxOS-Allwinner-H700", "ReduxOS"),
          ("Open-Source-OBDII-Scan-Tool", "OBD-II Scan Tool"), ("KITT-LED-Strip-Car-Mod", "LED light bar"),
          ("Cardputer-ADV-CardUI", "CardUI Launcher")]

# Downloads. Notes quote each repo's README or release notes; say nothing they don't.
DOWNLOADS = [
    dict(repo="poseidon_adv", name="Poseidon ADV", mode="release", accent="#2FD4C4",
         note="Files and SHA-256 checksums from the newest GitHub release that has files attached. "
              "Flash offsets are in that release's notes."),
    dict(repo="Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed", name="Retro-Go ReMaxxed", mode="release", accent="#FF28B4",
         note="Firmware for the LAFVIN Retro Game Kit, a beta played on one kit. Save the stock firmware first; the release's notes "
              "say how to install it over USB or from the card. Free of charge only: it may not be sold."),
    dict(repo="Cardputer-ADV-CardUI", name="CardUI Launcher", mode="repofile", accent="#4C8DFF",
         path="firmware/CardUI-Launcher-v2.4-cardputer.bin",
         note="A merged full image for the M5Stack Cardputer ADV, flashed at 0x0. It was built before the "
              "Launcher 3.1.0 sync; build from source for the newer base. No bench results are recorded yet.",
         docs=GH + "Cardputer-ADV-CardUI#flashing"),
    dict(repo="Open-Source-OBDII-Scan-Tool", name="OBD-II Scan Tool", mode="note", accent="#FFB020",
         note="Windows x64 builds come from the project's CI, each with a SHA256SUMS.txt. The README explains "
              "where to get one and how to check it before you run it.",
         docs=GH + "Open-Source-OBDII-Scan-Tool#download-and-run"),
    dict(repo="ReduxOS-Allwinner-H700", name="ReduxOS", mode="note", accent="#FE732D",
         note="No image to download yet; you build it yourself.",
         docs=GH + "ReduxOS-Allwinner-H700#quick-start-build"),
    dict(repo="KITT-LED-Strip-Car-Mod", name="LED light bar", mode="note", accent="#FF3B30",
         note="No firmware yet. The web UI simulator runs in your browser.",
         docs=SITE + "KITT-LED-Strip-Car-Mod/simulator/"),
]

DOCK_INDEX = SITE + "poseidon_adv/flash/firmware.json"


# ------------------------------------------------------------------ fetch helpers
class Missing(Exception):
    """A source could not be read; the page that needs it is skipped this run."""


def _get(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "benchtested-site-build"})
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", "Bearer " + tok)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except Exception as x:
        raise Missing(f"{url}: {x}") from None


def gh_json(path):
    return json.loads(_get(API + path))


def releases(repo):
    """Published releases, newest first (drafts dropped)."""
    return [r for r in gh_json(f"{repo}/releases?per_page=30") if not r.get("draft")]


def tag_commit(repo, tag):
    ref = gh_json(f"{repo}/git/ref/tags/{tag}")["object"]
    if ref["type"] == "tag":  # annotated tag: follow it to the commit
        ref = gh_json(f"{repo}/git/tags/{ref['sha']}")["object"]
    return ref["sha"]


# ------------------------------------------------------------------ page shell
CSS = """
:root{--ink:#0E1013;--ink2:#15181D;--rule:#242830;--paper:#ECEEF0;--muted:#9AA1AB;--a:#2FD4C4;
--ok:#3DDC84;--warn:#FFB020;--bad:#FF5A4E;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",Arial,sans-serif;
--mono:ui-monospace,"SF Mono","Cascadia Mono","Roboto Mono",Menlo,Consolas,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--ink);color:var(--paper);font:17px/1.6 var(--sans)}
a{color:inherit}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:2px solid var(--a);outline-offset:3px}
.wrap{max-width:1160px;margin:0 auto;padding:0 24px}
.top{border-bottom:1px solid var(--rule)}.top .wrap{display:flex;align-items:center;gap:20px;flex-wrap:wrap;padding-top:14px;padding-bottom:14px}
.brand{font:700 .9rem var(--mono);letter-spacing:.12em;text-transform:uppercase;text-decoration:none;color:var(--paper)}
.nav{display:flex;gap:4px;flex-wrap:wrap;margin-left:auto}
.nav a{text-decoration:none;font-size:.92rem;padding:6px 10px;border-radius:8px;color:var(--muted)}
.nav a:hover{color:var(--paper);background:var(--ink2)}.nav a[aria-current]{color:var(--ink);background:var(--a);font-weight:600}
.hero{padding:56px 0 28px;border-bottom:1px solid var(--rule)}
.kicker{font:600 .78rem var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--a)}
h1{font-size:clamp(2rem,4.4vw,3rem);line-height:1.08;margin:.25em 0 .3em;letter-spacing:-.02em}
.lede{max-width:46rem;color:var(--muted);font-size:1.08rem;margin:0}
main{padding:32px 0 48px}h2{font-size:1.45rem;line-height:1.2;margin:1.6em 0 .5em}h3{font-size:1.1rem;margin:1.2em 0 .3em}
.muted{color:var(--muted)}p{max-width:48rem}
.card{background:var(--ink2);border:1px solid var(--rule);border-radius:14px;padding:20px 22px;border-top:3px solid var(--a)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:20px}
.cards .card h3{margin-top:0}
.btn,button.btn{display:inline-block;text-decoration:none;font:600 .92rem var(--sans);padding:9px 15px;border-radius:8px;
border:1px solid var(--a);background:var(--a);color:#0E1013;cursor:pointer}
.btn.ghost{background:transparent;color:var(--paper);border-color:var(--rule)}.btn.ghost:hover{border-color:var(--a)}
button:disabled{opacity:.45;cursor:not-allowed}
code,kbd,.mono{font-family:var(--mono);font-size:.88em}
pre{background:#090B0E;border:1px solid var(--rule);border-radius:10px;padding:12px 14px;overflow:auto;font:.85rem/1.5 var(--mono)}
table{border-collapse:collapse;width:100%;font-size:.92rem}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
th{font:600 .75rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
td.hash{font:.78rem/1.4 var(--mono);word-break:break-all;color:var(--muted)}
.pill{display:inline-block;font:600 .72rem var(--mono);padding:2px 8px;border-radius:999px;border:1px solid var(--rule)}
.pill.ok{border-color:var(--ok);color:var(--ok)}.pill.warn{border-color:var(--warn);color:var(--warn)}.pill.bad{border-color:var(--bad);color:var(--bad)}
.gate{display:flex;gap:14px;align-items:flex-start;padding:14px 0;border-bottom:1px solid var(--rule)}.gate:last-child{border-bottom:0}
.gate .dot{flex:none;width:12px;height:12px;border-radius:50%;margin-top:7px;background:var(--bad);box-shadow:0 0 10px var(--bad)}
.gate.open .dot{background:var(--ok);box-shadow:0 0 10px var(--ok)}
.foot{border-top:1px solid var(--rule);padding:28px 0 48px;color:var(--muted);font-size:.85rem}
.foot a{color:var(--paper)}.foot .links{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:8px}
label{display:block;font-weight:600;font-size:.92rem;margin:14px 0 4px}
input[type=text],input[type=email],select,textarea{width:100%;max-width:40rem;background:#090B0E;color:var(--paper);
border:1px solid var(--rule);border-radius:8px;padding:9px 11px;font:1rem var(--sans)}
textarea{min-height:9rem;resize:vertical}.hp{position:absolute;left:-9999px}
.cards.wide{grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr))}.shot{display:block;width:100%;height:auto;border-radius:8px;margin:10px 0}
.sum{font:.78rem/1.4 var(--mono);word-break:break-all;color:var(--muted)}summary{cursor:pointer;color:var(--muted)}
"""

FOOT = ("All projects are free and open source. Security tools are for authorised use on equipment you own; "
        "check your local radio transmit law. Third-party product names are for compatibility only; no affiliation.")


# frame-ancestors is not in here because a browser ignores it in a <meta>, and GitHub Pages can't send headers.
STRICT_CSP = "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"


def analytics():
    if not CF_BEACON_TOKEN:
        return ""
    return ("<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
            f"data-cf-beacon='{{\"token\": \"{e(CF_BEACON_TOKEN)}\"}}'></script>")


def page(path, title, desc, body, kicker="", lede="", extra_head="", strict=False):
    """One full page. path = site path like '/dock/'. strict = no script may run on it, not even the visit counter: for
    pages that show text from outside this repo. Such a body can't use style="..." either."""
    policy = f'<meta http-equiv="Content-Security-Policy" content="{e(STRICT_CSP)}">\n' if strict else ""
    nav = "".join(f'<a href="{u}"' + (' aria-current="page"' if u == path else "") + f">{t}</a>" for t, u in NAV)
    hero = (f'<section class="hero"><div class="wrap"><div class="kicker">{e(kicker)}</div><h1>{e(title)}</h1>'
            f'<p class="lede">{lede}</p></div></section>') if title else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
{policy}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · benchtested.dev</title>
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)} · benchtested.dev">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{SITE.rstrip('/')}{path}">
<link rel="canonical" href="{SITE.rstrip('/')}{path}">
<link rel="alternate" type="application/rss+xml" title="benchtested.dev log" href="/log/feed.xml">
<meta name="color-scheme" content="dark"><link rel="stylesheet" href="/assets/site.css">{extra_head}{"" if strict else analytics()}
</head><body>
<header class="top"><div class="wrap"><a class="brand" href="/">wilcox101-maker</a><nav class="nav" aria-label="Site">{nav}</nav></div></header>
{hero}<main class="wrap">{body}</main>
<footer class="foot"><div class="wrap"><div class="links"><a href="/log/feed.xml">RSS</a><a href="/contact/">Contact</a>
<a href="https://github.com/wilcox101-maker">GitHub</a><a href="/go/">Short links</a></div><p>{e(FOOT)}</p></div></footer>
</body></html>
"""


def nav_html(current="/"):
    """Nav strip for the home page header (the home page keeps its own CSS)."""
    return "".join(f'<a href="{u}"' + (' aria-current="page"' if u == current else "") + f">{t}</a>" for t, u in NAV)


# ------------------------------------------------------------------ Start here
def start_page():
    proj = [
        ("Poseidon ADV", "#2FD4C4", "M5Stack Cardputer ADV as the hub; optional ESP32-C5 TRIDENT and ESP32-S3 GODZILLA nodes.",
         [("Getting started (wiki)", SITE + "poseidon_adv/wiki/start.html"), ("Boards and bench status", SITE + "poseidon_adv/wiki/boards.html"),
          ("Questions: Discussions", GH + "poseidon_adv/discussions"), ("Report a bug", GH + "poseidon_adv/issues")]),
        ("ReduxOS", "#FE732D", "An Allwinner H700 handheld. Tested so far on one Anbernic RG34XX-SP (board V2.0); other H700 models are targets, not yet tested.",
         [("Supported hardware", GH + "ReduxOS-Allwinner-H700#supported-hardware-h700-family--validate-per-unit"),
          ("Build it", GH + "ReduxOS-Allwinner-H700#quick-start-build"), ("Report a bug", GH + "ReduxOS-Allwinner-H700/issues")]),
        ("OBD-II Scan Tool", "#FFB020", "A Windows 10 or 11 x64 PC, an OBDLink EX or MX+ adapter, and a Ford vehicle.",
         [("Download and run", GH + "Open-Source-OBDII-Scan-Tool#download-and-run"),
          ("Intended use and safety", GH + "Open-Source-OBDII-Scan-Tool#intended-use-and-safety"),
          ("Report a bug", GH + "Open-Source-OBDII-Scan-Tool/issues")]),
        ("LED light bar", "#FF3B30", "Nothing yet: the web UI simulator runs in your browser. The planned build is an addressable LED strip and an ESP32 or Arduino class board.",
         [("Try the simulator", SITE + "KITT-LED-Strip-Car-Mod/simulator/"), ("Safety and the law", GH + "KITT-LED-Strip-Car-Mod#safety-and-the-law")]),
        ("CardUI Launcher", "#4C8DFF", "An M5Stack Cardputer ADV.",
         [("How to flash", GH + "Cardputer-ADV-CardUI#flashing"), ("Build from source", GH + "Cardputer-ADV-CardUI#building")]),
        ("ADV Max", "#FF9F1C", "Nothing yet: it is at the design stage and has not been built. The planned starting kit costs about $33; every part is on its build page.",
         [("Build page", "https://benchtestlab.dev/adv-max/"), ("Source", GH + "ESP32-S3-ADV-Max")]),
        ("Retro-Go ReMaxxed", "#FF28B4", "A LAFVIN Retro Game Kit (ESP32-S3 N16R8), a memory card, and a PC with a USB cable for the first install. It is a beta: save the stock firmware first.",
         [("Project page", "https://benchtestlab.dev/lafvin/"), ("Download v1.0.20 beta", GH + "Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed/releases/tag/v1.0.20-beta"),
          ("How to flash", GH + "Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed/blob/main/components/retro-go/targets/lafvin-retro-game/docs/README.md#build-and-flash"), ("Apps", "/lafvin/"),
          ("Report a bug", GH + "Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed/issues")]),
    ]
    cards = "".join(
        f'<article class="card" style="--a:{a}"><h3>{e(n)}</h3><p class="muted"><b style="color:var(--paper)">You need:</b> {e(need)}</p>'
        + "<p>" + " · ".join(f'<a href="{u}">{e(t)}</a>' for t, u in ls) + "</p></article>"
        for n, a, need, ls in proj)
    body = f"""
<h2>Pick a project</h2><div class="cards">{cards}</div>
<h2>No hardware yet?</h2>
<p>Two things run in your browser: the <a href="{SITE}KITT-LED-Strip-Car-Mod/simulator/">LED light bar simulator</a> and
<a href="{SITE}baremetal-lab/">Baremetal Lab</a>, a generator for a dual-NIC home-lab docker-compose file.</p>
<h2>Flashing an ESP32 board for the first time</h2>
<ul>
<li>Browser flashing uses Web Serial, which desktop Chrome and Edge support. Firefox and Safari do not.</li>
<li>Use a USB cable that carries data, not a charge-only one.</li>
<li>If the board isn't found, hold BOOT, tap RESET, release BOOT, then connect again.</li>
<li>From a terminal, Espressif's own <a href="https://docs.espressif.com/projects/esptool/en/latest/">esptool</a> does the same job.</li>
</ul>
<h2 id="check">Checking a download</h2>
<p>Every file on the <a href="/downloads/">downloads page</a> lists its SHA-256. Compare it with what your computer computes:</p>
<pre>Windows PowerShell:  Get-FileHash .\\file.bin -Algorithm SHA256
macOS:               shasum -a 256 file.bin
Linux:               sha256sum file.bin</pre>
<p>If the two differ, don't flash or run the file.</p>
<h2>Stay in the loop</h2>
<ul>
<li>The <a href="/log/">log</a> lists every release, with an <a href="/log/feed.xml">RSS feed</a> for your reader.</li>
<li>On GitHub, <b>Watch → Custom → Releases</b> on a repo emails you its releases.</li>
<li>Questions about Poseidon ADV go to its <a href="{GH}poseidon_adv/discussions">Discussions</a>; for anything else, <a href="/contact/">get in touch</a>.</li>
</ul>"""
    return page("/start/", "Start here", "What you need for each wilcox101-maker project, first steps, and how to check a download.",
                body, kicker="Resources", lede="What each project needs, where its first steps are, and how to check a file before you flash it.")


# ------------------------------------------------------------------ Downloads
def _sha_from_digest(d):
    return d.split(":", 1)[1] if isinstance(d, str) and d.startswith("sha256:") else None


def downloads_data():
    out = []
    for d in DOWNLOADS:
        item = dict(d)
        if d["mode"] == "release":
            rels = releases(d["repo"])
            if not rels:
                raise Missing(d["repo"] + ": no releases")
            newest = rels[0]
            with_files = next((r for r in rels if r.get("assets")), None)
            item["newest"] = dict(tag=newest["tag_name"], date=newest["published_at"][:10], url=newest["html_url"],
                                  files=len(newest.get("assets") or []))
            if with_files:
                item["release"] = dict(tag=with_files["tag_name"], date=with_files["published_at"][:10], url=with_files["html_url"],
                                       assets=[dict(name=a["name"], size=a["size"], url=a["browser_download_url"],
                                                    sha256=_sha_from_digest(a.get("digest"))) for a in with_files["assets"]])
        elif d["mode"] == "repofile":
            raw = _get(f"https://raw.githubusercontent.com/wilcox101-maker/{d['repo']}/HEAD/{d['path']}", accept="*/*")
            item["file"] = dict(name=d["path"].rsplit("/", 1)[-1], size=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                                url=f"{GH}{d['repo']}/raw/HEAD/{d['path']}")
        out.append(item)
    return out


def _size(n):
    return f"{n / 1048576:.2f} MB" if n >= 1048576 else f"{n / 1024:.1f} KB" if n >= 1024 else f"{n} B"


def _rows(files):
    return "".join(f'<tr><td><a href="{e(f["url"])}">{e(f["name"])}</a></td><td>{_size(f["size"])}</td>'
                   f'<td class="hash">{e(f["sha256"] or "not recorded by GitHub")}</td></tr>' for f in files)


def downloads_page(data):
    blocks = []
    for d in data:
        head = f'<article class="card" style="--a:{d["accent"]};margin-bottom:20px"><h3 style="margin-top:0">{e(d["name"])}</h3>'
        if d["mode"] == "release":
            n, r = d["newest"], d.get("release")
            lines = [f'<p class="muted">{e(d["note"])}</p>']
            if r and r["tag"] != n["tag"]:
                lines.append(f'<p>Newest release: <a href="{e(n["url"])}">{e(n["tag"])}</a> ({n["date"]}) has no files attached. '
                             f'The files below are from <a href="{e(r["url"])}">{e(r["tag"])}</a> ({r["date"]}).</p>')
            elif r:
                lines.append(f'<p>Release <a href="{e(r["url"])}">{e(r["tag"])}</a> ({r["date"]}).</p>')
            if r:
                lines.append(f'<table><thead><tr><th>File</th><th>Size</th><th>SHA-256</th></tr></thead><tbody>{_rows(r["assets"])}</tbody></table>')
            blocks.append(head + "".join(lines) + "</article>")
        elif d["mode"] == "repofile":
            f = d["file"]
            blocks.append(head + f'<p class="muted">{e(d["note"])}</p><table><thead><tr><th>File</th><th>Size</th><th>SHA-256</th></tr></thead>'
                          f'<tbody>{_rows([f])}</tbody></table><p><a href="{d["docs"]}">Flashing steps</a></p></article>')
        else:
            blocks.append(head + f'<p class="muted">{e(d["note"])}</p><p><a href="{d["docs"]}">Details</a></p></article>')
    body = ("<p>Checksums are the SHA-256 that GitHub records for each release file, or computed here from the file in the repo. "
            'Check yours before flashing: <a href="/start/#check">how to check a download</a>.</p>' + "".join(blocks))
    return page("/downloads/", "Downloads", "Released files for each wilcox101-maker project, with SHA-256 checksums.", body,
                kicker="Firmware and apps", lede="Released files with their SHA-256 checksums. Each links to the file on GitHub.")


# ------------------------------------------------------------------ The Dock
def dock_data():
    fw = json.loads(_get(DOCK_INDEX))
    newest = releases("poseidon_adv")[0]
    tag = newest["tag_name"]
    return dict(fw=fw, tag=tag, tag_url=newest["html_url"], tag_commit=tag_commit("poseidon_adv", tag))


def dock_page(d):
    fw, tag, tc = d["fw"], d["tag"], d["tag_commit"]
    match = fw.get("commit") == tc
    bench = DOCK_BENCH_PASSED
    live = bench and match
    g1 = ('<div class="gate open"><span class="dot"></span><div><b>Board test passed.</b> ' + e(DOCK_BENCH_SOURCE) + "</div></div>") if bench else (
        '<div class="gate"><span class="dot"></span><div><b>Not bench-tested yet.</b> Flashing from this page stays off until a full '
        "flash from the browser has passed on a real board.</div></div>")
    g2 = (f'<div class="gate open"><span class="dot"></span><div><b>Release build.</b> The images are built from '
          f'<a href="{e(d["tag_url"])}">{e(tag)}</a> (commit <code>{tc[:7]}</code>).</div></div>') if match else (
        f'<div class="gate"><span class="dot"></span><div><b>Waiting for a release build.</b> The web images are built from commit '
        f'<code>{e(str(fw.get("commit", ""))[:7])}</code>, which is newer than the release <a href="{e(d["tag_url"])}">{e(tag)}</a> '
        f"(<code>{tc[:7]}</code>). This page offers only released firmware.</div></div>")
    targets = {k: t for k, t in (fw.get("targets") or {}).items() if t.get("verified")}
    rows = "".join(f'<tr><td>{e(t["name"])}</td><td>{e(t["board"])}</td><td>{e(t["chip"])}</td></tr>' for t in targets.values())
    flasher = ""
    if live:
        opts = "".join(f'<option value="{e(k)}">{e(t["name"])} ({e(t["chip"])})</option>' for k, t in targets.items())
        flasher = f"""<h2>Flash</h2>
<div class="card" id="dock" data-index="/poseidon_adv/flash/firmware.json" data-commit="{e(tc)}">
<label for="dk-target">Board</label><select id="dk-target">{opts}</select>
<p class="muted" style="margin-top:14px">Desktop Chrome or Edge. Plug the board in by USB, then Connect and pick its port.</p>
<p><button class="btn" id="dk-connect">Connect</button> <button class="btn ghost" id="dk-write" disabled>Flash</button>
<button class="btn ghost" id="dk-reset" disabled>Reset &amp; disconnect</button></p>
<div style="height:10px;background:#090B0E;border:1px solid var(--rule);border-radius:6px;overflow:hidden"><div id="dk-bar" style="height:100%;width:0;background:linear-gradient(90deg,#06283d,var(--a))"></div></div>
<pre id="dk-log" aria-live="polite" style="min-height:8rem"></pre></div>"""
    body = f"""<h2>Status</h2><div class="card">{g1}{g2}</div>
<h2>Boards</h2><p class="muted">Only bench-verified builds are offered here.</p>
<table><thead><tr><th>Target</th><th>Board</th><th>Chip</th></tr></thead><tbody>{rows}</tbody></table>
{flasher}
<h2>Flash by hand</h2>
<p>Released files and their SHA-256 checksums are on the <a href="/downloads/">downloads page</a>; flash offsets are in each
release's notes. Espressif's <a href="https://docs.espressif.com/projects/esptool/en/latest/">esptool</a> works from any terminal.</p>
<p class="muted">Poseidon ADV is for authorised use on equipment you own. Check your local radio transmit law. MIT · fork of Evil0ctopus's Poseidon.</p>"""
    head = '<script type="module" src="/dock/dock.js"></script>' if live else ""
    return page("/dock/", "The Dock", "Flash released Poseidon ADV firmware from your browser.", body, kicker="Poseidon ADV flasher",
                lede="Flash released Poseidon ADV firmware from Chrome or Edge over USB, with each image checked before and after it is written.",
                extra_head=head)


# ------------------------------------------------------------------ Log + RSS
def log_entries():
    data = json.loads((ROOT / "content" / "log.json").read_text(encoding="utf-8"))
    return [x for x in data["entries"] if x.get("publish")]


def ledger_data():
    rows = []
    for repo, name in LEDGER:
        for r in releases(repo):
            if r.get("prerelease"):  # test builds stay on GitHub
                continue
            rows.append(dict(repo=repo, project=name, tag=r["tag_name"], title=r.get("name") or r["tag_name"],
                             date=r["published_at"], url=r["html_url"], pre=r.get("prerelease", False)))
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows[:40]


LOG_CSS = {
    "workbench": "",
    "logbook": """.entry{background:#F3F1EA;color:#16181C;border:0;border-left:6px solid var(--a);border-radius:4px;
background-image:repeating-linear-gradient(#F3F1EA 0 27px,#d9d4c4 27px 28px)}.entry .muted,.entry .src{color:#5D6470}
.entry h3{font-family:var(--mono)}.entry a{color:#0b5f58}""",
    "chart": """.entry{background:radial-gradient(120% 140% at 100% 0,#06283d 0,#03141f 55%,#010609 100%);border:1px solid #1b4766;
border-top:3px solid var(--a)}.entry h3{font-family:var(--mono);letter-spacing:.04em;color:#3fd0ff}""",
}


def log_page(entries, ledger, style="workbench"):
    ents = []
    for x in entries:
        def li(items):
            return "".join(f'<li>{e(i["text"])} <span class="src">[<a href="{e(i["url"])}">{e(i["source"])}</a>]</span></li>'
                           if isinstance(i, dict) else f"<li>{e(i)}</li>" for i in items)
        parts = [f'<div class="kicker">{e(x["project"])} · {e(x["date"])}</div><h3 style="margin:.2em 0">{e(x["title"])}</h3>',
                 f'<p><i>{e(x["opener"])}</i></p>']
        if x.get("charted"):
            parts.append(f"<h4>Charted (bench-verified)</h4><ul>{li(x['charted'])}</ul>")
        if x.get("hull"):
            parts.append(f"<h4>Hull work</h4><ul>{li(x['hull'])}</ul>")
        if x.get("next"):
            parts.append(f"<h4>Next voyage</h4><ul>{li(x['next'])}</ul>")
        parts.append(f'<p class="muted"><a href="{e(x["link"])}">Full release notes</a> · {e(x["footer"])}</p>')
        ents.append(f'<article class="card entry" id="{e(x["id"])}" style="margin-bottom:20px">{"".join(parts)}</article>')
    led = "".join(f'<tr><td>{r["date"][:10]}</td><td>{e(r["project"])}</td><td><a href="{e(r["url"])}">{e(r["tag"])}</a>'
                  + (' <span class="pill warn">pre-release</span>' if r["pre"] else "") + "</td></tr>" for r in ledger)
    body = f"""<p><a class="btn" href="/log/feed.xml">RSS feed</a> <a class="btn ghost" href="https://github.com/wilcox101-maker">Follow on GitHub</a></p>
<h2>Ship's log</h2><p class="muted">One entry per release. "Charted" lists only what has passed on real hardware, each with its source.</p>
{''.join(ents) or '<p class="muted">No entries yet.</p>'}
<h2>Every release</h2><p class="muted">GitHub releases, newest first. Some projects also publish builds from CI between releases; the
<a href="/">project cards</a> show where each one is now.</p>
<table><thead><tr><th>Date</th><th>Project</th><th>Release</th></tr></thead><tbody>{led}</tbody></table>"""
    return page("/log/", "Log", "Release log for the wilcox101-maker projects, with an RSS feed.", body, kicker="Changelog",
                lede="What shipped, and what has been checked on the bench. Subscribe with any RSS reader.",
                extra_head=f"<style>.entry h4{{font:600 .78rem var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--a);margin:1em 0 .2em}}"
                           f".entry ul{{margin:.2em 0;padding-left:1.2em}}.src{{color:var(--muted);font-size:.85em}}{LOG_CSS[style]}</style>")


def _rfc822(date):
    d = datetime.fromisoformat(date.replace("Z", "+00:00")) if "T" in date else datetime.fromisoformat(date + "T12:00:00+00:00")
    return format_datetime(d.astimezone(timezone.utc), usegmt=True)


def feed_xml(entries, ledger):
    items = []
    for x in entries:
        desc = x["opener"] + " " + " ".join(f'{i["text"]} [{i["source"]}]' for i in x.get("charted", []))
        items.append((x["date"], f"{x['project']}: {x['title']}", SITE + "log/#" + x["id"], desc, "log-" + x["id"]))
    for r in ledger:
        items.append((r["date"], f"{r['project']} {r['tag']} released", r["url"], f"{r['project']} {r['title']} on GitHub.",
                      f"rel-{r['repo']}-{r['tag']}"))
    items.sort(key=lambda i: i[0], reverse=True)
    items = items[:40]
    out = "".join(f"<item><title>{e(t)}</title><link>{e(u)}</link><guid isPermaLink=\"false\">{e(g)}</guid>"
                  f"<pubDate>{_rfc822(d)}</pubDate><description>{e(s)}</description></item>\n" for d, t, u, s, g in items)
    last = _rfc822(items[0][0]) if items else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>benchtested.dev log</title><link>{SITE}log/</link>
<atom:link href="{SITE}log/feed.xml" rel="self" type="application/rss+xml"/>
<description>Releases and bench-checked changes from the wilcox101-maker projects.</description>
<language>en</language><lastBuildDate>{last}</lastBuildDate>
{out}</channel></rss>
"""


# ------------------------------------------------------------------ Contact
def contact_page():
    projects = ["General", "Poseidon ADV", "ReduxOS", "OBD-II Scan Tool", "LED light bar", "CardUI Launcher", "The website"]
    if TURNSTILE_SITEKEY:
        opts = "".join(f"<option>{e(p)}</option>" for p in projects)
        form = f"""<form id="contact" class="card" data-endpoint="{e(CONTACT_ENDPOINT)}" novalidate>
<label for="c-topic">About</label><select id="c-topic" name="topic">{opts}</select>
<label for="c-name">Name <span class="muted">(optional)</span></label><input id="c-name" name="name" type="text" maxlength="80" autocomplete="nickname">
<label for="c-email">Your email <span class="muted">(optional, only if you want a reply)</span></label><input id="c-email" name="email" type="email" maxlength="200" autocomplete="email">
<label for="c-msg">Message</label><textarea id="c-msg" name="message" required maxlength="4000"></textarea>
<div class="hp" aria-hidden="true"><label for="c-web">Leave empty</label><input id="c-web" name="website" type="text" tabindex="-1" autocomplete="off"></div>
<div class="cf-turnstile" data-sitekey="{e(TURNSTILE_SITEKEY)}" data-theme="dark" style="margin-top:16px"></div>
<p><button class="btn" type="submit">Send</button></p><p id="c-status" role="status" class="muted"></p></form>
<p class="muted">Your message is emailed to the project inbox and not stored on this site. Spam protection is Cloudflare Turnstile.</p>"""
        head = ('<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>'
                '<script src="/contact/contact.js" defer></script>')
    else:
        form = f'<div class="card"><p>Email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p></div>'
        head = ""
    body = f"""{form}
<h2>Other ways</h2><ul>
<li>Bugs and feature requests: open an issue on the project's GitHub repo.</li>
<li>Poseidon ADV questions: <a href="{GH}poseidon_adv/discussions">Discussions</a>.</li>
<li>Security problems in these projects: please email rather than open a public issue.</li></ul>"""
    return page("/contact/", "Contact", "Get in touch about the wilcox101-maker projects.", body, kicker="Say hello",
                lede="Questions, bench results from your own board, or ideas. A real person reads every message.", extra_head=head)


# ------------------------------------------------------------------ short links
def short_pages():
    out = {}
    for k, url, name in SHORT:
        out[f"{k}/index.html"] = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(name)}</title>
<meta name="robots" content="noindex"><link rel="canonical" href="{e(url)}"><meta http-equiv="refresh" content="0; url={e(url)}">
<script>location.replace({json.dumps(url)})</script></head><body><p><a href="{e(url)}">{e(name)}</a></p></body></html>
"""
    rows = "".join(f'<tr><td><a href="/{k}/"><code>benchtested.dev/{k}</code></a></td><td>{e(n)}</td></tr>' for k, _, n in SHORT)
    out["go/index.html"] = page("/go/", "Short links", "Short links to each wilcox101-maker project.",
                                f"<table><thead><tr><th>Link</th><th>Goes to</th></tr></thead><tbody>{rows}</tbody></table>",
                                kicker="For posts and stickers", lede="Short addresses that forward to each project.")
    return out


# ------------------------------------------------------------------ write everything
def build(root, log_style="workbench", report=print):
    """Write every page into root. A page whose data can't be fetched is skipped (its committed copy stays)."""
    root = pathlib.Path(root)

    def put(rel, text):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    put("assets/site.css", CSS.lstrip())
    put("start/index.html", start_page())
    put("contact/index.html", contact_page())
    for rel, text in short_pages().items():
        put(rel, text)
    for name, fn in (("downloads", lambda: put("downloads/index.html", downloads_page(downloads_data()))),
                     ("dock", lambda: put("dock/index.html", dock_page(dock_data())))):
        try:
            fn()
        except Missing as x:
            report(f"skipped {name}: {x}")
    try:
        ents, led = log_entries(), ledger_data()
        put("log/index.html", log_page(ents, led, log_style))
        put("log/feed.xml", feed_xml(ents, led))
    except Missing as x:
        report(f"skipped log: {x}")
    import store  # the LAFVIN kit's app store (tools/store.py)
    try:
        store.build(root, put)
    except Missing as x:
        report(f"skipped the app store: {x}")
    import resources  # bench board, Ask the bench, pin cards, serial monitor, rig files (tools/resources.py)
    resources.build(put, report)


SITEMAP_PATHS = ["", "start/", "dock/", "downloads/", "log/", "contact/", "go/",
                 "lafvin/", "lafvin/submit/", "bench/", "ask/", "pinouts/", "serial/", "rigs/", "resources/",
                 "arcade/", "arcade/trace/", "arcade/ping/", "arcade/bands/", "arcade/term/",
                 "workshop/", "workshop/ascii/", "workshop/pixel/"]


def sitemap():
    urls = "".join(f"  <url><loc>{SITE}{p}</loc></url>\n" for p in SITEMAP_PATHS)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'
