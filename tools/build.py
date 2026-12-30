#!/usr/bin/env python3
"""Build the wilcox101-maker.github.io hub page in three styles from one data list.

Status lines and badges come from each project's docs/bench.json (schema "benchtested/1") on its default
branch, fetched at build time; the values below are only the fallback when a repo has no such file or the
fetch fails (--offline skips the fetch). The Action .github/workflows/sync.yml rebuilds index.html on a
schedule, so a bench update in a project repo reaches this page without hand edits. System fonts only.
"""
import html, json, pathlib, sys, urllib.request

import pages  # the other benchtested.dev pages (Start here, Dock, Downloads, Log, Contact, short links)

GH = "https://github.com/wilcox101-maker/"
SITE = "https://benchtested.dev/"

PROJECTS = [
    dict(key="reduxos", repo="ReduxOS-Allwinner-H700", name="ReduxOS", kind="Handheld OS", accent="#FE732D",
         tag="Handheld Freedom. Hardware Unlocked.",
         what="A clean, ground-up Ubuntu 24.04 LTS build for Allwinner H700 handhelds (Anbernic RG-series). "
              "Nothing from the stock firmware.",
         status="Early. Bench 6 (2026-12-10) passed all 5 rows. Bench 8 (2026-12-11): Bluetooth comes up on every warm reboot "
                "(14 of 14) but on no cold power-up (0 of 5) unless the boot-time retry re-opens it, which worked first try every time. "
                "Next: Bench 9, planned, no date: two candidate fixes for Bluetooth on a cold start. No download yet; you build the image yourself.",
         bench="Bench 8 · BT warm 14/14", licence="GPL-2.0",
         links=[("Website", SITE + "ReduxOS-Allwinner-H700/"), ("Source", GH + "ReduxOS-Allwinner-H700")],
         alt="ReduxOS crowned-gear logo between ten project highlights"),
    dict(key="poseidon", repo="poseidon_adv", name="Poseidon ADV", kind="RF security lab", accent="#2FD4C4",
         tag="Sharks swim, but Poseidon rules the (RF) waves.",
         what="A keyboard-first RF and embedded-security lab for the M5Stack Cardputer ADV, with TRIDENT and "
              "GODZILLA nodes reporting to the hub. For authorised use on hardware you own.",
         status="v0.9.3. GODZILLA on the 2.8″ ES3C28P is bench-verified; the TRIDENT C5 5 GHz scan passed on the bench.",
         bench="ES3C28P verified", licence="MIT",
         links=[("Website", SITE + "poseidon_adv/"), ("Wiki", SITE + "poseidon_adv/wiki/"),
                ("Source", GH + "poseidon_adv")],
         alt="Poseidon ADV banner: sonar scope over a deep-sea panel"),
    dict(key="obdii", repo="Open-Source-OBDII-Scan-Tool", name="OBD-II Scan Tool", kind="Vehicle diagnostics", accent="#FFB020",
         tag="Scan. Diagnose. Repair.",
         what="A Windows app for Ford vehicles on OBDLink EX and MX+ adapters. Read-only at every start; "
              "every write needs write mode and a confirmation, and As-Built, routine starts, dashboard write cards and flashing also need a typed phrase and a battery check.",
         status="v0.23.20 on Windows 10 and 11. The README marks how far each feature has been checked.",
         bench="Windows-tested", licence="GPL-3.0",
         links=[("Download", GH + "Open-Source-OBDII-Scan-Tool#download-and-run"),
                ("Source", GH + "Open-Source-OBDII-Scan-Tool")],
         alt="OBD-II Scan Tool banner: an instrument cluster at key-on"),
    dict(key="lightbar", repo="KITT-LED-Strip-Car-Mod", name="LED light bar", kind="Show-car mod", accent="#FF3B30",
         tag="A Knight Rider style scanner for show cars.",
         what="An addressable LED strip that sweeps end to end with a fading tail, and a phone web UI. "
              "It is designed to mirror the car's own turn and brake signals, never to drive the car's lighting.",
         status="Proof of concept: 3 of 7 checks passed on the bench (2026-10-15). Show, off-road and parked display only.",
         bench="Bench 3/7", licence=None,
         links=[("Try the simulator", SITE + "KITT-LED-Strip-Car-Mod/simulator/"),
                ("Source", GH + "KITT-LED-Strip-Car-Mod")],
         alt="LED light bar banner: a red scanner sweeping across a dark bar"),
    dict(key="cardui", repo="Cardputer-ADV-CardUI", name="CardUI Launcher", kind="Cardputer ADV launcher", accent="#4C8DFF",
         tag="A phone-style home screen for Launcher.",
         what="INLEI12138's front end for the open-source Launcher (bmorcelli, MIT) on the M5Stack Cardputer ADV: "
              "a boot chooser, a 4×2 icon home screen and a WiFi list. This fork translates it to English.",
         status="v2.4: a merged firmware image is in the repo. No bench results are recorded yet.",
         bench="Bench: not logged yet", licence="MIT",
         links=[("How to flash", GH + "Cardputer-ADV-CardUI#flashing"), ("Source", GH + "Cardputer-ADV-CardUI")],
         alt="CardUI Launcher cover (art by INLEI12138): the Cardputer ADV home screen with icon tiles"),
    dict(key="advmax", repo="ESP32-S3-ADV-Max", name="ADV Max", kind="Handheld build", accent="#FF9F1C",
         tag="A bigger screen and a full keyboard for Cardputer ADV apps.",
         what="A home-built M5Stack Cardputer ADV work-alike: a LAFVIN retro game board, an ESP32-S3 N16R8 and a full "
              "keyboard. Cardputer ADV apps can be rebuilt from source for it. The starting kit costs about $33.",
         status="Design stage, not released. The firmware builds, its 11 unit tests pass and the schematic has no rule errors. "
                "Nothing has been flashed, wired or measured yet. Next: Meter checks, then a first flash over USB.",
         bench="Bench: not started", licence="MIT",
         links=[("Build page", "https://benchtestlab.dev/adv-max/"), ("Source", GH + "ESP32-S3-ADV-Max")],
         alt="ADV Max design render: a framed screen, an expansion bay and a full keyboard in one dark case, marked design stage"),
    dict(key="lafvin", repo="Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed", name="LAFVIN Maxxed", kind="Handheld firmware", accent="#FF28B4",
         tag="More games and better menus for a small kit.",
         what="Better firmware for the LAFVIN Retro Game Kit, an ESP32-S3 handheld. A Retro-Go fork that ad"
              "ds Game Boy Advance, arcade boards, Space Cadet pinball and four menu looks.",
         status="Runs on one LAFVIN kit. Working there: Game Boy Advance games, Pac-Man, Space Cadet pinball at full speed, the Neon grid menu and its screen saver, covers, the status light, Shut down and updates from the card. USB modes, Sleep, Bluetooth pads and Wi-Fi updates have no result yet. "
                "Next: Try the new system icons and the other arcade games on the kit. No download yet; you build the image yourself.",
         bench="Runs on the kit", licence="GPL-2.0",
         links=[("Project page", "https://benchtestlab.dev/lafvin/"), ("Apps", SITE + "lafvin/"), ("Source", GH + "Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed")],
         alt="LAFVIN Maxxed menus: the Neon grid look beside the Side wheel and Terminal looks"),
]
ALSO = [("Baremetal Lab", "Browser generator for a dual-NIC home-lab docker-compose.", SITE + "baremetal-lab/")]

TITLE = "wilcox101-maker"
LEDE = ("Open firmware, tools and hardware mods, built in the open. "
        "Each status line says only what has been checked on real hardware.")
FOOT = ("All projects are free and open source. Security tools are for authorised use on equipment you own; "
        "check your local radio transmit law. M5Stack, Anbernic, LAFVIN, Ford and OBDLink are named for compatibility only; "
        "no affiliation.")

e = html.escape

RAW = "https://raw.githubusercontent.com/wilcox101-maker/{repo}/HEAD/docs/bench.json"


def clean(v, limit):
    """One line of plain text, or None."""
    if not isinstance(v, str):
        return None
    v = " ".join(v.split())
    return v[:limit] if v else None


def apply_bench(p, data):
    """Copy status/next/chip from a project's bench.json over the fallback values."""
    if not isinstance(data, dict) or data.get("schema") != "benchtested/1":
        return False
    status, nxt, chip = clean(data.get("status"), 400), clean(data.get("next"), 240), clean(data.get("chip"), 40)
    if not status:
        return False
    p["status"] = status + (f" Next: {nxt}" if nxt else "")
    if chip:
        p["bench"] = chip
    return True


def fetch_bench():
    for p in PROJECTS:
        url = RAW.format(repo=p["repo"])
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                ok = apply_bench(p, json.load(r))
            print(("bench.json  " if ok else "bad schema  ") + url, file=sys.stderr)
        except Exception as x:  # no file yet, or offline: keep the fallback line
            print(f"fallback    {url} ({x})", file=sys.stderr)


def head(title_suffix, css):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE}{title_suffix}</title>
<meta name="description" content="{e(LEDE)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{e(LEDE)}">
<meta property="og:url" content="{SITE}">
<link rel="canonical" href="{SITE}">
<meta name="google-site-verification" content="qosCeugs6FtoZ6BKRXWG4BccyGIb90IAUy0FwVgG2i8">
<meta name="color-scheme" content="dark light">
<link rel="alternate" type="application/rss+xml" title="benchtested.dev log" href="/log/feed.xml">
<style>{css}</style>{pages.analytics()}</head>"""


def links(p, cls="lnk"):
    return " ".join(f'<a class="{cls}" href="{u}">{e(t)}</a>' for t, u in p["links"])


def also_html():
    return "".join(f'<li><a href="{u}">{e(n)}</a> <span>{e(d)}</span></li>' for n, d, u in ALSO)


# ---------------------------------------------------------------- A: Workbench
CSS_A = """
:root{--ink:#0E1013;--ink2:#15181D;--rule:#242830;--paper:#ECEEF0;--muted:#9AA1AB;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",Arial,sans-serif;
--mono:ui-monospace,"SF Mono","Cascadia Mono","Roboto Mono",Menlo,Consolas,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--ink);color:var(--paper);font:17px/1.6 var(--sans)}
a{color:inherit}.wrap{max-width:1160px;margin:0 auto;padding:0 24px}
header{padding:72px 0 40px;border-bottom:1px solid var(--rule)}
.mark{font:700 .95rem var(--mono);letter-spacing:.12em;color:var(--muted);text-transform:uppercase}
h1{font-size:clamp(2.2rem,5vw,3.6rem);line-height:1.05;margin:.3em 0 .25em;letter-spacing:-.02em}
h1 span{background:linear-gradient(90deg,#FE732D,#FFB020,#2FD4C4);-webkit-background-clip:text;background-clip:text;color:transparent}
.lede{max-width:44rem;color:var(--muted);font-size:1.1rem;margin:0}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:24px;padding:40px 0}
@media(max-width:820px){.grid{grid-template-columns:1fr}}
.card{background:var(--ink2);border:1px solid var(--rule);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;
border-top:3px solid var(--a);transition:transform .2s,border-color .2s}
.card:hover{transform:translateY(-3px);border-color:var(--a)}
@media(prefers-reduced-motion:reduce){.card{transition:none}.card:hover{transform:none}}
.card img{width:100%;height:auto;aspect-ratio:2/1;object-fit:cover;display:block;background:#000}
.body{padding:20px 22px 22px;display:flex;flex-direction:column;gap:10px;flex:1}
.kind{font:600 .75rem var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--a)}
h2{margin:0;font-size:1.5rem;line-height:1.2}.tag{margin:0;font-style:italic;color:var(--paper)}
.what{margin:0;color:var(--muted);font-size:.97rem}
.status{margin:0;font-size:.88rem;color:var(--muted);border-left:2px solid var(--a);padding-left:10px}
.meta{display:flex;gap:8px;flex-wrap:wrap}.chip{font:600 .75rem var(--mono);padding:3px 8px;border-radius:999px;border:1px solid var(--rule);color:var(--paper)}
.chip.b{border-color:var(--a);color:var(--a)}
.acts{margin-top:auto;display:flex;gap:10px;flex-wrap:wrap;padding-top:6px}
.lnk{text-decoration:none;font-weight:600;font-size:.92rem;padding:8px 14px;border-radius:8px;border:1px solid var(--rule)}
.lnk:first-child{background:var(--a);color:#0E1013;border-color:var(--a)}.lnk:hover{border-color:var(--a)}
a:focus-visible{outline:2px solid var(--a,#2FD4C4);outline-offset:3px}
.also{border-top:1px solid var(--rule);padding:28px 0;color:var(--muted)}.also h3{margin:0 0 8px;font-size:1rem;color:var(--paper)}
.also ul{margin:0;padding:0;list-style:none}.also a{color:var(--paper);font-weight:600}
footer{border-top:1px solid var(--rule);padding:28px 0 48px;color:var(--muted);font-size:.85rem}
footer a{color:var(--paper)}
.topnav{display:flex;gap:4px;flex-wrap:wrap;margin:0 0 28px}.topnav a{text-decoration:none;font-size:.92rem;padding:6px 10px;border-radius:8px;color:var(--muted);border:1px solid var(--rule)}
.topnav a:hover{color:var(--paper);border-color:#2FD4C4}.topnav a[aria-current]{display:none}
.follow{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;padding:8px 0 36px}
.follow a{display:block;text-decoration:none;background:var(--ink2);border:1px solid var(--rule);border-radius:12px;padding:16px 18px}
.follow a:hover{border-color:#2FD4C4}.follow b{display:block;font-size:1rem}.follow span{color:var(--muted);font-size:.9rem}
"""


def variant_a():
    cards = []
    for p in PROJECTS:
        chips = f'<span class="chip b">{e(p["bench"])}</span>' + (
            f'<span class="chip">{e(p["licence"])}</span>' if p["licence"] else "")
        cards.append(f"""<article class="card" style="--a:{p['accent']}">
<img src="assets/{p['key']}.webp" alt="{e(p['alt'])}" width="960" height="480" loading="lazy">
<div class="body"><div class="kind">{e(p['kind'])}</div><h2>{e(p['name'])}</h2><p class="tag">{e(p['tag'])}</p>
<p class="what">{e(p['what'])}</p><p class="status">{e(p['status'])}</p><div class="meta">{chips}</div>
<div class="acts">{links(p)}</div></div></article>""")
    return head("", CSS_A) + f"""<body>
<header><div class="wrap"><nav class="topnav" aria-label="Site">{pages.nav_html("/")}</nav><div class="mark">wilcox101-maker</div><h1>Built in the open. <span>Tested on the bench.</span></h1>
<p class="lede">{e(LEDE)}</p></div></header>
<main class="wrap"><section class="grid" aria-label="Projects">{''.join(cards)}</section>
<section class="also"><h3>Also on GitHub</h3><ul>{also_html()}</ul></section>
<section class="follow" aria-label="Follow along">
<a href="/start/"><b>Start here</b><span>What each project needs and how to check a download.</span></a>
<a href="/log/"><b>Release log + RSS</b><span>Every release, and what passed on the bench.</span></a>
<a href="/downloads/"><b>Downloads</b><span>Released files with SHA-256 checksums.</span></a>
<a href="/contact/"><b>Say hello</b><span>Questions, ideas, or results from your own board.</span></a>
</section></main>
<footer><div class="wrap"><p>{e(FOOT)}</p><p><a href="https://github.com/wilcox101-maker">github.com/wilcox101-maker</a> · <a href="/log/feed.xml">RSS</a> · <a href="/go/">Short links</a></p></div></footer>
</body></html>"""


# ---------------------------------------------------------------- B: Bench log
CSS_B = """
:root{--paper:#F3F1EA;--ink:#16181C;--muted:#5D6470;--rule:#C9C5B8;--grid:rgba(22,24,28,.06);
--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",Arial,sans-serif;
--mono:ui-monospace,"SF Mono","Cascadia Mono","Roboto Mono",Menlo,Consolas,monospace}
@media(prefers-color-scheme:dark){:root{--paper:#121417;--ink:#E9E6DC;--muted:#9AA1AB;--rule:#2C3038;--grid:rgba(233,230,220,.05)}}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);font:16px/1.6 var(--sans);background:var(--paper);
background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:24px 24px}
a{color:inherit}.wrap{max-width:1040px;margin:0 auto;padding:0 24px}
header{padding:64px 0 28px}
.stamp{display:inline-block;font:700 .8rem var(--mono);letter-spacing:.14em;border:2px solid var(--ink);padding:4px 10px;transform:rotate(-1.5deg)}
h1{font:800 clamp(2rem,4.6vw,3.2rem)/1.05 var(--mono);margin:.5em 0 .3em;letter-spacing:-.02em}
.lede{max-width:42rem;color:var(--muted);margin:0}
.log{border-top:2px solid var(--ink);margin:28px 0}
.row{display:grid;grid-template-columns:72px 260px 1fr;gap:24px;padding:26px 0;border-bottom:1px solid var(--rule);align-items:start}
@media(max-width:860px){.row{grid-template-columns:56px 1fr}.row .thumb{grid-column:2}.row .txt{grid-column:1/-1}}
.no{font:800 2rem/1 var(--mono);color:var(--a)}
.thumb img{width:100%;height:auto;aspect-ratio:2/1;object-fit:cover;display:block;border:1px solid var(--rule);filter:saturate(.9)}
.row h2{margin:0;font:800 1.35rem/1.2 var(--mono)}.kind{font:600 .75rem var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.tag{margin:.2em 0 .5em;font-style:italic}.what{margin:0 0 .6em;color:var(--muted)}
.entry{font:.85rem/1.5 var(--mono);margin:0 0 .8em;padding:8px 10px;background:color-mix(in srgb,var(--a) 10%,transparent);border-left:3px solid var(--a)}
.entry b{color:var(--a)}
.acts{display:flex;gap:16px;flex-wrap:wrap;font:600 .9rem var(--mono)}
.lnk{text-decoration:none;border-bottom:2px solid var(--a)}.lnk:hover{background:color-mix(in srgb,var(--a) 18%,transparent)}
a:focus-visible{outline:2px solid var(--a,currentColor);outline-offset:3px}
.also{font:.9rem var(--mono);color:var(--muted)}.also ul{list-style:none;padding:0}.also a{color:var(--ink);font-weight:700}
footer{padding:24px 0 48px;color:var(--muted);font-size:.85rem;border-top:2px solid var(--ink)}
"""


def variant_b():
    rows = []
    for i, p in enumerate(PROJECTS, 1):
        lic = f' · {e(p["licence"])}' if p["licence"] else ""
        rows.append(f"""<article class="row" style="--a:{p['accent']}"><div class="no">{i:02d}</div>
<div class="thumb"><img src="assets/{p['key']}.webp" alt="{e(p['alt'])}" width="960" height="480" loading="lazy"></div>
<div class="txt"><div class="kind">{e(p['kind'])}{lic}</div><h2>{e(p['name'])}</h2><p class="tag">{e(p['tag'])}</p>
<p class="what">{e(p['what'])}</p><p class="entry"><b>[{e(p['bench'])}]</b> {e(p['status'])}</p>
<div class="acts">{links(p)}</div></div></article>""")
    return head(" · bench log", CSS_B) + f"""<body>
<header class="wrap"><span class="stamp">BENCH LOG</span><h1>wilcox101-maker</h1><p class="lede">{e(LEDE)}</p></header>
<main class="wrap"><section class="log" aria-label="Projects">{''.join(rows)}</section>
<section class="also"><ul>{also_html()}</ul></section></main>
<footer class="wrap"><p>{e(FOOT)}</p><p><a href="https://github.com/wilcox101-maker">github.com/wilcox101-maker</a></p></footer>
</body></html>"""


# ---------------------------------------------------------------- C: Signal
CSS_C = """
:root{--ink:#05070A;--ink2:#0B0F14;--rule:#1B222B;--paper:#E8EDF2;--muted:#8D97A3;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",Arial,sans-serif;
--mono:ui-monospace,"SF Mono","Cascadia Mono","Roboto Mono",Menlo,Consolas,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--ink);color:var(--paper);font:17px/1.6 var(--sans)}
a{color:inherit}.wrap{max-width:1200px;margin:0 auto;padding:0 24px}
.hero{position:relative;min-height:48vh;display:grid;place-items:center;text-align:center;overflow:hidden;border-bottom:1px solid var(--rule)}
.hero canvas,.hero svg.bg{position:absolute;inset:0;width:100%;height:100%}
.hero .in{position:relative;padding:80px 24px}
.call{font:600 .85rem var(--mono);letter-spacing:.3em;color:var(--muted)}
h1{font:800 clamp(2.4rem,7vw,5rem)/1 var(--mono);margin:.25em 0;letter-spacing:-.03em}
.lede{max-width:40rem;margin:0 auto;color:var(--muted)}
.chan{display:flex;justify-content:center;gap:10px;margin-top:26px;flex-wrap:wrap}
.chan a{font:600 .8rem var(--mono);text-decoration:none;padding:6px 12px;border:1px solid var(--c);color:var(--c);border-radius:999px}
.chan a:hover{background:var(--c);color:var(--ink)}
.sweep{position:absolute;top:0;bottom:0;width:30%;left:-30%;background:linear-gradient(90deg,transparent,rgba(255,59,48,.0) 20%,rgba(254,115,45,.14) 70%,rgba(47,212,196,.28) 98%,transparent);animation:sw 6s cubic-bezier(.45,0,.55,1) infinite alternate}
@keyframes sw{to{left:100%}}
@media(prefers-reduced-motion:reduce){.sweep{animation:none;left:35%}}
.bar{position:absolute;left:0;right:0;top:50%;height:1px;background:linear-gradient(90deg,transparent,var(--rule),transparent)}
.panel{display:grid;grid-template-columns:1.15fr 1fr;gap:48px;align-items:center;padding:72px 0;border-bottom:1px solid var(--rule)}
.panel:nth-child(even) .pic{order:2}
@media(max-width:860px){.panel{grid-template-columns:1fr;gap:24px;padding:48px 0}.panel:nth-child(even) .pic{order:0}}
.pic{position:relative}.pic img{width:100%;height:auto;aspect-ratio:2/1;object-fit:cover;display:block;border-radius:10px;
box-shadow:0 0 0 1px var(--rule),0 30px 80px -30px var(--a)}
.ch{font:700 .8rem var(--mono);letter-spacing:.2em;color:var(--a)}
h2{font-size:clamp(1.8rem,3.4vw,2.6rem);line-height:1.1;margin:.2em 0 .2em}
.tag{margin:0 0 .8em;font-size:1.15rem;font-style:italic}.what{color:var(--muted);margin:0 0 1em}
.status{font:.85rem/1.5 var(--mono);color:var(--paper);margin:0 0 1.2em;display:flex;gap:10px;align-items:baseline}
.status i{flex:none;width:8px;height:8px;border-radius:50%;background:var(--a);box-shadow:0 0 10px var(--a);transform:translateY(-1px)}
.status span{color:var(--muted)}
.acts{display:flex;gap:12px;flex-wrap:wrap}
.lnk{text-decoration:none;font-weight:700;font-size:.95rem;padding:10px 16px;border-radius:8px;border:1px solid var(--a);color:var(--a)}
.lnk:first-child{background:var(--a);color:var(--ink)}.lnk:hover{filter:brightness(1.15)}
a:focus-visible{outline:2px solid var(--a,#2FD4C4);outline-offset:3px}
.also{padding:40px 0;color:var(--muted)}.also ul{list-style:none;padding:0;margin:0}.also a{color:var(--paper);font-weight:700}
footer{border-top:1px solid var(--rule);padding:28px 0 48px;color:var(--muted);font-size:.85rem}
"""


def variant_c():
    chan = "".join(f'<a href="#{p["key"]}" style="--c:{p["accent"]}">{e(p["name"])}</a>' for p in PROJECTS)
    panels = []
    for i, p in enumerate(PROJECTS, 1):
        lic = f' · {e(p["licence"])}' if p["licence"] else ""
        panels.append(f"""<article class="panel" id="{p['key']}" style="--a:{p['accent']}">
<div class="pic"><img src="assets/{p['key']}.webp" alt="{e(p['alt'])}" width="960" height="480" loading="lazy"></div>
<div><div class="ch">CH {i:02d} · {e(p['kind'].upper())}{lic}</div><h2>{e(p['name'])}</h2><p class="tag">{e(p['tag'])}</p>
<p class="what">{e(p['what'])}</p><p class="status"><i></i><span><b style="color:var(--paper)">{e(p['bench'])}.</b> {e(p['status'])}</span></p>
<div class="acts">{links(p)}</div></div></article>""")
    return head("", CSS_C) + f"""<body>
<section class="hero"><div class="bar"></div><div class="sweep" aria-hidden="true"></div><div class="in">
<div class="call">OPEN HARDWARE · FIRMWARE · TOOLS</div><h1>wilcox101-maker</h1><p class="lede">{e(LEDE)}</p>
<nav class="chan" aria-label="Projects">{chan}</nav></div></section>
<main class="wrap">{''.join(panels)}<section class="also"><ul>{also_html()}</ul></section></main>
<footer><div class="wrap"><p>{e(FOOT)}</p><p><a href="https://github.com/wilcox101-maker">github.com/wilcox101-maker</a></p></div></footer>
</body></html>"""


if __name__ == "__main__":
    # build.py OUT [--offline] [--site DIR]
    #   OUT          home-page variants (workbench.html = index.html, benchlog.html, signal.html)
    #   --site DIR   also write the other pages (tools/pages.py) and sitemap.xml into DIR, normally the repo root
    argv = sys.argv[1:]
    site = None
    if "--site" in argv:
        i = argv.index("--site"); site = argv[i + 1]; del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    if "--offline" not in sys.argv:
        fetch_bench()
    out = pathlib.Path(args[0] if args else ".")
    for name, fn in (("workbench", variant_a), ("benchlog", variant_b), ("signal", variant_c)):
        (out / f"{name}.html").write_text(fn(), encoding="utf-8")
        print("wrote", out / f"{name}.html")
    if site:
        if "--offline" in sys.argv:
            # offline: every page that needs the network is skipped; its committed copy stays
            pages._get = lambda *a, **k: (_ for _ in ()).throw(pages.Missing("offline"))
        pages.build(site, report=lambda m: print(m, file=sys.stderr))
        (pathlib.Path(site) / "sitemap.xml").write_text(pages.sitemap(), encoding="utf-8")
        print("wrote site pages into", site)
