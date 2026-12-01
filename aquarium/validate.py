"""Checks a project's aquarium before it is shown: python validate.py [project_dir] [--stamp]

- .aquarium/scene.json follows the format (aquarium/scene.schema.json), ids and references hold together,
  regexes compile, the back row is not over capacity;
- nothing on screen looks like a secret, an IP, a URL, an e-mail or a host name;
- every custom furniture (.aquarium/furniture/*.svg) follows the contract (docs/SPEC.md section 5): it is
  cleaned in place (unknown attributes dropped) and refused if it carries anything active (script, link, event).
--stamp records a fingerprint of what /aquarium-init read, so a later session can tell the office is stale.
Prints ERROR / WARN lines for the agent to fix, then "ok"; exit code 1 when there is an error.
"""
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hook import SECRET, fingerprint  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
CATALOG = json.loads((HERE / "web" / "catalog" / "index.json").read_text(encoding="utf-8"))
FIXED = {"inbox", "archive", "check", "docs", "ship", "plan", "coffee", "desk", "light", "board"}
REQUIRED = {"desk", "plan"}
SOUNDS = {"drawer", "inbox", "archive", "code", "gears", "chart", "check", "docs", "ship", "light", "coffee", "plan", "desk", "board"}
ID = re.compile(r"^[a-z0-9_-]{1,32}$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
TOP = {"version", "lang", "title", "user", "theme", "palette", "project_pattern", "fingerprint", "stations", "characters", "rules"}
ST_KEYS = {"id", "role", "label", "desc", "furniture", "color", "sound", "enabled"}
# what must never be painted on screen
LEAK = [(re.compile(r"\b\d{1,3}(\.\d{1,3}){3}\b"), "an IP address"), (re.compile(r"https?://|www\.", re.I), "a URL"),
        (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "an e-mail"), (re.compile(r"\b[a-z0-9-]+\.[a-z0-9-]+\.(com|net|org|fr|io|local|lan|corp|internal)\b", re.I), "a host name"),
        (SECRET, "a secret")]

# SVG contract: allowed elements and attributes, animation classes the page knows
# flat style: no gradient nor clip (they would need ids, reserved for built-in furniture)
TAGS = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan", "title"}
ATTRS = {"x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "d", "points", "transform", "fill",
         "fill-opacity", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-dasharray", "stroke-opacity", "opacity",
         "class", "style", "viewBox", "font-size", "font-weight", "font-family", "text-anchor", "dominant-baseline",
         "id", "data-w", "data-d", "data-h",
         "data-tint", "paint-order", "letter-spacing"}
CLASSES = {"a-blink", "a-slide", "a-type", "a-spin", "a-spark", "a-grow", "a-march", "a-glow", "a-tap", "a-bounce", "a-steam"}
ACTIVE = re.compile(r"javascript:|expression\s*\(|@import|url\(\s*['\"]?(?!#)", re.I)
STYLE = re.compile(r"^\s*((animation-delay|transform-origin)\s*:\s*[-\w.% ]+;?\s*)*$")


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def local(tag):
    return tag.split("}", 1)[-1]


def clean_svg(path, rep):
    """Cleans one custom furniture in place. Returns (w, d) or None when refused."""
    name = f"furniture/{path.name}"
    raw = path.read_bytes()
    if len(raw) > 20_000:
        return rep.err(f"{name}: {len(raw)} bytes, 20 KB max")
    text = raw.decode("utf-8", "replace")
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.I):
        return rep.err(f"{name}: DOCTYPE / ENTITY are not allowed")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        return rep.err(f"{name}: not valid XML ({e})")
    if local(root.tag) != "svg":
        return rep.err(f"{name}: the root element must be <svg>")
    refused = []
    for parent in root.iter():
        for child in list(parent):
            if local(child.tag) not in TAGS:
                refused.append(f"<{local(child.tag)}>")
                parent.remove(child)
    for n in root.iter():
        for k in list(n.attrib):
            key, v = local(k), n.attrib[k]
            if key.lower().startswith("on") or "href" in key.lower() or ACTIVE.search(v):
                refused.append(f"{key}=")
            elif key not in ATTRS and key != "xmlns":
                rep.warn(f"{name}: attribute {key} dropped")
            elif key == "style" and not STYLE.match(v):
                rep.warn(f"{name}: style '{v[:40]}' dropped (only animation-delay and transform-origin)")
            elif key == "class" and not set(v.split()) <= CLASSES:
                rep.warn(f"{name}: unknown classes {sorted(set(v.split()) - CLASSES)} dropped")
                kept = " ".join(c for c in v.split() if c in CLASSES)
                if kept:
                    n.attrib[k] = kept
                    continue
            elif key == "id":
                rep.warn(f"{name}: id '{v}' dropped (ids are reserved for built-in furniture)")
            else:
                continue
            del n.attrib[k]
    if refused:
        return rep.err(f"{name}: refused, it contains {', '.join(sorted(set(refused)))}")
    try:
        w, d = float(root.attrib.get("data-w", "")), float(root.attrib.get("data-d", ""))
    except ValueError:
        return rep.err(f"{name}: data-w and data-d (footprint in cells) are required on <svg>")
    if not (0.3 <= w <= 2.5 and 0.3 <= d <= 2.5):
        return rep.err(f"{name}: footprint {w} x {d} out of range (0.3 to 2.5 cells)")
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    path.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")
    return w, d


def back_row_end(placed):
    """Same rule as the page: archives, sources every 1.0, workshops every 2.4 from 9.2 when they fit."""
    x, prev, n_ws, end = 0.4, None, sum(1 for r, _ in placed if r == "workshop"), 0
    for role, w in placed:
        if role == "workshop" and prev != "workshop":
            x = max(x + 0.35, 9.2 if n_ws * 2.4 + 9.2 <= 16.2 else 0)
        end = x + w
        x += max(w + 0.15, 1.0) if role == "source" else max(w + 0.4, 2.4) if role == "workshop" else w + 0.65
        prev = role
    return end


def leak(where, text, rep):
    for rx, what in LEAK:
        if text and rx.search(str(text)):
            rep.err(f"{where}: looks like {what}; nothing private may be shown on screen")


def check(root, rep):
    aq = root / ".aquarium"
    try:
        scene = json.loads((aq / "scene.json").read_text(encoding="utf-8"))
    except OSError:
        return rep.err(".aquarium/scene.json not found"), None
    except ValueError as e:
        return rep.err(f"scene.json is not valid JSON ({e})"), None
    if not isinstance(scene, dict) or scene.get("version") != 2:
        return rep.err('scene.json: "version": 2 is required'), None
    for k in set(scene) - TOP:
        rep.err(f"scene.json: unknown key '{k}'")
    if scene.get("lang", "en") not in ("en", "fr"):
        rep.err('lang must be "en" or "fr"')
    if scene.get("theme", "data") not in ("tech", "data", "plateau", "support"):
        rep.err("theme must be tech, data, plateau or support")
    for k, v in (scene.get("palette") or {}).items():
        if k not in ("floor", "wall") or not HEX.match(str(v)):
            rep.err(f"palette.{k}: floor / wall as #rrggbb only")
    for k, n in (("title", 24), ("user", 24)):
        if len(str(scene.get(k, ""))) > n:
            rep.err(f"{k}: {n} characters max")
        leak(k, scene.get(k), rep)
    if scene.get("project_pattern"):
        try:
            if re.compile(scene["project_pattern"]).groups != 1:
                rep.err("project_pattern needs exactly one group")
        except re.error as e:
            rep.err(f"project_pattern does not compile ({e})")

    ids, placed, customs, archive = set(FIXED), [], set(), True
    stations = scene.get("stations")
    if not isinstance(stations, list):
        return rep.err("stations must be a list"), None
    for i, s in enumerate(stations):
        where = f"stations[{i}]"
        if not isinstance(s, dict) or not ID.match(str(s.get("id", ""))):
            rep.err(f"{where}: id must match [a-z0-9_-], 32 characters max")
            continue
        sid, role = s["id"], s.get("role", "fixed" if s["id"] in FIXED else None)
        where = f"station '{sid}'"
        for k in set(s) - ST_KEYS:
            rep.err(f"{where}: unknown key '{k}'")
        if role not in ("source", "workshop", "fixed"):
            rep.err(f"{where}: role must be source, workshop or fixed")
            continue
        if role == "fixed":
            if sid not in FIXED:
                rep.err(f"{where}: not a fixed station ({', '.join(sorted(FIXED))})")
            if s.get("enabled") is False and sid in REQUIRED:
                rep.err(f"{where}: desk and plan cannot be removed")
        else:
            if sid in ids:
                rep.err(f"{where}: duplicate id (or the id of a fixed station)")
            ids.add(sid)
            if "enabled" in s:
                rep.err(f"{where}: enabled is for fixed stations only")
        if len(str(s.get("label", ""))) > 14:
            rep.err(f"{where}: label 14 characters max")
        if len(str(s.get("desc", ""))) > 90:
            rep.err(f"{where}: desc 90 characters max")
        leak(where, s.get("label"), rep)
        leak(where, s.get("desc"), rep)
        if "color" in s and not HEX.match(str(s["color"])):
            rep.err(f"{where}: color as #rrggbb")
        if "sound" in s and s["sound"] not in SOUNDS:
            rep.err(f"{where}: sound must be one of {', '.join(sorted(SOUNDS))}")
        f = s.get("furniture") or (None if role == "fixed" else "cabinet" if role == "source" else "screen_code")
        if f is None:
            pass
        elif str(f).startswith("custom:"):
            name = str(f)[7:]
            if not re.fullmatch(r"[a-z0-9_-]{1,40}", name):
                rep.err(f"{where}: custom furniture name must match [a-z0-9_-]")
            elif not (aq / "furniture" / f"{name}.svg").exists():
                rep.err(f"{where}: .aquarium/furniture/{name}.svg not found")
            else:
                customs.add(name)
        elif f not in CATALOG:
            rep.err(f"{where}: furniture '{f}' is not in the catalog")
        if role in ("source", "workshop"):
            placed.append((role, f))
        if sid == "archive" and s.get("enabled") is False:
            archive = False

    sizes = {name: clean_svg(aq / "furniture" / f"{name}.svg", rep) for name in sorted(customs)}
    width = lambda f: (sizes.get(f[7:]) or (1.0,))[0] if f.startswith("custom:") else CATALOG.get(f, {"w": 1.0})["w"]
    row = ([("fixed", CATALOG["archive_boxes"]["w"])] if archive else []) + [(r, width(f)) for r, f in placed]
    sources = sum(1 for r, _ in row if r == "source")
    if sources > 6:
        rep.warn(f"{sources} sources: the room widens; 6 or fewer read better")
    if back_row_end(row) > 21.8:
        rep.err("too many sources / workshops for the back row (22 cells): merge or remove some")

    reached = set()
    for i, r in enumerate(scene.get("rules") or []):
        where = f"rules[{i}]"
        if not isinstance(r, dict) or "match" not in r or "station" not in r:
            rep.err(f"{where}: match and station are required")
            continue
        for k in set(r) - {"match", "station", "action", "bubble"}:
            rep.err(f"{where}: unknown key '{k}'")
        try:
            rx = re.compile(r["match"], re.I)
            if rx.search("") is not None and i < len(scene["rules"]) - 1:
                rep.err(f"{where}: '{r['match']}' matches everything and hides the rules after it")
        except re.error as e:
            rep.err(f"{where}: regex does not compile ({e})")
        if r["station"] not in ids:
            rep.err(f"{where}: station '{r['station']}' does not exist")
        reached.add(r["station"])
        if r.get("action", "read") not in ("read", "write", "check", "tidy"):
            rep.err(f"{where}: action must be read, write, check or tidy")
        if len(str(r.get("bubble", ""))) > 60:
            rep.err(f"{where}: bubble 60 characters max")
        leak(where, r.get("bubble"), rep)
    for s in stations:
        if isinstance(s, dict) and s.get("role") in ("source", "workshop") and s.get("id") not in reached:
            rep.warn(f"station '{s.get('id')}': no rule sends the agent there")

    chars = scene.get("characters") or []
    if len(chars) > 6:
        rep.err("characters: 6 max")
    for i, c in enumerate(chars):
        if not isinstance(c, dict) or not ID.match(str(c.get("id", ""))):
            rep.err(f"characters[{i}]: id must match [a-z0-9_-]")
            continue
        if c.get("home") and c["home"] not in ids:
            rep.err(f"characters[{i}]: home '{c['home']}' does not exist")
        if "color" in c and not HEX.match(str(c["color"])):
            rep.err(f"characters[{i}]: color as #rrggbb")
        leak(f"characters[{i}]", c.get("name"), rep)
        for k in set(c) - {"id", "name", "color", "match", "home"}:
            rep.err(f"characters[{i}]: unknown key '{k}'")
        if len(str(c.get("name", ""))) > 14:
            rep.err(f"characters[{i}]: name 14 characters max")
    # sub-agents of the project without a character still show up, as grey helpers: only a hint
    declared = {str(c.get("match") or c.get("id", "")).lower() for c in chars if isinstance(c, dict)}
    for f in sorted((root / ".claude" / "agents").glob("*.md")):
        m = re.search(r"^name:\s*([\w:.-]+)", f.read_text(encoding="utf-8", errors="replace"), re.M)
        if m and m.group(1).lower() not in declared:
            rep.warn(f"sub-agent '{m.group(1)}' (.claude/agents/{f.name}) has no character: it will appear as a grey helper")
    return None, scene


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    root = pathlib.Path(args[0] if args else ".").resolve()
    rep = Report()
    _, scene = check(root, rep)
    for w in rep.warnings:
        print(f"WARN: {w}")
    for e in rep.errors:
        print(f"ERROR: {e}")
    if rep.errors:
        return 1
    if "--stamp" in argv and scene is not None:
        scene["fingerprint"] = fingerprint(root)
        (root / ".aquarium" / "scene.json").write_text(json.dumps(scene, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
