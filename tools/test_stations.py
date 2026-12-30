#!/usr/bin/env python3
"""Tests for the copy of the LAFVIN kit's station list. The rules themselves have their own test in the LAFVIN repo
(tools/tests/test_station_list.py)."""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pages  # noqa: E402
import stations  # noqa: E402
import store  # noqa: E402

failures = 0
GOOD = b"#EXTM3U\n#EXTGRP:Jazz\n#EXTINF:-1,One\nhttps://radio.example.org/a.mp3\n"


def check(ok, what):
    global failures
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    failures += not ok


def run(answer, old=b"old"):
    """Exit code, message, and what the site has afterwards"""
    def fetch(url, most):
        check(url == "https://raw.githubusercontent.com/wilcox101-maker/Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed/main/store/stations.m3u",
              "only the list's own address is opened")
        if answer is None:
            raise pages.Missing(url)
        if len(answer) > most:
            raise store.BadList("a file is larger than allowed")
        return answer
    with tempfile.TemporaryDirectory() as root:
        target = pathlib.Path(root) / "lafvin/stations.m3u"
        apps = pathlib.Path(root) / "lafvin/apps.json"
        apps.parent.mkdir()
        apps.write_bytes(b"apps")
        if old is not None:
            target.write_bytes(old)
        code, message = stations.sync(root, fetch)
        check(apps.read_bytes() == b"apps" and len(list(apps.parent.iterdir())) == 1 + target.exists(), "nothing else is touched")
        return code, message, target.read_bytes() if target.exists() else None


check(run(GOOD)[::2] == (0, GOOD), "a good list is copied byte for byte")
check(run(GOOD, None)[::2] == (0, GOOD), "the first list")
check("not changed" in run(GOOD, GOOD)[1], "the same list again: no change")
check(run(None)[::2] == (2, b"old"), "no list: the old one stays")
check(run(None, None)[::2] == (2, None), "no list yet: nothing is made")
for what, raw in {"a web page": b"<html>404</html>", "empty": b"", "too long": GOOD + b"#" * 40000, "cut short": GOOD[:-30],
                  "a home network": GOOD.replace(b"radio.example.org", b"192.168.1.1"), "a file": GOOD.replace(b"https://", b"file:///"),
                  "a script": GOOD.replace(b"One", b"<script>"), "a command for the log": GOOD.replace(b"#EXTINF", b"::error::x\n#EXTINF")}.items():
    code, message, left = run(raw)
    check((code, left) == (3, b"old") and "\n" not in message, "refused: %s" % what)

print("%d failed" % failures)
sys.exit(failures > 0)
