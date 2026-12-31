"""The LAFVIN kit's app store on benchtested.dev: the list the kits read, and the two pages for people.

  python3 tools/store.py sync SITE_ROOT     fetch the list, check it and every new app in it, then replace lafvin/apps.json

Exit codes of sync: 0 the list here is good (new or unchanged), 2 it could not be fetched, 3 it was REFUSED. In the last
two cases lafvin/apps.json stays as it was.

Everything in the list is treated as hostile text. It must pass tools/store_list.py (the same file as in the LAFVIN repo:
change both together), it is escaped when the page is written, and the pages allow no script at all (page(..., strict=True)),
so text that got past both could still not run. Once tools/store-keys has the owner's two public keys (main.pem, spare.pem), the
list must also carry the owner's signature, and its number may not go down; lafvin/apps.json.sig is copied with it. Pictures are ours, by app id; the list can't name one.
"""
import hashlib
import json
import pathlib
import sys
import urllib.request

import pages
from pages import GH, e, _size
from store_list import LIST_MAX, SLOT, BadList, read_list
from store_signature import SIG_MAX, Trouble, key_files, signature_ok

REPO = GH + "Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed"
RELEASE = REPO + "/releases/tag/v1.0.21-beta"
LIST_URL = "https://raw.githubusercontent.com/wilcox101-maker/Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed/main/store/apps.json"
KEYS = pathlib.Path(__file__).resolve().parent / "store-keys"
PICTURES = {"desk-clock": "Six screens of Desk clock: the clock, alarm, timer, stopwatch, a ringing alarm and setting the time",
            "book-reader": "Six screens of Book reader: the shelf, a page, the menu, chapters, paper colours and Go to",
            "save-keeper": "Screens of Save keeper: the list, all backed up, one game's backups and putting one back",
            "markdown": "Six screens of Markdown notes: a note with to-do boxes, lists and quotes, typing with the letter keys, "
                        "typing with groups of letters, the format keys and another colour"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # these addresses never redirect; one that starts to is not followed


def _fetch(url, most):
    try:
        with urllib.request.build_opener(NoRedirect).open(url, timeout=60) as r:
            data = r.read(most + 1)
    except Exception as x:
        raise pages.Missing(f"{url}: {type(x).__name__}") from None
    if len(data) > most:
        raise BadList("a file is larger than allowed")
    return data


def _number(raw):
    try:
        return json.loads(raw).get("number", 0)
    except (ValueError, AttributeError):
        return 0


def _apps(raw):
    try:
        return read_list(raw)
    except BadList:
        return []


def sync(root, fetch=_fetch, keys=KEYS):
    """Returns the exit code and what to say"""
    target = pathlib.Path(root) / "lafvin/apps.json"
    target_sig = target.with_name("apps.json.sig")
    old = target.read_bytes() if target.exists() else b""
    old_sig = target_sig.read_bytes() if target_sig.exists() else None
    sig = None
    try:
        raw = fetch(LIST_URL, LIST_MAX)
        if keys.exists():  # before anything in the list is looked at
            sig = fetch(LIST_URL + ".sig", SIG_MAX)
            if not signature_ok(raw, sig, key_files(str(keys))):
                raise BadList("the signature does not fit the list")
        apps = read_list(raw, official=True)
        if _number(raw) < _number(old):
            raise BadList("its number is lower than that of the list here")
        before = {(a["id"], a["version"]): a["sha256"] for a in _apps(old)}
        for app in apps:
            if before.get((app["id"], app["version"]), app["sha256"]) != app["sha256"]:
                raise BadList(f"{app['id']}: a new file under the old version")
        if raw == old and sig == old_sig:
            return 0, f"The app list has not changed ({len(apps)} apps)."
        for app in apps:
            data = fetch(app["download"], SLOT)
            if len(data) != app["size"] or hashlib.sha256(data).hexdigest() != app["sha256"]:
                raise BadList(f"{app['id']}: the file at its address is not the one in the list")
    except pages.Missing as x:
        return 2, f"The app list could not be fetched, the old one stays. {x}"
    except (BadList, Trouble) as x:
        return 3, f"The app list was REFUSED, the old one stays: {x}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    if sig is not None:
        target_sig.write_bytes(sig)
    return 0, f"New app list with {len(apps)} apps."


def _card(app):
    picture = ""
    if app["id"] in PICTURES:
        picture = (f'<img class="shot" src="/assets/store/{app["id"]}.webp" alt="{e(PICTURES[app["id"]])}" width="1000" height="510" '
                   'loading="lazy">')
    games = ""
    if app.get("folder"):
        games = f'<p>Plays your own games from the folder <code>roms/{e(app["folder"])}</code> on the card.</p>'
    return f"""<article class="card" id="{e(app["id"])}"><h3>{e(app["name"])} <span class="pill">{e(app["version"])}</span></h3>{picture}
<p>{e(app.get("about", ""))}</p>{games}
<p class="muted">{_size(app["size"])} · Licence: {e(app["licence"])} · <a href="{e(app["source"])}" rel="noopener noreferrer">Source code</a></p>
<details><summary>File and checksum</summary><p class="muted"><a href="{e(app["download"])}" rel="noopener noreferrer">{e(app["id"])}-{e(app["version"])}.bin</a>,
{app["size"]:,} bytes. The kit downloads this file by itself.</p><p class="sum">SHA-256 {e(app["sha256"])}</p></details></article>"""


def store_page(apps):
    cards = "".join(_card(a) for a in apps) or "<p>The list is empty at the moment.</p>"
    body = f"""<h2>The apps</h2><div class="cards wide">{cards}</div>
<p class="muted">The pictures were drawn on a PC by the apps' own code; they are not photos of a kit.</p>
<h2>Put one on your kit</h2>
<ol>
<li>Your kit needs our firmware: <a href="{RELEASE}">download ReMaxxed v1.0.21 beta</a>. Its page says how to install it.</li>
<li>On the kit, switch on Wi-Fi under <b>Options &gt; Wi-Fi</b>.</li>
<li>Open <b>Apps</b> in the launcher and choose <b>[Refresh the list]</b>.</li>
<li>Choose an app, then <b>Install</b>. You need no PC, and nothing from this page.</li>
</ol>
<p>RESET always brings you back to the launcher. <b>Remove</b> deletes an app from the card; your games and saves stay.</p>
<h2 id="safe">Is it safe?</h2>
<p>We build every app in this list ourselves, from source code you can read. Before the kit installs one, it checks that the
file is exactly the one in the list, and it checks again each time you start it.</p>
<p><b>What a check can't do:</b> prove that an app is harmless. An app has the whole kit to itself, the card included. Reading
its source is what protects you, so we list only apps whose source we have read.</p>
<details><summary>For the technical reader</summary><ul>
<li>The kits read <a href="/lafvin/apps.json">apps.json</a>. It is refused as a whole if anything in it is not expressly allowed:
an unknown or doubled field, a text that is too long or holds HTML or control characters, a link to an unknown site, or a download from
anywhere but this project's own repository.</li>
<li>That happens twice: for every change on GitHub, and again before this site copies the list. The copy job also downloads each
app of a new list and compares size and SHA-256.</li>
<li>The kit compares size, SHA-256, chip, app id and the mark of our start code, both after the download and at every start.</li>
<li>This page has no scripts, and its content security policy forbids them. It is written from the checked list once an hour.</li>
<li>We sign the list on our own computer, and the key never goes online. This site refuses a list without
<a href="/lafvin/apps.json.sig">that signature</a>, or one older than the last. ReMaxxed checks the signature on the kit too, since v1.0.20.</li>
</ul><p>The full description is in the <a href="{REPO}/blob/main/docs/lafvin/apps.md">apps guide</a>.</p></details>
<h2>Made one yourself?</h2>
<p>Send us its source code and we'll look at it.</p><p><a class="btn" href="/lafvin/submit/">Submit an app</a></p>"""
    return pages.page("/lafvin/", "Apps for the LAFVIN kit", "Extra apps for the LAFVIN Retro Game Kit: what there is, how to install one, and how the list is checked.",
                      body, kicker="Retro-Go ReMaxxed", strict=True,
                      lede="Small extra programs for the LAFVIN Retro Game Kit. Look around here, then install them on the kit itself over Wi-Fi.")


def submit_page():
    guide = REPO + "/blob/main/docs/lafvin/submit-an-app.md"
    body = f"""<h2>How it works</h2>
<ol>
<li><b>You send the source code</b> as a pull request on <a href="{REPO}">our GitHub repository</a>, in a folder of its own.</li>
<li><b>We read all of it</b> and may ask you about it there.</li>
<li><b>We build it ourselves</b> and run it through the same checks as the kit.</li>
<li><b>The owner of this project says yes or no.</b> Only then does it go in the list, with your licence and a link to your source.</li>
</ol>
<p>An update goes the same way.</p>
<p><a class="btn" href="{guide}">Read the guide and start</a> <a class="btn ghost" href="{REPO}/issues">Ask first</a></p>
<h2>What we need from you</h2>
<ul>
<li>The complete source, starting from our example app <a href="{REPO}/tree/main/extras/kit-test">kit-test</a>.</li>
<li>An open-source licence, also for every library, font, picture and sound in it.</li>
<li>One or two sentences that say what it does.</li>
<li>Which files on the card it reads and writes, and which servers it talks to.</li>
<li>How you tried it. "Not on a kit yet" is fine; the list will say so.</li>
</ul>
<p>The last four go in a <code>README.md</code> beside the source. A screenshot is welcome but not needed; we make the picture for this site.</p>
<h2>What you can use</h2>
<ul>
<li>The letters, lists and safe saving that our own apps share, and the tools that run an app on a PC. The guide shows how.</li>
</ul>
<h2>What we don't take</h2>
<ul>
<li>Built files. We list only what we built from source we read.</li>
<li>Games, ROMs, BIOS files, or anything you have no right to pass on.</li>
<li>Code that is hidden, scrambled or downloaded while it runs.</li>
<li>Apps that collect data about people or show adverts.</li>
</ul>
<h2>Why so strict?</h2>
<p>An app has the whole kit to itself: it can write to the flash and to the card. Automatic checks prove that a file is the one we
listed, not that it does no harm. Reading the source is the part that protects people.</p>
<p>Found something wrong with an app in the list? <a href="/contact/">Tell us</a>, and we'll take it off while we look.</p>
<details><summary>For the technical reader</summary><ul>
<li>ESP-IDF v5.3.2, ESP32-S3, one flash slot of 1,920 KB. Built with <code>extras/kit</code>, which hands the next start back to the launcher
before anything else runs; the kit installs nothing without it.</li>
<li>The folder is <code>extras/&lt;id&gt;/</code>. The id has at most 15 characters: a-z, 0-9 and -.</li>
<li>Limits: name 31 characters, description 170, version 15, licence line 63. About 36 KB of fast memory and an 8 KB stack; large
pieces go in the 8 MB of PSRAM.</li>
<li>Please leave <code>store/</code> alone. We write the list and add the built file.</li>
<li>GitHub builds every app that a pull request adds or changes and checks it as the kit does, with a read-only token and no secrets.
A green check means it is complete and builds, not that it is accepted.</li>
</ul></details>
<p><a href="/lafvin/">Back to the apps</a></p>"""
    return pages.page("/lafvin/submit/", "Submit an app", "How to offer an app for the LAFVIN Retro Game Kit: send the source, we read it, build it and list it.",
                      body, kicker="Retro-Go ReMaxxed", strict=True,
                      lede="Wrote something for the LAFVIN kit? Send us the source code. We read it, build it and, if all is well, list it for everyone.")


def build(root, put):
    """Writes both pages from the list in the site. A list that breaks a rule raises Missing: the old page stays."""
    put("lafvin/submit/index.html", submit_page())
    try:
        apps = read_list((pathlib.Path(root) / "lafvin/apps.json").read_bytes(), official=True)
    except (BadList, OSError) as x:
        raise pages.Missing(f"lafvin/apps.json: {x}") from None
    put("lafvin/index.html", store_page(apps))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "sync":
        sys.exit(__doc__)
    code, message = sync(sys.argv[2])
    print({0: "", 2: "::warning::", 3: "::error::"}[code] + message)
    sys.exit(code)
