#!/usr/bin/env python3
"""Recipes and what the app learns: two layers, read on every edit. Stdlib only.

    py recipes.py list                         the recipes
    py recipes.py show <id>                    a recipe with its style as an edit sees it (shared + its own)
    py recipes.py taste <id>                   the taste rules an edit of this recipe reads (shared, then its own)
    py recipes.py propose <edit_dir> rule "<rule>" [--replaces "<old rule>"] [--recipe <id>]   a taste rule learned
                                               from a retouch, for the user to place (every video, some recipes, or
                                               skip) on the job page; --replaces names the rule it contradicts, which
                                               comes out wherever the new one goes
    py recipes.py proposals <edit_dir>         what is waiting for the user's choice
    py recipes.py decide <edit_dir> <n> all|<recipe ids>|skip   place one: every video, some recipes, or nowhere
    py recipes.py demo                         self-check

The layers, in the app's data folder (~/.content-creator-assistant, CCA_HOME overrides it):

    capcut-style.json        SHARED style: what every edit starts from, whatever the recipe (and any new recipe)
    taste.md                 SHARED taste rules: read first by every edit
    recipes/<id>.json        {"id", "name", "aspect", "media", "voiceover", "add", "overrides": {...}}: only where this
                             recipe differs from the shared style; it wins over the shared style
    recipes/<id>.taste.md    only this recipe's own rules, read after the shared ones (they win on a clash)
    recipes/<id>.log.jsonl   every change to the recipe, dated, with the edit it was learned from
    shared.log.jsonl         every change to the shared layer

A style is {role: {field: value}} plus a few single values (card_hold, font, music...). Roles end in _tall (9:16)
or _wide (16:9) where a shape needs its own look; the plain role is the start for both shapes.

Learning never saves by itself. capcut.py learn (style, and the parts the user took out or put in) and `propose`
(taste rules) write proposals to <edit_dir>/learn.json; the job page shows each with a choice: every video (the
shared layer, and the same key is taken out of every recipe's overrides so all of them really get it), chosen
recipes (their overrides), or skip.

What decides what, so nothing learned can contradict anything else:
    whether a part is in the edit   the job's ticks (cut, popups, broll, motion, music), which start from the
                                    recipe's "add". Learn changes a part's tick ("tick" proposals: the user removed
                                    every one, or added it by hand); a taste rule never turns a part on or off
    how a part looks and sounds     the shared style, the recipe's overrides on top ("style" proposals)
    everything else                 the taste rules, the recipe's own after the shared ones ("rule" proposals; a
                                    new rule that contradicts an old one replaces it)
"""
import copy
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

DEFAULTS = [
    {"id": "talking-head", "name": "Talking head 9:16", "aspect": "9:16", "media": "take", "voiceover": "none",
     "add": ["cut", "popups", "broll", "motion", "music"]},
    {"id": "vo-vlog-wide", "name": "Voiceover vlog 16:9", "aspect": "16:9", "media": "all", "voiceover": "after",
     "add": ["cut", "popups", "motion", "music"],
     # the user's Japan vlogs: small animations inside the safe zone, their travel music at 11%, the soft pop
     "overrides": {"motion_wide": {"scale": 0.30, "x": 0.0, "y": 0.35},
                   "music_wide": {"name": "Travel Vlog Chill", "volume": 0.11}, "overlay_sound": "capcut-pop"}},
    {"id": "vo-vlog-tall", "name": "Voiceover vlog 9:16", "aspect": "9:16", "media": "all", "voiceover": "recorded",
     "add": ["cut", "popups", "motion", "music"]},
    {"id": "free-form", "name": "Free-form", "aspect": "9:16", "media": "take", "voiceover": "none", "add": ["cut"]},
]
ATOMIC = ("font", "cta_sound", "music", "music_tall", "music_wide")   # change as one value, never field by field
ADDS = ["cut", "zooms", "popups", "broll", "motion", "music"]   # the parts an edit can have: the job's ticks, in page order
PART_NAMES = {"cut": "Cut", "zooms": "Zoom cuts", "popups": "Headline, pop-ups and CTA", "broll": "B-roll and photos",
              "motion": "Animations", "music": "Music"}
SKIP_KEYS = ("learned_from",)
ROLE_NAMES = {"headline": "Headline", "popup": "Pop-up", "label": "Price label", "cta": "CTA", "captions": "Captions",
              "motion": "Animation", "volumes": "Volume of", "fit": "Text fit", "card_hold": "Cards stay up",
              "overlay_sound": "Pop-up sound", "cta_sound": "CTA sound", "zoom": "Zoom cuts"}
FIELD_NAMES = {"y": "height on screen", "scale": "scale", "size": "font size", "color": "colour", "outline": "outline",
               "outline_width": "outline thickness", "bold": "bold", "italic": "italic", "box": "box behind the text",
               "lowercase": "lowercase", "punctuation": "punctuation", "gaps": "while a card is up",
               "main_under_voiceover": "footage under a voiceover", "voiceover": "voiceover", "sfx": "sound effects",
               "x": "left-right place", "volume": "volume", "on": "on", "per_min": "a minute",
               "length": "length kept"}


def home():
    return Path(os.environ.get("CCA_HOME") or Path.home() / ".content-creator-assistant")


def folder():
    return home() / "recipes"


def _read(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, data):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def _log(path, change, learned_from=None, undo=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"at": time.strftime("%Y-%m-%d %H:%M"), "change": change}
    if learned_from:
        row["from"] = learned_from
    if undo:
        row["undo"] = undo   # how Revert puts it back (a recipe's own look or rule)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def log(rid, change, learned_from=None, undo=None):
    _log(_log_path(rid), change, learned_from, undo)


def _log_path(rid):
    return folder() / f"{rid}.log.jsonl" if rid != "all" else home() / "shared.log.jsonl"


def _rows(rid):
    try:
        return [json.loads(x) for x in _log_path(rid).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def _same(a, b):
    """Two undo records touch the same thing: one look (key and field) or one rule."""
    if not a or not b:
        return False
    if a["kind"] == "style" and b["kind"] == "style":
        return a["key"] == b["key"] and (a["field"] is None or b["field"] is None or a["field"] == b["field"])
    if a["kind"] == "tick" or b["kind"] == "tick":
        return a["kind"] == b["kind"] == "tick" and a["part"] == b["part"]
    if a["kind"] == "style" or b["kind"] == "style":
        return False
    rules = lambda u: {x for x in (u.get("rule"), u.get("old")) if x}   # noqa: E731 (a swap touches both rules)
    return bool(rules(a) & rules(b))


def _newer(rows, i):
    """A later change, not reverted, to what change i changed: reverting i would throw that one away."""
    u = rows[i].get("undo")
    return any(_same(u, r.get("undo")) and not r.get("reverted") for r in rows[i + 1:])


def history(rid, n=50):
    """The last n changes, each with i (its place in the log, for Revert), in plain words. why: what stops a Revert
    ("old": logged before Revert existed, "newer": a later change to the same look or rule, "" when it can)."""
    rows = _rows(rid)
    out = []
    for i, r in list(enumerate(rows))[-n:]:
        why = "" if r.get("reverted") else "old" if not r.get("undo") else "newer" if _newer(rows, i) else ""
        out.append({**{k: v for k, v in r.items() if k != "undo"}, "i": i, "change": plain(r["change"]),
                    "can_revert": bool(r.get("undo")) and not r.get("reverted") and not why,
                    "why": why if r.get("undo") or _style_line(r["change"]) else ""})
    return out


def _style_line(text):
    """A log line that changed a look or a rule: not a setting (Save's Undo covers those), a start, or a revert."""
    return not re.match(r"^(renamed |description changed|\w+ set to |started from|made from|reverted|now follows)", text)


def _nice(v):
    """A file-style name ("capcut-pop", "travel-poster") as words: "CapCut pop", "Travel poster"."""
    if isinstance(v, str) and re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)+", v):
        return re.sub(r"^Capcut\b", "CapCut", re.sub(r"[-_]", " ", v).capitalize())
    return v


def _pct(v):
    """CapCut's place on screen (-1 to 1, 0 the middle) as a percent from the bottom or the left."""
    return f"{round((float(v) + 1) / 2 * 100)}%"


def plain(text):
    """An older log line in today's words, the same words the look uses: "a -> b" reads "b (was a)", heights read as
    percents from the bottom, sizes as percents, Card hold as Cards stay up in seconds, volumes as percents."""
    m = re.match(r"^(.*?): (\S+) -> (\S+)$", text)
    if m:
        text = f"{m.group(1)}: {m.group(3)} (was {m.group(2)})"
    text = text.replace("house style", "shared style")
    num = r"(-?\d*\.?\d+)"
    sec = lambda v: f"{round(float(v), 2):g} s"
    m = re.match(rf"^Card hold: {num}(?: \(was {num}\))?$", text)
    if m:
        text = f"Cards stay up: {sec(m.group(1))}" + (f" (was {sec(m.group(2))})" if m.group(2) else "")
    loud = lambda v: "muted" if float(v) == 0 else f"{round(float(v) * 100)}%"
    m = re.match(rf"^Volume (?!of )(.*?): {num}(?: \(was {num}\))?$", text)
    if m:
        text = f"Volume of {m.group(1)}: {loud(m.group(2))}" + (f" (was {loud(m.group(3))})" if m.group(3) else "")
    gap = lambda v: "hidden" if v == "on" else "shown"
    m = re.match(r"^(.*?) (?:only where no card is up|hidden while a card is up): (on|off)(?: \(was (on|off)\))?$", text)
    if m:
        text = f"{m.group(1)} while a card is up: {gap(m.group(2))}" + (f" (was {gap(m.group(3))})" if m.group(3) else "")
    m = re.match(r"^(.*?): ([a-z0-9]+(?:-[a-z0-9]+)+)$", text)
    if m:
        text = f"{m.group(1)}: {_nice(m.group(2))}"
    m = re.match(rf"^(.*?(?:height on screen|left-right place)): {num}(, higher|, lower)? \(was {num}\)$", text)
    if m:
        side = "from the bottom" if "height" in m.group(1) else "from the left"
        text = f"{m.group(1)}: {_pct(m.group(2))} {side}{m.group(3) or ''} (was {_pct(m.group(4))})"
    m = re.match(rf"^(.*?(?<!font) size): {num} \(was {num}\)$", text)
    if m and float(m.group(2)) <= 4 and float(m.group(3)) <= 4:
        text = f"{m.group(1)}: {round(float(m.group(2)) * 100)}% (was {round(float(m.group(3)) * 100)}%)"
    return re.sub(r"(?<!font) size: (\d+%)", r" scale: \1", text)


# ---------------------------------------------------------------- style layers

def merge(base, top):
    """base with top over it, one level deep: a role's fields merge, single values are replaced."""
    out = copy.deepcopy(base)
    for k, v in (top or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict) and k not in ATOMIC:
            out[k] = {**out[k], **v}
        else:
            out[k] = copy.deepcopy(v)
    return out


def diff(base, full):
    """What full has that base does not (the overrides that turn base into full)."""
    out = {}
    for k, v in full.items():
        if k in SKIP_KEYS:
            continue
        b = base.get(k)
        if isinstance(v, dict) and isinstance(b, dict) and k not in ATOMIC:
            d = {f: x for f, x in v.items() if b.get(f) != x}
            if d:
                out[k] = d
        elif b != v:
            out[k] = copy.deepcopy(v)
    return out


def shared_style():
    return _read(home() / "capcut-style.json", {})


def seed():
    """Make any built-in recipe that is missing (no overrides: the shared style as it is), and move a recipe file from
    the first version (a full "style" copy) to overrides. Never changes how an edit looks. Returns what it did."""
    did = []
    sh = shared_style()
    for r in DEFAULTS:
        p = folder() / f"{r['id']}.json"
        cur = _read(p, None)
        if cur is None:
            _write(p, {**r, "overrides": r.get("overrides", {})})
            log(r["id"], "started from the shared style and taste rules")
            did.append(f"made {r['id']}")
        elif "style" in cur:
            cur["overrides"] = diff(sh, cur.pop("style"))
            _write(p, cur)
            did.append(f"layered {r['id']}")
    for p in folder().glob("*.json"):
        # music used to ride on the animations tick ("Animations and music"): it is its own tick now, so a recipe
        # that had animations keeps its music
        cur = _read(p, None)
        if isinstance(cur, dict) and isinstance(cur.get("add"), list) and cur.get("add_version", 1) < 2:
            if "motion" in cur["add"] and "music" not in cur["add"]:
                cur["add"].insert(cur["add"].index("motion") + 1, "music")
            cur["add_version"] = 2
            _write(p, cur)
            did.append(f"music tick {p.stem}")
    return did


def ids():
    seed()
    return sorted(p.stem for p in folder().glob("*.json") if not p.stem.endswith(".tmp"))


def get(rid):
    seed()
    return _read(folder() / f"{rid}.json", None) if rid else None


def all_recipes():
    order = [r["id"] for r in DEFAULTS]
    return [get(i) for i in sorted(ids(), key=lambda i: (order.index(i) if i in order else 99, i))]


def style(rid):
    """The style an edit of this recipe gets: the shared style with the recipe's overrides on top. None when there
    is no such recipe (the caller then uses the shared style alone)."""
    r = get(rid)
    return merge(shared_style(), r.get("overrides", {})) if r else None


def set_value(target, key, field, value, learned_from=None, label=None):
    """One style change into a layer. target "all": the shared style, and the same key taken out of every recipe's
    overrides, so every edit (every recipe, and recipes made later) gets it. A recipe id: its overrides only."""
    def put(d):
        if field is None:
            d[key] = copy.deepcopy(value)
        else:
            d.setdefault(key, {})[field] = copy.deepcopy(value)
    what = label or f"{key}{'.' + field if field else ''} -> {value}"
    if target == "all":
        sh = shared_style()
        put(sh)
        _write(home() / "capcut-style.json", sh)
        log("all", what, learned_from)
        for rid in ids():
            r = get(rid)
            o = r.get("overrides", {})
            if field is None and key in o:
                o.pop(key)
            elif field is not None and field in o.get(key, {}):
                o[key].pop(field)
                if not o[key]:
                    o.pop(key)
            else:
                continue
            _write(folder() / f"{rid}.json", r)
            log(rid, f"now follows the shared style for {what.split(':')[0]}", learned_from)
        return
    r = get(target)
    if not r:
        raise SystemExit(f"ERROR: no recipe '{target}'")
    o = r.setdefault("overrides", {})
    had = key in o if field is None else field in (o.get(key) or {})
    old = (o.get(key) if field is None else (o.get(key) or {}).get(field)) if had else None
    put(o)
    _write(folder() / f"{target}.json", r)
    log(target, what, learned_from, undo={"kind": "style", "key": key, "field": field, "had": had, "old": copy.deepcopy(old)})


# ---------------------------------------------------------------- taste layers

def taste_paths(rid):
    """[shared taste.md, the recipe's own rules]: what an edit reads, in that order (only the files that exist)."""
    out = [home() / "taste.md"]
    if rid:
        out.append(folder() / f"{rid}.taste.md")
    return [p for p in out if p.exists()]


def add_rule(target, rule, learned_from=None):
    p = home() / "taste.md" if target == "all" else folder() / f"{target}.taste.md"
    if target != "all" and not get(target):
        raise SystemExit(f"ERROR: no recipe '{target}'")
    text = p.read_text(encoding="utf-8") if p.exists() else (
        "# My editing taste\n" if target == "all" else f"# {get(target)['name']}: its own rules\n")
    if "## Learned" not in text:
        text = text.rstrip() + "\n\n## Learned\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.rstrip() + f"\n- {rule.strip()}\n", encoding="utf-8")
    log(target, f"rule: {rule.strip()}", learned_from, undo={"kind": "rule_drop", "rule": rule.strip()} if target != "all" else None)


# ---------------------------------------------------------------- managing recipes (the Recipes page)

BUILT_IN = {r["id"] for r in DEFAULTS}
EDITABLE = ("aspect", "media", "voiceover", "add")


def name_taken(name, but=None):
    return any(r["name"].strip().lower() == name.strip().lower() and r["id"] != but for r in all_recipes())


def detail(rid):
    """Everything the Recipes page shows for one recipe: its settings, its look (where it differs from the shared
    style, in words), its own rules, its history, and where it came from."""
    r = get(rid)
    if not r:
        raise ValueError(f"No recipe '{rid}'")
    looks = []   # each with group (what it styles) and item (the look without the group's name), for the page
    for k, v in sorted((r.get("overrides") or {}).items()):
        if isinstance(v, dict) and k not in ATOMIC:
            g = label_of(k, None, None, None).rsplit(":", 1)[0]
            for f, x in sorted(v.items()):
                lab = label_of(k, f, None, x)
                item = lab[len(g):].strip()
                looks.append({"label": lab, "key": k, "field": f, "group": "Volume" if g == "Volume of" else g,
                              "item": item[:1].upper() + item[1:]})
        else:
            lab = label_of(k, None, None, v)
            looks.append({"label": lab, "key": k, "field": None, "group": "Timing, music and sounds", "item": lab})
    looks.sort(key=lambda x: x["group"] == "Timing, music and sounds")
    tp = folder() / f"{rid}.taste.md"
    rules = [ln[2:].strip() for ln in (tp.read_text(encoding="utf-8").splitlines() if tp.exists() else []) if ln.startswith("- ")]
    kind = "built-in" if rid in BUILT_IN else "creator" if r.get("creator") else "edit" if r.get("made_from") else "custom"
    return {**{k: r.get(k) for k in ("id", "name", "description", "aspect", "media", "voiceover", "add", "motion_style",
                                     "creator", "made_from")},
            "kind": kind, "looks": looks, "rules": rules, "history": history(rid, 30)[::-1],
            "motion_style": _nice(r.get("motion_style"))}


def _drop_override(r, key, field):
    o = r.setdefault("overrides", {})
    if field is None:
        o.pop(key, None)
    else:
        (o.get(key) or {}).pop(field, None)
        if key in o and not o[key]:
            o.pop(key)


def _put_override(r, key, field, value):
    o = r.setdefault("overrides", {})
    if field is None:
        o[key] = copy.deepcopy(value)
    else:
        o.setdefault(key, {})[field] = copy.deepcopy(value)


def set_tick(rid, part, on, learned_from=None, label=None):
    """Whether a new edit of this recipe starts with the part ticked (its "add"). True when it changed (and logged,
    with how Revert puts it back), False when the recipe already had it so."""
    r = get(rid)
    if not r or part not in ADDS:
        raise ValueError(f"No recipe '{rid}'" if not r else f"No part '{part}'")
    add = list(r.get("add") or [])
    had = part in add
    if had == bool(on):
        return False
    r["add"] = [a for a in ADDS if a in add and a != part or a == part and on] + [a for a in add if a not in ADDS]
    _write(folder() / f"{rid}.json", r)
    log(rid, label or f"{PART_NAMES[part]} {'ticked' if on else 'unticked'} when a new edit starts", learned_from,
        undo={"kind": "tick", "part": part, "had": had})
    return True


def has_rule(target, rule):
    p = home() / "taste.md" if target == "all" else folder() / f"{target}.taste.md"
    return p.exists() and f"- {rule.strip()}" in [x.strip() for x in p.read_text(encoding="utf-8").splitlines()]


def _shared_rule_line(rule, add):
    """Take a rule line out of the shared taste.md (add False), or put it back under Learned (add True)."""
    p = home() / "taste.md"
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else ["# My editing taste"]
    if add:
        if f"- {rule}" not in [x.strip() for x in lines]:
            if "## Learned" not in lines:
                lines += ["", "## Learned"]
            lines.append(f"- {rule}")
    else:
        lines = [x for x in lines if x.strip() != f"- {rule}"]
    p.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _rule_lines(rid, rule, add):
    p = folder() / f"{rid}.taste.md"
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else [f"# {get(rid)['name']}: its own rules"]
    if add:
        if f"- {rule}" not in lines:
            if "## Learned" not in lines:
                lines += ["", "## Learned"]
            lines.append(f"- {rule}")
    else:
        lines = [x for x in lines if x.strip() != f"- {rule}"]
    p.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def remove_look(rid, key, field=None):
    """Take one of the recipe's own looks out: that part follows the shared style again. Revert puts it back."""
    r = get(rid)
    if not r:
        raise ValueError(f"No recipe '{rid}'")
    o = r.get("overrides") or {}
    if field is None and key not in o or field is not None and field not in (o.get(key) or {}):
        raise ValueError("That look is not in this recipe any more")
    old = o[key] if field is None else o[key][field]
    _drop_override(r, key, field)
    _write(folder() / f"{rid}.json", r)
    log(rid, f"removed its own {label_of(key, field, None, old)}: it follows the shared style",
        undo={"kind": "style", "key": key, "field": field, "had": True, "old": copy.deepcopy(old)})
    return detail(rid)


def remove_rule(rid, rule):
    if not get(rid):
        raise ValueError(f"No recipe '{rid}'")
    _rule_lines(rid, rule.strip(), add=False)
    log(rid, f"removed the rule: {rule.strip()}", undo={"kind": "rule_add", "rule": rule.strip()})
    return detail(rid)


def revert(rid, i):
    """Put back what change i (its place in the log) changed: a look, a rule added or a rule removed. The row is
    marked reverted and the revert is logged (it can't itself be reverted: change it again instead)."""
    r = get(rid)
    rows = _rows(rid)
    if not r or not 0 <= int(i) < len(rows):
        raise ValueError("No such change")
    row = rows[int(i)]
    u = row.get("undo")
    if not u or row.get("reverted"):
        raise ValueError("That change can't be reverted here")
    if _newer(rows, int(i)):
        raise ValueError("A newer change to the same look or rule came after it: revert that one first")
    if u["kind"] == "style":
        if u["had"]:
            _put_override(r, u["key"], u["field"], u["old"])
        else:
            _drop_override(r, u["key"], u["field"])
        _write(folder() / f"{rid}.json", r)
    elif u["kind"] == "rule_drop":
        _rule_lines(rid, u["rule"], add=False)
    elif u["kind"] == "rule_add":
        _rule_lines(rid, u["rule"], add=True)
    elif u["kind"] == "rule_swap":   # a rule that replaced another: the new one out, the old one back
        _rule_lines(rid, u["rule"], add=False)
        if u.get("had_old"):
            _rule_lines(rid, u["old"], add=True)
    elif u["kind"] == "tick":
        add = list(r.get("add") or [])
        r["add"] = [a for a in ADDS if a in add and a != u["part"] or a == u["part"] and u["had"]] + \
            [a for a in add if a not in ADDS]
        _write(folder() / f"{rid}.json", r)
    row["reverted"] = time.strftime("%Y-%m-%d %H:%M")
    _log_path(rid).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    log(rid, f"reverted: {plain(row['change'])}")
    return detail(rid)


def update(rid, fields):
    """Rename, describe, or change the settings a new edit of this recipe starts with. The id never changes (projects
    and jobs point at it)."""
    r = get(rid)
    if not r:
        raise ValueError(f"No recipe '{rid}'")
    said = []
    if "name" in fields:
        name = str(fields["name"] or "").strip()[:60]
        if not name:
            raise ValueError("A recipe needs a name")
        if name_taken(name, rid):
            raise ValueError(f"Another recipe is already called {name}")
        if name != r["name"]:
            said.append(f"renamed from {r['name']} to {name}")
            r["name"] = name
    if "description" in fields:
        d = str(fields["description"] or "").strip()[:400]
        if d != (r.get("description") or ""):
            r["description"] = d
            said.append("description changed")
    for k in EDITABLE:
        if k in fields and fields[k] != r.get(k):
            if k == "add" and not isinstance(fields[k], list):
                continue
            r[k] = fields[k]
            said.append(f"{k} set to {', '.join(fields[k]) if isinstance(fields[k], list) else fields[k]}")
    if said:
        _write(folder() / f"{rid}.json", r)
        log(rid, "; ".join(said))
    return detail(rid)


def duplicate(rid, name):
    """A copy under a new name: settings, look and rules, with its own history from here."""
    r = get(rid)
    name = (name or "").strip()[:60]
    if not r:
        raise ValueError(f"No recipe '{rid}'")
    if not name or name_taken(name):
        raise ValueError("Give the copy a name no other recipe has")
    nid = re.sub(r"[^\w-]+", "-", name.lower()).strip("-") or "recipe"
    while get(nid):
        nid += "-2"
    c = {**copy.deepcopy(r), "id": nid, "name": name, "made_from": {"recipe": rid}}
    c.pop("creator", None)
    _write(folder() / f"{nid}.json", c)
    tp = folder() / f"{rid}.taste.md"
    if tp.exists():
        body = tp.read_text(encoding="utf-8").split("\n", 1)[-1]
        (folder() / f"{nid}.taste.md").write_text(f"# {name}: its own rules\n{body}", encoding="utf-8")
    log(nid, f"copied from {r['name']}")
    return detail(nid)


def delete(rid, confirm):
    """Delete a recipe the user made. `confirm` must be its name, typed. Built-in recipes stay (they come back on their
    own). Nothing is lost for good: its files move to recipes/deleted/<id>-<time>/."""
    r = get(rid)
    if not r:
        raise ValueError(f"No recipe '{rid}'")
    if rid in BUILT_IN:
        raise ValueError("Built-in recipes cannot be deleted. Rename it, or change its settings, instead.")
    if (confirm or "").strip() != r["name"]:
        raise ValueError(f"Type the recipe's name exactly ({r['name']}) to delete it")
    to = folder() / "deleted" / f"{rid}-{time.strftime('%Y%m%d-%H%M%S')}"
    to.mkdir(parents=True, exist_ok=True)
    for p in folder().glob(f"{rid}.*"):
        if p.name in (f"{rid}.json", f"{rid}.taste.md", f"{rid}.log.jsonl"):
            shutil.move(str(p), to / p.name)
    _log(to / f"{rid}.log.jsonl", "deleted from the Recipes page")
    return {"deleted": rid, "kept_in": str(to)}


def from_edit(edit, name, base=None, settings=None, learned_from=None):
    """A new recipe made from one edit: the recipe it was edited with (its overrides and its own rules), then this
    edit's choices (aspect, media, voiceover, what to add, animation style), then everything the user changed by hand
    in it (every style change and rule in learn.json, applied or still open, except the ones they skipped). The
    shared style and taste stay as they are. Returns the new recipe."""
    name = (name or "").strip()
    if not name:
        raise ValueError("Give the recipe a name")
    rid = re.sub(r"[^\w-]+", "-", name.lower()).strip("-") or "recipe"
    if get(rid) or name_taken(name):
        raise ValueError(f"A recipe called {name} already exists: pick another name")
    b = get(base) or {}
    r = {"id": rid, "name": name, "aspect": b.get("aspect", "9:16"), "media": b.get("media", "take"),
         "voiceover": b.get("voiceover", "none"), "add": list(b.get("add") or ["cut"]), "add_version": 2,
         "overrides": copy.deepcopy(b.get("overrides") or {}), "made_from": {"edit": learned_from, "recipe": base}}
    if b.get("motion_style"):
        r["motion_style"] = b["motion_style"]
    for k in ("aspect", "media", "voiceover", "add", "motion_style"):
        if (settings or {}).get(k) not in (None, ""):
            r[k] = copy.deepcopy(settings[k])
    items = [x for x in proposals(edit)["items"] if x.get("applied_to") != "skipped"]
    looks, rules = 0, []
    for it in items:
        if it["kind"] == "style":
            if it["field"] is None:
                r["overrides"][it["key"]] = copy.deepcopy(it["new"])
            else:
                r["overrides"].setdefault(it["key"], {})[it["field"]] = copy.deepcopy(it["new"])
            looks += 1
        elif it.get("rule"):
            rules.append(it["rule"])
    r["overrides"] = diff(shared_style(), merge(shared_style(), r["overrides"]))   # only where it really differs
    _write(folder() / f"{rid}.json", r)
    own = folder() / f"{base}.taste.md" if base else None
    text = own.read_text(encoding="utf-8").split("\n", 1)[-1] if own and own.exists() else ""
    text = f"# {name}: its own rules\n" + (text.strip() + "\n" if text.strip() else "")
    if rules:
        text += ("" if "## Learned" in text else "\n## Learned\n") + "".join(f"- {x}\n" for x in rules if f"- {x}\n" not in text)
    (folder() / f"{rid}.taste.md").write_text(text, encoding="utf-8")
    log(rid, f"made from the edit {learned_from or edit}" + (f", starting from {b.get('name', base)}" if b else "")
        + f": {looks} look change{'s' * (looks != 1)} and {len(rules)} rule{'s' * (len(rules) != 1)} from the hand edits")
    return {**r, "looks": looks, "rules": len(rules)}


# ---------------------------------------------------------------- proposals (learn.json in the edit folder)

def label_of(key, field, old, new):
    """A style change in words, the new value first: "Cards stay up: 4 s (was 1.53 s)",
    "Captions (16:9) height on screen: 0.48, higher (was -0.65)". old None: the value alone (a recipe's look)."""
    base = key
    shape = ""
    for suf, name in (("_tall", " (9:16)"), ("_wide", " (16:9)")):
        if key.endswith(suf):
            base, shape = key[: -len(suf)], name
    role = ROLE_NAMES.get(base, base.replace("_", " ").capitalize())
    loud = base == "volumes" or field == "volume"   # a volume reads as a percent, 0 as muted
    def show(v):
        if v is None:
            return "not set"
        if isinstance(v, bool):
            if field == "gaps":
                return "hidden" if v else "shown"
            return "on" if v else "off"
        if isinstance(v, str):
            return _nice(v)
        if isinstance(v, dict):
            return v.get("title") or v.get("name") or "set"
        if isinstance(v, (int, float)):
            if loud:
                return "muted" if v == 0 else f"{round(v * 100)}%"
            if field in ("scale", "length"):
                return f"{round(v * 100)}%"
            if field in ("y", "x"):
                return _pct(v)
            n = f"{round(v, 2):g}"
            return f"{n} s" if base == "card_hold" else n
        return str(v)
    what = f"{role}{shape}" if field is None else f"{role}{shape} {FIELD_NAMES.get(field, field)}"
    now = show(new) + (" from the bottom" if field == "y" and isinstance(new, (int, float)) else
                       " from the left" if field == "x" and isinstance(new, (int, float)) else "")
    if field == "y" and isinstance(old, (int, float)) and isinstance(new, (int, float)) and old != new:
        now += ", higher" if new > old else ", lower"   # CapCut's y: up is positive
    return f"{what}: {now}" + (f" (was {show(old)})" if old is not None else "")


def _proposals_path(edit):
    return Path(edit) / "learn.json"


def proposals(edit):
    return _read(_proposals_path(edit), {"recipe": None, "from": None, "items": []})


def _save_proposals(edit, data):
    _write(_proposals_path(edit), data)


def propose_style(edit, recipe, learned_from, before, after, was=None):
    """Every field the retouch changed, as one proposal each, replacing any not yet answered from an earlier learn."""
    data = proposals(edit)
    data.update(recipe=recipe, **{"from": learned_from})
    items = [x for x in data["items"] if x.get("done") or x["kind"] != "style"]
    n = max([x["n"] for x in data["items"]] + [0])
    for k, v in diff(before, after).items():
        fields = [(None, v)] if not isinstance(v, dict) or k in ATOMIC else list(v.items())
        for f, new in fields:
            old = before.get(k) if f is None else (before.get(k) or {}).get(f)
            if was and was.get(k) is not None:   # what the edit was written with, the user's "before"
                old = was[k] if f is None else (was[k] or {}).get(f, old)
            if old == new:
                continue
            n += 1
            items.append({"n": n, "kind": "style", "key": k, "field": f, "old": old, "new": new,
                          "label": label_of(k, f, old, new), "suggest": [recipe] if recipe else ["all"]})
    data["items"] = items
    _save_proposals(edit, data)
    return [x for x in items if not x.get("done")]


def propose_tick(edit, part, on, why, recipe=None, learned_from=None):
    """A part the user took out of the edit, all of it (on False), or put in by hand (on True): whether new edits
    start with it ticked. Replaces an unanswered one for the same part from an earlier learn. Returns its number."""
    if part not in ADDS:
        raise ValueError(f"No part '{part}'")
    data = proposals(edit)
    recipe = recipe or data.get("recipe")
    data["items"] = [x for x in data["items"] if x.get("done") or not (x["kind"] == "tick" and x["part"] == part)]
    n = max([x["n"] for x in data["items"]] + [0]) + 1
    data["items"].append({"n": n, "kind": "tick", "part": part, "on": bool(on), "why": why,
                          "label": f"{PART_NAMES[part]}: {'ticked' if on else 'unticked'} when a new edit starts "
                                   f"({why}; you can still tick it on any edit)",
                          "suggest": [recipe] if recipe else ["all"]})
    data["recipe"] = data.get("recipe") or recipe
    data["from"] = data.get("from") or learned_from
    _save_proposals(edit, data)
    return n


def propose_rule(edit, rule, recipe=None, learned_from=None, replaces=None):
    data = proposals(edit)
    recipe = recipe or data.get("recipe")
    n = max([x["n"] for x in data["items"]] + [0]) + 1
    old = (replaces or "").strip().removeprefix("- ").strip() or None
    data["items"].append({"n": n, "kind": "rule", "rule": rule.strip(), **({"replaces": old} if old else {}),
                          "label": f"Replace the rule “{old}” with: {rule.strip()}" if old
                          else f"New rule: {rule.strip()}",
                          "suggest": [recipe] if recipe else ["all"]})
    data["recipe"] = data.get("recipe") or recipe
    data["from"] = data.get("from") or learned_from
    _save_proposals(edit, data)
    return n


def decide(edit, n, targets):
    """The user's choice for proposal n: ["all"] (every video), a list of recipe ids, or [] (skip)."""
    data = proposals(edit)
    it = next((x for x in data["items"] if x["n"] == int(n)), None)
    if not it or it.get("done"):
        raise ValueError("That change was already decided")
    targets = ["all"] if "all" in targets else [t for t in targets if get(t)]
    undo = []   # how undecide takes it back out: a recipe's log row (Revert), or what the shared layer had
    if it["kind"] == "tick":   # a part's tick lives in each recipe: "every video" is every recipe
        for t in (ids() if targets == ["all"] else targets):
            i = len(_rows(t))
            if set_tick(t, it["part"], it["on"], data.get("from"), it["label"].split(" (")[0]):
                undo.append({"t": t, "i": i})
        if targets == ["all"]:
            log("all", f"{it['label'].split(' (')[0]}: every recipe", data.get("from"))
        it.update(done=True, applied_to=targets or "skipped", at=time.strftime("%Y-%m-%d %H:%M"), undo=undo)
        _save_proposals(edit, data)
        return it
    old = it.get("replaces") if it["kind"] == "rule" else None
    for t in targets:
        if old and t == "all":   # the new rule goes to every video: the old one comes out of every layer
            gone = [x for x in ["all"] + ids() if has_rule(x, old)]
            for x in gone:
                if x == "all":
                    _shared_rule_line(old, add=False)
                else:
                    _rule_lines(x, old, add=False)
                    log(x, f"removed the rule (replaced for every video): {old}", data.get("from"))
            add_rule("all", it["rule"], data.get("from"))
            undo.append({"t": "all", "replaced_in": gone})
            continue
        if old:   # one recipe: the old rule comes out of it; a shared one stays for the others (the recipe's wins)
            had = has_rule(t, old)
            undo.append({"t": t, "i": len(_rows(t))})
            if had:
                _rule_lines(t, old, add=False)
            _rule_lines(t, it["rule"], add=True)
            log(t, f"rule: {it['rule']} (replaces: {old})", data.get("from"),
                undo={"kind": "rule_swap", "rule": it["rule"], "old": old, "had_old": had})
            continue
        if t == "all" and it["kind"] == "style":
            k, f = it["key"], it["field"]
            sh = shared_style()
            had = k in sh if f is None else f in (sh.get(k) or {})
            old = (sh.get(k) if f is None else (sh.get(k) or {}).get(f)) if had else None
            own = {}
            for rid in ids():
                o = get(rid).get("overrides") or {}
                if f is None and k in o or f is not None and f in (o.get(k) or {}):
                    own[rid] = copy.deepcopy(o[k] if f is None else o[k][f])
            undo.append({"t": "all", "had": had, "old": copy.deepcopy(old), "own": own})
        elif t == "all":
            undo.append({"t": "all"})
        else:
            undo.append({"t": t, "i": len(_rows(t))})
        if it["kind"] == "style":
            set_value(t, it["key"], it["field"], it["new"], data.get("from"), it["label"])
        else:
            add_rule(t, it["rule"], data.get("from"))
    it.update(done=True, applied_to=targets or "skipped", at=time.strftime("%Y-%m-%d %H:%M"), undo=undo)
    _save_proposals(edit, data)
    return it


def undecide(edit, n):
    """Take a placed (or skipped) change back: what it changed goes back as it was, and it waits in Learn again.
    Refused when something changed the same look or rule since (undo that first), or for a change placed before
    Undo existed."""
    data = proposals(edit)
    it = next((x for x in data["items"] if x["n"] == int(n)), None)
    if not it or not it.get("done"):
        raise ValueError("That change isn't placed")
    if "undo" not in it and it.get("applied_to") != "skipped":
        raise ValueError("That change was placed before Undo existed: change it on the Recipes page instead")
    k, f = it.get("key"), it.get("field")
    for u in it.get("undo") or []:   # check every place first, so nothing is half undone
        if u["t"] != "all":
            rows = _rows(u["t"])
            if 0 <= u["i"] < len(rows) and not rows[u["i"]].get("reverted") and _newer(rows, u["i"]):
                raise ValueError(f"{get(u['t'])['name']} changed it again since: undo that first")
        elif it["kind"] == "style":
            sh = shared_style()
            now = sh.get(k) if f is None else (sh.get(k) or {}).get(f)
            if now != it["new"]:
                raise ValueError("Your shared style changed it again since: undo that first")
    for u in it.get("undo") or []:
        if u["t"] != "all":
            rows = _rows(u["t"])
            if 0 <= u["i"] < len(rows) and rows[u["i"]].get("undo") and not rows[u["i"]].get("reverted"):
                revert(u["t"], u["i"])
        elif it["kind"] == "style":
            sh = shared_style()
            if f is None:
                if u["had"]:
                    sh[k] = u["old"]
                else:
                    sh.pop(k, None)
            elif u["had"]:
                sh.setdefault(k, {})[f] = u["old"]
            else:
                (sh.get(k) or {}).pop(f, None)
            _write(home() / "capcut-style.json", sh)
            for rid, v in u["own"].items():
                r = get(rid)
                if r:
                    _put_override(r, k, f, v)
                    _write(folder() / f"{rid}.json", r)
            log("all", f"reverted: {it['label']}")
        else:
            p = home() / "taste.md"
            if p.exists():
                lines = [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip() != f"- {it['rule']}"]
                p.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
            for x in u.get("replaced_in") or []:   # the rule it replaced goes back where it was
                if x == "all":
                    _shared_rule_line(it["replaces"], add=True)
                elif get(x):
                    _rule_lines(x, it["replaces"], add=True)
                    log(x, f"put back the rule: {it['replaces']}")
            log("all", f"reverted: rule: {it['rule']}")
    for x in ("done", "applied_to", "at", "undo"):
        it.pop(x, None)
    _save_proposals(edit, data)
    return it


def open_count(edit):
    return sum(1 for x in proposals(edit)["items"] if not x.get("done"))


# ---------------------------------------------------------------- demo and CLI

def demo():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        os.environ["CCA_HOME"] = t
        _write(Path(t) / "capcut-style.json", {"popup": {"color": "#f4c70f"}, "popup_tall": {"y": 0.553}, "card_hold": 1.5})
        (Path(t) / "taste.md").write_text("# taste\n- shared rule\n", encoding="utf-8")
        # a recipe file from the first version (a full copy) becomes overrides, and nothing looks different
        _write(folder() / "talking-head.json", {**DEFAULTS[0], "style": {"popup": {"color": "#f4c70f"},
                                                                       "popup_tall": {"y": 0.553}, "card_hold": 1.5}})
        assert "layered talking-head" in seed() and get("talking-head")["overrides"] == {}
        assert style("talking-head") == style("vo-vlog-tall") == shared_style()
        # a new recipe (made later, e.g. from a creator) gets the shared layer with nothing copied
        _write(folder() / "creator-x.json", {"id": "creator-x", "name": "Like @x", "aspect": "9:16", "overrides": {"card_hold": 3}})
        assert style("creator-x")["popup"]["color"] == "#f4c70f" and style("creator-x")["card_hold"] == 3
        # learn proposes; nothing changes until the user decides
        ed = Path(t) / "edit"
        before = style("talking-head")
        after = merge(before, {"popup_tall": {"y": 0.4}, "headline": {"color": "#ffffff"}})
        items = propose_style(ed, "talking-head", "Take - AI edit", before, after)
        assert sorted(x["label"] for x in items) == ["Headline colour: #ffffff", "Pop-up (9:16) height on screen: 70% from the bottom, lower (was 78%)"], items
        assert label_of("volumes", "main_under_voiceover", 0.0, 1.0) == "Volume of footage under a voiceover: 100% (was muted)"
        assert label_of("card_hold", None, 1.53, 4.0) == "Cards stay up: 4 s (was 1.53 s)"
        assert style("talking-head")["popup_tall"]["y"] == 0.553, "not saved before the user says so"
        y = next(x for x in items if x["key"] == "popup_tall")
        hl = next(x for x in items if x["key"] == "headline")
        decide(ed, y["n"], ["talking-head", "vo-vlog-tall"])            # two recipes
        assert style("talking-head")["popup_tall"]["y"] == style("vo-vlog-tall")["popup_tall"]["y"] == 0.4
        assert style("free-form")["popup_tall"]["y"] == 0.553 and style("creator-x")["popup_tall"]["y"] == 0.553
        decide(ed, hl["n"], ["all"])                                    # every video, new recipes too
        assert all(style(i)["headline"]["color"] == "#ffffff" for i in ids())
        # every video wins over a recipe that had its own value for it
        set_value("free-form", "card_hold", None, 9)
        set_value("all", "card_hold", None, 2.0)
        assert style("free-form")["card_hold"] == 2.0 and "card_hold" not in get("free-form")["overrides"]
        assert style("creator-x")["card_hold"] == 2.0
        # a rule: skipped, then one for every video
        r1 = propose_rule(ed, "Keep the hook under 3 s")
        decide(ed, r1, [])
        assert undecide(ed, r1)["n"] == r1 and open_count(ed) == 1   # a skip comes back
        decide(ed, r1, [])
        r2 = propose_rule(ed, "No emoji anywhere")
        decide(ed, r2, ["all"])
        assert "No emoji anywhere" in (Path(t) / "taste.md").read_text(encoding="utf-8")
        assert [p.name for p in taste_paths("talking-head")] == ["taste.md"]
        add_rule("talking-head", "Headline is a promise")
        assert [p.name for p in taste_paths("talking-head")] == ["taste.md", "talking-head.taste.md"]
        assert open_count(ed) == 0
        try:
            decide(ed, r2, ["all"])
            raise AssertionError("decided twice")
        except ValueError:
            pass
        assert any("No emoji" in h["change"] for h in history("all"))
        # Undo for Apply: every video (shared layer and the recipes it cleared), a recipe, a rule
        set_value("talking-head", "card_hold", None, 7.0)
        n3 = max(x["n"] for x in proposals(ed)["items"]) + 1
        data = proposals(ed); data["items"].append({"n": n3, "kind": "style", "key": "card_hold", "field": None, "new": 2.5,
                                                    "label": "Cards stay up: 2.5 s"}); _save_proposals(ed, data)
        decide(ed, n3, ["all"])
        assert shared_style()["card_hold"] == 2.5 and "card_hold" not in get("talking-head")["overrides"]
        undecide(ed, n3)
        assert shared_style()["card_hold"] == 2.0 and get("talking-head")["overrides"]["card_hold"] == 7.0 and open_count(ed) == 1
        decide(ed, n3, ["vo-vlog-tall"])
        assert style("vo-vlog-tall")["card_hold"] == 2.5
        set_value("vo-vlog-tall", "card_hold", None, 9.0)
        try:
            undecide(ed, n3)
            raise AssertionError("undid under a newer change")
        except ValueError:
            pass
        revert("vo-vlog-tall", [h for h in history("vo-vlog-tall") if h["can_revert"]][-1]["i"])   # the 9 s change
        undecide(ed, n3)
        assert style("vo-vlog-tall")["card_hold"] == 2.0 and "card_hold" not in get("vo-vlog-tall")["overrides"]
        undecide(ed, r2)
        assert "No emoji anywhere" not in (Path(t) / "taste.md").read_text(encoding="utf-8")
        decide(ed, r2, ["all"]); decide(ed, n3, [])
        # the Recipes page: a learned look reverts, a look and a rule come out and go back in
        hy = next(h for h in history("talking-head") if h["can_revert"] and "Pop-up" in h["change"])
        revert("talking-head", hy["i"])
        assert style("talking-head")["popup_tall"]["y"] == 0.553 and not next(h for h in history("talking-head") if h["i"] == hy["i"])["can_revert"]
        set_value("talking-head", "card_hold", None, 3.0)
        d = remove_look("talking-head", "card_hold")
        assert style("talking-head")["card_hold"] == 2.0 and not any(x["key"] == "card_hold" for x in d["looks"])
        revert("talking-head", next(h for h in history("talking-head") if h["can_revert"] and "removed its own" in h["change"])["i"])
        assert style("talking-head")["card_hold"] == 3.0
        remove_rule("talking-head", "Headline is a promise")
        assert "Headline is a promise" not in detail("talking-head")["rules"]
        revert("talking-head", history("talking-head")[-1]["i"])
        assert "Headline is a promise" in detail("talking-head")["rules"]
        assert plain("Card hold: 1.53 -> 2.4") == "Cards stay up: 2.4 s (was 1.53 s)"
        assert plain("started from the house style and taste rules") == "started from the shared style and taste rules"
        assert plain("Volume voiceover: 1.17 (was 1.0)") == "Volume of voiceover: 117% (was 100%)"
        assert plain("Captions (16:9) only where no card is up: off (was on)") == "Captions (16:9) while a card is up: shown (was hidden)"
        assert plain("animation entrance sound: capcut-pop") == "animation entrance sound: CapCut pop"
        assert plain("Captions (16:9) size: 58% (was 100%)") == "Captions (16:9) scale: 58% (was 100%)"
        assert label_of("captions_wide", "gaps", None, False) == "Captions (16:9) while a card is up: shown"
        # a newer change to the same look blocks reverting the older one
        set_value("talking-head", "card_hold", None, 4.0)
        set_value("talking-head", "card_hold", None, 5.0)
        hs = [h for h in history("talking-head") if "Cards stay up" in h["change"] or "card_hold" in h["change"]]
        assert hs[-2]["why"] == "newer" and not hs[-2]["can_revert"] and hs[-1]["can_revert"], hs[-2:]
        try:
            revert("talking-head", hs[-2]["i"])
            raise AssertionError("reverted under a newer change")
        except ValueError:
            pass
        d = detail("talking-head")
        assert all(x["group"] and x["item"] for x in d["looks"])
        assert plain("Captions (16:9) height on screen: -0.475, higher (was -0.652)") == \
            "Captions (16:9) height on screen: 26% from the bottom, higher (was 17%)"
        # a part the user took out: its tick, never a rule. One recipe, then every recipe, and both undo
        n = propose_tick(ed, "music", False, "you removed the music")
        assert propose_tick(ed, "music", False, "you removed the music") == n, "an unanswered one is replaced"
        assert sum(1 for x in proposals(ed)["items"] if x["kind"] == "tick" and not x.get("done")) == 1
        decide(ed, n, ["talking-head"])
        assert "music" not in get("talking-head")["add"] and "music" in get("vo-vlog-tall")["add"]
        assert get("talking-head")["add"] == ["cut", "popups", "broll", "motion"], "page order kept"
        undecide(ed, n)
        assert get("talking-head")["add"] == ["cut", "popups", "broll", "motion", "music"]
        decide(ed, n, ["all"])
        assert not any("music" in get(r).get("add", []) for r in ids())
        undecide(ed, n)
        assert "music" in get("vo-vlog-wide")["add"] and "music" not in get("free-form")["add"], "each back as it was"
        # a rule that contradicts an old one replaces it, in the layer it goes to; undo puts the old one back
        _shared_rule_line("Background music on", add=True)
        _rule_lines("vo-vlog-wide", "Background music on", add=True)
        r = propose_rule(ed, "No background music under talking heads", replaces="- Background music on")
        assert proposals(ed)["items"][-1]["label"].startswith("Replace the rule “Background music on”")
        decide(ed, r, ["talking-head"])
        assert "No background music under talking heads" in detail("talking-head")["rules"]
        assert has_rule("all", "Background music on"), "a shared rule stays for the other recipes"
        undecide(ed, r)
        assert "No background music under talking heads" not in detail("talking-head")["rules"]
        decide(ed, r, ["all"])
        assert not has_rule("all", "Background music on") and not has_rule("vo-vlog-wide", "Background music on")
        assert has_rule("all", "No background music under talking heads")
        undecide(ed, r)
        assert has_rule("all", "Background music on") and has_rule("vo-vlog-wide", "Background music on")
        assert not has_rule("all", "No background music under talking heads")
        assert _same({"kind": "tick", "part": "music"}, {"kind": "tick", "part": "music"})
        assert not _same({"kind": "tick", "part": "music"}, {"kind": "rule_drop", "rule": "x"})
        assert _same({"kind": "rule_swap", "rule": "new", "old": "old"}, {"kind": "rule_add", "rule": "old"})
    print("recipes demo ok")
    return 0


def main(argv):
    if argv[:1] == ["demo"]:
        return demo()
    if argv[:1] == ["list"]:
        for r in all_recipes():
            print(f"{r['id']:<14} {r['name']:<22} overrides: {', '.join(r.get('overrides', {})) or 'none'}")
        return 0
    if argv[:1] == ["show"] and len(argv) == 2:
        print(json.dumps({**get(argv[1]), "style": style(argv[1])}, indent=1, ensure_ascii=False))
        return 0
    if argv[:1] == ["taste"] and len(argv) == 2:
        for p in taste_paths(argv[1]):
            print(p)
        return 0
    if argv[:1] == ["propose"] and len(argv) >= 4 and argv[2] == "rule":
        rest = argv[3:]
        rid = rest.pop(rest.index("--recipe") + 1) if "--recipe" in rest else None
        old = rest.pop(rest.index("--replaces") + 1) if "--replaces" in rest else None
        rest = [x for x in rest if x not in ("--recipe", "--replaces")]
        print("proposal", propose_rule(argv[1], " ".join(rest), rid, replaces=old))
        return 0
    if argv[:1] == ["proposals"] and len(argv) == 2:
        for x in proposals(argv[1])["items"]:
            print(f"{x['n']:>3} {'done' if x.get('done') else 'open':<5} {x['label']}")
        return 0
    if argv[:1] == ["decide"] and len(argv) >= 4:
        targets = [] if argv[3:] == ["skip"] else argv[3:]
        it = decide(argv[1], argv[2], targets)
        print(f"{it['label']} -> {it['applied_to']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
