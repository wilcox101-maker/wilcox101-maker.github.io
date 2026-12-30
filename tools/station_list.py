#!/usr/bin/env python3
"""The rules for the list behind "Find stations" (store/stations.m3u, docs/lafvin/radio.md). MIT licence.

  station_list.py stations.m3u     checks a list

Treats the list as hostile: anything not expressly allowed is refused, and so is the whole list with it.
The same file is in wilcox101-maker.github.io/tools, where the site checks the list again before it copies it.
Change both together. No imports beyond Python itself, and nothing from the list is ever fetched or used as a path.
"""
import re
import sys

# The kit's own limits (launcher/main/radio.c, station.c): what is longer would be left out there without a word
LIST_MAX = 32 * 1024
STATIONS_MAX = 250
GENRES_MAX = 30
GENRE_MAX = 64              # stations in one genre
GENRE_LENGTH, NAME_LENGTH, ADDRESS_LENGTH = 31, 63, 255

ADDRESS = re.compile(r"https?://([a-z0-9.-]+)(?::([0-9]{1,5}))?(?:/([!-~]*))?")
NOT_IN_LINKS = re.compile(r"[\"'<>\\`{}|^]")
LABEL = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")
# Names that mean something in the home network of whoever holds the kit
AT_HOME = {"localhost", "local", "localdomain", "internal", "intranet", "lan", "home", "corp", "private", "arpa", "test",
           "invalid", "example", "onion"}


class BadStations(ValueError):
    pass


def shown(value):
    """A value for an error message, with nothing in it that a terminal or a GitHub log would act on"""
    return ascii(value)[:80]


def check_text(what, text, longest):
    if not text or text != text.strip():
        raise BadStations("%s is empty or has a blank at its end" % what)
    if len(text) > longest:
        raise BadStations("%s is longer than %d characters" % (what, longest))
    if re.search("[<>]", text):
        raise BadStations("%s has < or > in it" % what)


def check_address(address):
    if len(address) > ADDRESS_LENGTH:
        raise BadStations("the address is longer than %d characters" % ADDRESS_LENGTH)
    match = ADDRESS.fullmatch(address)
    if not match or NOT_IN_LINKS.search(address):
        raise BadStations("the address is not allowed: %s" % shown(address))
    host, port = match.group(1), match.group(2)
    labels = host.split(".")
    # A name, never a number: that leaves out every way to write an IP address, so also those of a home network
    if len(labels) < 2 or len(host) > 253 or not all(LABEL.fullmatch(label) for label in labels) \
            or not re.fullmatch("[a-z]{2,}", labels[-1]) or labels[-1] in AT_HOME:
        raise BadStations("the server is not a name on the internet: %s" % shown(host))
    if port is not None and not 1 <= int(port) <= 65535:
        raise BadStations("the port is not allowed: %s" % shown(port))


def read_stations(raw):
    """Bytes in, a list of (genre, name, address) out. Raises BadStations, a ValueError."""
    if len(raw) > LIST_MAX:
        raise BadStations("longer than %d bytes" % LIST_MAX)
    if re.search(rb"[^\n -~]", raw):
        raise BadStations("something other than plain ASCII text and line feeds")
    lines = raw.decode("ascii").split("\n")
    if lines[-1] == "":
        lines.pop()
    if not lines or lines[0] != "#EXTM3U":
        raise BadStations("the first line is not #EXTM3U")
    stations, genres, addresses, names = [], {}, set(), set()
    genre = name = None
    for number, line in enumerate(lines[1:], 2):
        try:
            if name is not None:
                check_address(line)
                if line in addresses:
                    raise BadStations("the address is there twice")
                addresses.add(line)
                stations.append((genre, name, line))
                genres[genre] += 1
                if genres[genre] > GENRE_MAX:
                    raise BadStations("more than %d stations in a genre" % GENRE_MAX)
                name = None
            elif line.startswith("#EXTGRP:"):
                if genre is not None and not genres[genre]:
                    raise BadStations("the genre before has no stations")
                genre = line[8:]
                check_text("the genre", genre, GENRE_LENGTH)
                if genre.lower() in (known.lower() for known in genres):
                    raise BadStations("the genre is there twice")
                genres[genre] = 0
            elif line.startswith("#EXTINF:-1,"):
                name = line[11:]
                check_text("the name", name, NAME_LENGTH)
                if genre is None:
                    raise BadStations("a station before the first genre")
                if name.lower() in names: # they would be the same file on the card
                    raise BadStations("the name is there twice")
                names.add(name.lower())
            else:
                raise BadStations("not a line of such a list: %s" % shown(line))
        except BadStations as e:
            raise BadStations("line %d: %s" % (number, e))
    if name is not None or not stations or not genres[genre]:
        raise BadStations("the list ends too early")
    if len(stations) > STATIONS_MAX:
        raise BadStations("more than %d stations" % STATIONS_MAX)
    if len(genres) > GENRES_MAX:
        raise BadStations("more than %d genres" % GENRES_MAX)
    return stations


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        with open(sys.argv[1], "rb") as f:
            found = read_stations(f.read(LIST_MAX + 1))
    except BadStations as e:
        sys.exit("Refused: %s" % e)
    print("%d stations in %d genres, all rules kept" % (len(found), len({s[0] for s in found})))
