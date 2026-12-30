#!/usr/bin/env python3
"""Tests for the LAFVIN app store: the copy job must refuse bad lists, and the page must show any text as plain text.
The rules themselves have their own test in the LAFVIN repo (tools/tests/test_store_list.py)."""
import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pages  # noqa: E402
import store  # noqa: E402
from store_list import KIT, OFFICIAL_DOWNLOAD  # noqa: E402
from store_signature import CONTEXT, NAMES  # noqa: E402

failures = 0
APP = b"app" * 3000
ENTRY = {"id": "test", "name": "Test", "version": "1.0", "about": "A test.", "licence": "MIT", "source": "https://github.com/a/b",
         "download": OFFICIAL_DOWNLOAD % ("test", "1.0"), "size": len(APP), "sha256": hashlib.sha256(APP).hexdigest()}


def check(ok, what):
    global failures
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    failures += not ok


def run_sync(raw, app=APP, sig=None, keys=pathlib.Path("/nowhere"), old=b"old"):
    """Exit code, message, and what the site has afterwards"""
    def fetch(url, most):
        answer = {store.LIST_URL: raw, store.LIST_URL + ".sig": sig}.get(url, app)
        if answer is None:
            raise pages.Missing(url)
        return answer
    with tempfile.TemporaryDirectory() as root:
        target = pathlib.Path(root) / "lafvin/apps.json"
        target.parent.mkdir()
        target.write_bytes(old)
        code, message = store.sync(root, fetch, keys)
        copied = target.with_name("apps.json.sig")
        check(copied.exists() == (code == 0 and sig is not None), "the signature is there only beside its list")
        return code, message, target.read_bytes()


def listed(entry):
    return json.dumps({"format": 1, "kit": KIT, "apps": [entry]}).encode()


good = listed(ENTRY)
check(run_sync(good)[::2] == (0, good), "a good list is copied byte for byte")
check(run_sync(None)[::2] == (2, b"old"), "no list: the old one stays")
check(run_sync(good, None)[::2] == (2, b"old"), "an app that can't be fetched: the old one stays")
check(run_sync(good, APP[:-1] + b"X")[::2] == (3, b"old"), "an app with another content: refused")
check(run_sync(b"<html>404</html>")[::2] == (3, b"old"), "a web page in place of the list: refused")
for field, value in (("name", "<script>alert(1)</script>"), ("source", "javascript:alert(1)"), ("download", "https://evil.example/x.bin"),
                     ("name", "x\n::error::y")):
    code, message, left = run_sync(listed({**ENTRY, field: value}))
    check((code, left) == (3, b"old") and "\n" not in message, "refused: %s = %r" % (field, value))

other = b"new" * 3000
renewed = {**ENTRY, "sha256": hashlib.sha256(other).hexdigest()}
check(run_sync(listed(renewed), other, old=good)[::2] == (3, good), "a new file under the old version: refused")
renewed.update(version="1.1", download=OFFICIAL_DOWNLOAD % ("test", "1.1"))
check(run_sync(listed(renewed), other, old=good)[0] == 0, "a new file under a new version: copied")


# The signature, with keys made for this run
with tempfile.TemporaryDirectory() as work:
    work = pathlib.Path(work)
    keys = work / "keys"
    keys.mkdir()
    for name in NAMES + ("stranger",):
        secret = str(work / name)
        subprocess.run(["openssl", "genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-out", secret], check=True, capture_output=True)
        if name in NAMES:
            subprocess.run(["openssl", "pkey", "-in", secret, "-pubout", "-out", str(keys / (name + ".pem"))], check=True)

    def signed(raw, name):
        done = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(work / name)], input=CONTEXT + raw, capture_output=True, check=True)
        return base64.b64encode(done.stdout) + b"\n"

    def numbered(number):
        return json.dumps({"format": 1, "kit": KIT, "number": number, "apps": [ENTRY]}).encode()

    seven = numbered(7)
    for name in NAMES:
        check(run_sync(seven, sig=signed(seven, name), keys=keys)[::2] == (0, seven), "signed with the %s key: copied" % name)
    check(run_sync(seven, sig=signed(seven, "stranger"), keys=keys)[::2] == (3, b"old"), "signed by a stranger: refused")
    check(run_sync(seven.replace(b"A test", b"A tost"), sig=signed(seven, "main"), keys=keys)[::2] == (3, b"old"), "changed after signing: refused")
    check(run_sync(seven, keys=keys)[::2] == (2, b"old"), "no signature: the old list stays")
    check(run_sync(seven, sig=signed(seven, "main"), keys=keys, old=numbered(8))[::2] == (3, numbered(8)), "an older list played back: refused")
    (keys / "spare.pem").unlink()
    check(run_sync(seven, sig=signed(seven, "main"), keys=keys)[::2] == (3, b"old"), "a public key is missing: refused, not let through")


class Reader(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.tags, self.attributes, self.text = [], [], ""
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes += [name for name, _ in attrs]

    def handle_data(self, data):
        self.text += data


# As if the checks had let everything through: the page alone must hold
attack = "\"'><script>alert(1)</script><img src=x onerror=alert(1)>&lt;"
plain = Reader(store.store_page([{**ENTRY, "folder": "x", "extensions": "x"}]))
nasty = Reader(store.store_page([{**ENTRY, "folder": attack, "extensions": "x", **{f: attack for f in
                                  ("id", "name", "version", "about", "licence", "source", "download", "sha256")}}]))
check(nasty.tags == plain.tags and nasty.attributes == plain.attributes, "hostile text adds no tag and no attribute")
check(nasty.text.count(attack) >= 6, "and is shown as it is")
for name, page in (("store", store.store_page([ENTRY])), ("submit", store.submit_page())):
    seen = Reader(page)
    check("script" not in seen.tags and "style" not in seen.attributes and "style" not in seen.tags
          and not [a for a in seen.attributes if a.startswith("on")], "the %s page has no scripts and no inline styles" % name)
    head = page[:page.index("</head>")]
    check(0 < head.index("Content-Security-Policy") < head.index("<link"), "the %s page has its policy before it loads anything" % name)
check("Content-Security-Policy" not in pages.start_page() and "beacon.min.js" in pages.start_page(), "other pages are as they were")

print("%d failed" % failures)
sys.exit(failures > 0)
