"""The rules for the store list of extra apps (store/apps.json, docs/lafvin/apps.md). MIT licence.

Treats the list as hostile: anything not expressly allowed is refused, and so is the whole list with it.
The same file is in wilcox101-maker.github.io/tools, where the site checks the list again before it copies it.
Change both together. No imports beyond Python itself, and nothing from the list is ever run or used as a path.
"""
import json
import re
import unicodedata

KIT = "lafvin-retro-game"
SLOT = 1920 * 1024          # the flash slot, and so the largest app
SMALLEST = 4096             # the kit refuses anything below one flash sector
LIST_MAX = 64 * 1024
APPS_MAX = 32
# Field: longest text the kit keeps, in bytes (launcher/main/extras.h), and whether it may be missing
FIELDS = {"id": (15, False), "name": (31, False), "version": (15, False), "about": (199, True), "licence": (63, False),
          "source": (159, False), "download": (255, False), "sha256": (64, False), "folder": (15, True), "extensions": (31, True)}
PATTERNS = {"id": r"[a-z0-9-]+", "folder": r"[a-z0-9-]*", "extensions": r"[a-z0-9 ]*", "sha256": r"[0-9a-f]{64}",
            "source": r"https://[A-Za-z0-9.-]+(:[0-9]+)?(/[!-~]*)?", "download": r"https://[A-Za-z0-9.-]+(:[0-9]+)?/[!-~]+"}
NOT_IN_LINKS = re.compile(r"[\"'<>\\`{}|^]")

# Our own list is held to more than the kit needs. Apps come from this repository only, built by us from source that was
# read; the source link goes to a site that hosts code.
OFFICIAL_DOWNLOAD = "https://raw.githubusercontent.com/wilcox101-maker/Lafvin-ESP32-S3-Retro-Game-Handheld-Maxxed/main/store/%s-%s.bin"
OFFICIAL_SOURCE = r"https://(github\.com|gitlab\.com|codeberg\.org)(/[A-Za-z0-9_.-]+){2,}/?"
OFFICIAL_VERSION = r"[0-9A-Za-z]+([.-][0-9A-Za-z]+)*"


class BadList(ValueError):
    pass


def shown(value):
    """A value for an error message, with nothing in it that a terminal or a GitHub log would act on"""
    return ascii(value)[:80]


def _no_twins(pairs):
    # Of two fields with the same name Python and browsers take the last, the kit's cJSON the first (and it ignores
    # upper and lower case). A list with twins would show one app here and install another.
    names = [name.lower() for name, _ in pairs]
    if len(set(names)) != len(names):
        raise BadList("a field is there twice")
    return dict(pairs)


def _no_constant(name):
    raise BadList("%s is not JSON" % name)


def check_text(field, value):
    # Control characters, and invisible ones that hide text or turn its direction round
    for c in value:
        if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"):
            raise BadList("%s has a control or invisible character: %s" % (field, shown(value)))


def check_entry(entry, official=False):
    """Raises BadList unless every field follows the rules"""
    if not isinstance(entry, dict):
        raise BadList("an entry is not an object")
    unknown = set(entry) - set(FIELDS) - {"size"}
    if unknown:
        raise BadList("unknown fields: %s" % shown(sorted(unknown)))
    for field, (longest, optional) in FIELDS.items():
        value = entry.get(field, "" if optional else None)
        if not isinstance(value, str) or (not value.strip() and not optional):
            raise BadList("%s is missing" % field)
        check_text(field, value)
        if len(value.encode()) > longest:
            raise BadList("%s is longer than %d bytes" % (field, longest))
        if field in PATTERNS and not re.fullmatch(PATTERNS[field], value):
            raise BadList("%s is not allowed: %s" % (field, shown(value)))
    for field in ("source", "download"):
        if NOT_IN_LINKS.search(entry[field]):
            raise BadList("%s is not allowed: %s" % (field, shown(entry[field])))
    if entry["id"] == "list":
        raise BadList("this id is taken")
    size = entry.get("size")
    if type(size) is not int or not SMALLEST <= size <= SLOT:
        raise BadList("size is missing, too small or too large")
    if bool(entry.get("folder")) != bool(entry.get("extensions")):
        raise BadList("folder and extensions go together")
    if official:
        for field in ("name", "about", "licence"):
            if re.search("[<>]", entry.get(field, "")):
                raise BadList("%s has < or > in it" % field)
        if max(entry["name"]) > "\xff":  # letters of other alphabets can look just like ours, and so one app like another
            raise BadList("name has letters from another alphabet: %s" % shown(entry["name"]))
        if not re.fullmatch(OFFICIAL_VERSION, entry["version"]):
            raise BadList("version is not allowed: %s" % shown(entry["version"]))
        if not re.fullmatch(OFFICIAL_SOURCE, entry["source"]) or "/." in entry["source"]:
            raise BadList("source is not on a site we link to: %s" % shown(entry["source"]))
        if entry["download"] != OFFICIAL_DOWNLOAD % (entry["id"], entry["version"]):
            raise BadList("download is not store/<id>-<version>.bin of this repository: %s" % shown(entry["download"]))


def read_list(raw, official=False):
    """Bytes in, the checked entries out. Raises BadList."""
    if len(raw) > LIST_MAX:
        raise BadList("longer than %d bytes" % LIST_MAX)
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_twins, parse_constant=_no_constant)
    except BadList:
        raise
    except (ValueError, RecursionError) as e:
        raise BadList("not JSON (%s)" % type(e).__name__)
    if not isinstance(data, dict) or set(data) - {"number"} != {"format", "kit", "apps"}:
        raise BadList("a list has format, kit, apps and perhaps a number, and nothing else")
    # Goes up with every signed list, so that a kit can refuse an old one that is played back to it
    if "number" in data and (type(data["number"]) is not int or not 1 <= data["number"] <= 0x7FFFFFFF):
        raise BadList("the number is not allowed")
    if type(data["format"]) is not int or data["format"] != 1 or data["kit"] != KIT or not isinstance(data["apps"], list):
        raise BadList("not a list for this kit")
    if len(data["apps"]) > APPS_MAX:
        raise BadList("more than %d apps" % APPS_MAX)
    seen, names = set(), set()
    for number, entry in enumerate(data["apps"], 1):
        try:
            check_entry(entry, official)
            if entry["id"] in seen:
                raise BadList("listed twice")
            name = re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", entry["name"]).lower())
            if official and (not name or name in names):
                raise BadList("another app has this name: %s" % shown(entry["name"]))
        except BadList as e:
            raise BadList("app %d: %s" % (number, e))
        seen.add(entry["id"])
        names.add(name)
    return data["apps"]
