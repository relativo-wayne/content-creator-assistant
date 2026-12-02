#!/usr/bin/env python3
"""Recipes and what the app learns: two layers, read on every edit. Stdlib only.

    py recipes.py list                         the recipes
    py recipes.py show <id>                    a recipe with its style as an edit sees it (shared + its own)
    py recipes.py taste <id>                   the taste rules an edit of this recipe reads (shared, then its own)
    py recipes.py propose <edit_dir> rule "<rule>" [--recipe <id>]   a taste rule learned from a retouch, for the
                                               user to place (every video, some recipes, or skip) on the job page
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

Learning never saves by itself. capcut.py learn (style) and `propose` (taste rules) write proposals to
<edit_dir>/learn.json; the job page shows each with a choice: every video (the shared layer, and the same key is
taken out of every recipe's overrides so all of them really get it), chosen recipes (their overrides), or skip.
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
SKIP_KEYS = ("learned_from",)
ROLE_NAMES = {"headline": "Headline", "popup": "Pop-up", "label": "Price label", "cta": "CTA", "captions": "Captions",
              "motion": "Animation", "volumes": "Volume of", "fit": "Text fit", "card_hold": "Cards stay up",
              "overlay_sound": "Pop-up sound", "cta_sound": "CTA sound"}
FIELD_NAMES = {"y": "height on screen", "scale": "size", "size": "font size", "color": "colour", "outline": "outline",
               "outline_width": "outline thickness", "bold": "bold", "italic": "italic", "box": "box behind the text",
               "lowercase": "lowercase", "punctuation": "punctuation", "gaps": "hidden while a card is up",
               "main_under_voiceover": "footage under a voiceover", "voiceover": "voiceover", "sfx": "sound effects",
               "x": "left-right place", "volume": "volume"}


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


def _log(path, change, learned_from=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"at": time.strftime("%Y-%m-%d %H:%M"), "change": change}
    if learned_from:
        row["from"] = learned_from
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def log(rid, change, learned_from=None):
    _log(folder() / f"{rid}.log.jsonl" if rid != "all" else home() / "shared.log.jsonl", change, learned_from)


def history(rid, n=50):
    p = folder() / f"{rid}.log.jsonl" if rid != "all" else home() / "shared.log.jsonl"
    try:
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()[-n:]]
    except (OSError, ValueError):
        return []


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
    put(r.setdefault("overrides", {}))
    _write(folder() / f"{target}.json", r)
    log(target, what, learned_from)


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
    log(target, f"rule: {rule.strip()}", learned_from)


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
    looks = []
    for k, v in sorted((r.get("overrides") or {}).items()):
        if isinstance(v, dict) and k not in ATOMIC:
            looks += [label_of(k, f, None, x) for f, x in sorted(v.items())]
        else:
            looks.append(label_of(k, None, None, v))
    tp = folder() / f"{rid}.taste.md"
    rules = [ln[2:].strip() for ln in (tp.read_text(encoding="utf-8").splitlines() if tp.exists() else []) if ln.startswith("- ")]
    kind = "built-in" if rid in BUILT_IN else "creator" if r.get("creator") else "edit" if r.get("made_from") else "custom"
    return {**{k: r.get(k) for k in ("id", "name", "description", "aspect", "media", "voiceover", "add", "motion_style",
                                     "creator", "made_from")},
            "kind": kind, "looks": looks, "rules": rules, "history": history(rid, 30)[::-1]}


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
            return "on" if v else "off"
        if isinstance(v, dict):
            return v.get("title") or v.get("name") or "set"
        if isinstance(v, (int, float)):
            if loud:
                return "muted" if v == 0 else f"{round(v * 100)}%"
            if field == "scale":
                return f"{round(v * 100)}%"
            n = f"{round(v, 2):g}"
            return f"{n} s" if base == "card_hold" else n
        return str(v)
    what = f"{role}{shape}" if field is None else f"{role}{shape} {FIELD_NAMES.get(field, field)}"
    now = show(new)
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


def propose_rule(edit, rule, recipe=None, learned_from=None):
    data = proposals(edit)
    recipe = recipe or data.get("recipe")
    n = max([x["n"] for x in data["items"]] + [0]) + 1
    data["items"].append({"n": n, "kind": "rule", "rule": rule.strip(), "label": f"New rule: {rule.strip()}",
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
    for t in targets:
        if it["kind"] == "style":
            set_value(t, it["key"], it["field"], it["new"], data.get("from"), it["label"])
        else:
            add_rule(t, it["rule"], data.get("from"))
    it.update(done=True, applied_to=targets or "skipped", at=time.strftime("%Y-%m-%d %H:%M"))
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
        assert sorted(x["label"] for x in items) == ["Headline colour: #ffffff", "Pop-up (9:16) height on screen: 0.4, lower (was 0.55)"], items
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
        rest = [x for x in rest if x != "--recipe"]
        print("proposal", propose_rule(argv[1], " ".join(rest), rid))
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
