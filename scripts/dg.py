#!/usr/bin/env python3
"""dg.py: a small helper for working with this vault's discourse graph from a terminal or an agent.

It writes the same files the Discourse Graph plugin reads, so anything made here shows up in
Obsidian: node files in Nodes/, relations in relations.json, canvases in Canvas/.

Commands
  types                                   node types, relation types, and which triples are allowed
  list [--type QUE]                       nodes in the vault, with their ids
  new TYPE "content" [options]            make a node file from the type's template
  promote FILE LINE [--drafted-by NAME]   turn a #xxx-candidate bullet into a node (the bullet becomes a link)
  relate SOURCE LABEL TARGET [--accept]   add a relation; it waits for a person to accept it unless --accept
  canvas NAME [--node TITLE ...] [--all]  draw a discourse canvas from nodes and their accepted relations;
                                          on an existing canvas, only add what's missing (--replace redraws)
  check                                   validate nodes, relations, canvases and plugin settings
  strip-credentials                       remove sync credentials from the plugin settings before sharing

Only the standard library is used. Set DG_VAULT to run against another vault.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import secrets
import string
import sys
import time
import uuid
from pathlib import Path

VAULT = Path(os.environ.get("DG_VAULT") or Path(__file__).resolve().parent.parent)
SETTINGS_PATH = VAULT / ".obsidian/plugins/discourse-graphs/data.json"
RELATIONS_PATH = VAULT / "relations.json"
CANVAS_TEMPLATE = Path(__file__).resolve().parent / "canvas_template.json"
CREDENTIAL_KEYS = ("spacePassword", "accountLocalId", "username")
TLDATA_START = "!!!_START_OF_TLDRAW_DG_DATA__DO_NOT_CHANGE_THIS_PHRASE_!!!"
TLDATA_END = "!!!_END_OF_TLDRAW_DG_DATA__DO_NOT_CHANGE_THIS_PHRASE_!!!"
PLUGIN_VERSION = "1.9.0"
TLDRAW_VERSION = "3.14.2"
# Row on the canvas for each type, top to bottom.
CANVAS_ROWS = {"QUE": 0, "HYP": 1, "CLM": 1, "EVD": 2, "RES": 2, "@": 3, "EXP": 3, "ISS": 3}


class DGError(Exception):
    pass


def set_vault(path) -> None:
    """Point the module at another vault (used by the tests)."""
    global VAULT, SETTINGS_PATH, RELATIONS_PATH
    VAULT = Path(path)
    SETTINGS_PATH = VAULT / ".obsidian/plugins/discourse-graphs/data.json"
    RELATIONS_PATH = VAULT / "relations.json"


# ---------- ids ----------

def uuid7() -> str:
    """A uuidv7 string, the id format the plugin uses for nodeInstanceId and relations."""
    ms = time.time_ns() // 1_000_000
    rand = int.from_bytes(secrets.token_bytes(10), "big")
    value = (ms & ((1 << 48) - 1)) << 80
    value |= 0x7 << 76
    value |= ((rand >> 62) & 0xFFF) << 64
    value |= 0b10 << 62
    value |= rand & ((1 << 62) - 1)
    return str(uuid.UUID(int=value))


def nanoid(n: int = 21) -> str:
    alphabet = string.ascii_letters + string.digits + "_-"
    return "".join(secrets.choice(alphabet) for _ in range(n))


# ---------- settings ----------

def load_settings() -> dict:
    if not SETTINGS_PATH.exists():
        raise DGError(f"No plugin settings at {SETTINGS_PATH}")
    return json.loads(SETTINGS_PATH.read_text())


def type_prefix(node_type: dict) -> str:
    """'QUE - {content}' -> 'QUE'; '@{content}' -> '@'."""
    return node_type["format"].split("{content}")[0].strip().rstrip("-").strip() or node_type["name"]


def find_type(settings: dict, key: str) -> dict:
    k = key.strip().lower()
    for t in settings["nodeTypes"]:
        tag = (t.get("tag") or "").lower()
        if k in (t["name"].lower(), type_prefix(t).lower(), t["id"].lower(), tag, tag.removesuffix("-candidate")):
            return t
    names = ", ".join(f"{type_prefix(t)} ({t['name']})" for t in settings["nodeTypes"])
    raise DGError(f"Unknown node type '{key}'. Known: {names}")


def type_by_id(settings: dict, type_id: str) -> dict | None:
    return next((t for t in settings["nodeTypes"] if t["id"] == type_id), None)


def find_relation_type(settings: dict, label: str) -> tuple[dict, bool]:
    """Returns (relation type, reversed). A complement label ('is supported by') reverses direction."""
    k = label.strip().lower()
    for r in settings["relationTypes"]:
        if k == r["label"].lower():
            return r, False
        if k == r["complement"].lower():
            return r, True
    labels = ", ".join(f"{r['label']} / {r['complement']}" for r in settings["relationTypes"])
    raise DGError(f"Unknown relation '{label}'. Known (forward / reverse): {labels}. "
                  "See which node types each connects: python3 scripts/dg.py types")


def allowed(settings: dict, src_type: str, rel_type: str, dst_type: str) -> bool:
    return any(
        d["sourceId"] == src_type and d["relationshipTypeId"] == rel_type and d["destinationId"] == dst_type
        for d in settings["discourseRelations"]
    )


# ---------- frontmatter ----------

FM_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.S)


def split_frontmatter(text: str) -> tuple[dict, str, str]:
    """Returns (fields, raw frontmatter block, body). Parses the simple YAML this vault uses."""
    m = FM_RE.match(text)
    if not m:
        return {}, "", text
    fields: dict = {}
    key = None
    for line in m.group(1).splitlines():
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and key:
            fields.setdefault(key, [])
            if isinstance(fields[key], list):
                fields[key].append(_unquote(item.group(1)))
            continue
        kv = re.match(r"^([A-Za-z0-9_\-]+):\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            fields[key] = _unquote(kv.group(2)) if kv.group(2) else []
    return fields, m.group(0), text[m.end():]


def _unquote(v: str):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        try:
            return json.loads(v)
        except json.JSONDecodeError:
            return v[1:-1]
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1]
    return v


def render_frontmatter(fields: dict) -> str:
    out = ["---"]
    for k, v in fields.items():
        if isinstance(v, list):
            if not v:
                out.append(f"{k}: []")
            else:
                out.append(f"{k}:")
                out += [f"  - {json.dumps(x, ensure_ascii=False)}" for x in v]
        elif v is None or v == "":
            out.append(f"{k}:")
        else:
            out.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    out.append("---")
    return "\n".join(out) + "\n"


def set_frontmatter_field(path: Path, key: str, value) -> None:
    text = path.read_text()
    fields, block, body = split_frontmatter(text)
    fields[key] = value
    path.write_text(render_frontmatter(fields) + (body if block else body.lstrip("\n")))


# ---------- nodes ----------

def safe_filename(title: str) -> str:
    """A filename Obsidian, the plugin, Windows and git all accept. Links resolve by this stem."""
    s = title.replace(":", " -").replace("/", "-").replace("\\", "-")
    s = re.sub(r'[#^\[\]|*"<>?]', "", s)
    s = re.sub(r"\s+", " ", s).strip().rstrip(".")
    return s[:180]


def nodes_dir(settings: dict) -> Path:
    return VAULT / (settings.get("nodesFolderPath") or "")


def iter_markdown():
    for p in sorted(VAULT.rglob("*.md")):
        rel = p.relative_to(VAULT)
        if any(part.startswith(".") for part in rel.parts) or rel.parts[0] in ("templates", "scripts"):
            continue
        yield p


def all_nodes(settings: dict) -> list[dict]:
    known = {t["id"] for t in settings["nodeTypes"]}
    nodes = []
    for p in iter_markdown():
        fields, _, _ = split_frontmatter(p.read_text())
        tid = fields.get("nodeTypeId")
        if isinstance(tid, str) and tid in known:
            nodes.append({"path": p, "title": p.stem, "fields": fields, "type": type_by_id(settings, tid)})
    return nodes


def find_node(settings: dict, ref: str) -> dict:
    ref = ref.strip()
    if ref.startswith("[[") and ref.endswith("]]"):
        ref = ref[2:-2].split("|")[0]
    ref = ref[:-3] if ref.endswith(".md") else ref
    nodes = all_nodes(settings)
    # A title may contain '/', so try it whole before reading it as a path.
    for cand in dict.fromkeys((ref, safe_filename(ref), Path(ref).name)):
        hits = [n for n in nodes if n["title"] == cand or cand in (n["fields"].get("aliases") or [])]
        if hits:
            return hits[0]
    raise DGError(f"No node titled '{ref}'. Try: python scripts/dg.py list")


def ensure_instance_id(node: dict) -> str:
    nid = node["fields"].get("nodeInstanceId")
    if isinstance(nid, str) and nid:
        return nid
    nid = uuid7()
    set_frontmatter_field(node["path"], "nodeInstanceId", nid)
    node["fields"]["nodeInstanceId"] = nid
    return nid


def template_body(node_type: dict) -> str:
    name = node_type.get("template")
    if not name:
        return ""
    path = VAULT / "templates" / f"{name}.md"
    if not path.exists():
        return ""
    _, _, body = split_frontmatter(path.read_text())
    return body


def new_node(settings: dict, type_key: str, content: str, *, drafted_by: str = "claude",
             body: str | None = None, extra: dict | None = None) -> Path:
    t = find_type(settings, type_key)
    content = content.strip()
    title = t["format"].replace("{content}", content)
    fname = safe_filename(title)
    folder = VAULT / (t.get("folderPath") or settings.get("nodesFolderPath") or "")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{fname}.md"
    if path.exists():
        raise DGError(f"Already exists: {path.relative_to(VAULT)}")
    fields = {"nodeTypeId": t["id"], "nodeInstanceId": uuid7()}
    if fname != title:
        fields["aliases"] = [title]
    fields["drafted_by"] = drafted_by
    fields["reviewed_by"] = ""
    fields["created"] = dt.date.today().isoformat()
    for k, v in (extra or {}).items():
        fields[k] = v
    text = body if body is not None else template_body(t).replace("{{content}}", content)
    path.write_text(render_frontmatter(fields) + text.lstrip("\n"))
    return path


CANDIDATE_RE = re.compile(r"#([a-z]+)-candidate\b")


def promote(settings: dict, file: str, line_no: int, drafted_by: str = "claude") -> Path:
    path = (VAULT / file) if not Path(file).is_absolute() else Path(file)
    lines = path.read_text().splitlines(keepends=True)
    if not 1 <= line_no <= len(lines):
        raise DGError(f"{file} has {len(lines)} lines")
    line = lines[line_no - 1]
    m = CANDIDATE_RE.search(line)
    if not m:
        raise DGError(f"Line {line_no} has no #xxx-candidate tag: {line.strip()}")
    t = find_type(settings, m.group(1) + "-candidate")
    indent, bullet_text = re.match(r"^(\s*(?:[-*]\s+)?)(.*)$", line.rstrip("\n")).groups()
    content = CANDIDATE_RE.sub("", bullet_text)
    content = re.sub(r"#\S+", "", content).strip(" .")
    node_path = new_node(settings, t["name"], content, drafted_by=drafted_by,
                         extra={"promoted_from": f"[[{path.stem}]]"})
    lines[line_no - 1] = f"{indent}[[{node_path.stem}]]\n"
    path.write_text("".join(lines))
    return node_path


# ---------- relations ----------

def load_relations() -> dict:
    if not RELATIONS_PATH.exists():
        return {"version": 1, "lastModified": 0, "relations": {}}
    return json.loads(RELATIONS_PATH.read_text())


def save_relations(data: dict) -> None:
    data["lastModified"] = int(time.time() * 1000)
    RELATIONS_PATH.write_text(json.dumps(data, indent=2) + "\n")


def relate(settings: dict, src_ref: str, label: str, dst_ref: str, accept: bool = False) -> tuple[str, str]:
    """Adds a relation. Returns (relation id, 'added' | 'exists' | 'accepted')."""
    rtype, reverse = find_relation_type(settings, label)
    src, dst = find_node(settings, src_ref), find_node(settings, dst_ref)
    if reverse:
        src, dst = dst, src
    if not allowed(settings, src["type"]["id"], rtype["id"], dst["type"]["id"]):
        ok = [
            f"{type_prefix(type_by_id(settings, d['sourceId']))} {rtype['label']} {type_prefix(type_by_id(settings, d['destinationId']))}"
            for d in settings["discourseRelations"] if d["relationshipTypeId"] == rtype["id"]
        ]
        raise DGError(
            f"The schema doesn't allow {type_prefix(src['type'])} {rtype['label']} {type_prefix(dst['type'])}. "
            f"Allowed for '{rtype['label']}': {', '.join(ok) or 'none'}"
        )
    s_id, d_id = ensure_instance_id(src), ensure_instance_id(dst)
    data = load_relations()
    for rid, r in data["relations"].items():
        if r["type"] == rtype["id"] and r["source"] == s_id and r["destination"] == d_id:
            if accept and r.get("tentative") is False:
                r.pop("tentative")
                save_relations(data)
                return rid, "accepted"
            return rid, "exists"
    rid = uuid7()
    rel = {"id": rid, "type": rtype["id"], "source": s_id, "destination": d_id,
           "created": int(time.time() * 1000)}
    if not accept:
        rel["tentative"] = False  # the plugin's flag for "not yet accepted"
    data["relations"][rid] = rel
    save_relations(data)
    return rid, "added"


# ---------- canvas ----------

DIGITS62 = string.digits + string.ascii_uppercase + string.ascii_lowercase  # tldraw's index alphabet, in ASCII order


def _index_key(i: int) -> str:
    """The i-th of a run of increasing tldraw (fractional-index) keys: a1..az, then b00, b01, ..."""
    if i < 61:
        return "a" + DIGITS62[i + 1]
    i -= 61
    return "b" + DIGITS62[i // 62] + DIGITS62[i % 62]


def _index_after(top: str, i: int) -> str:
    """The i-th key above `top`. Appending digits keeps the order; a key may not end in 0."""
    return top + DIGITS62[31 + i // 61] + DIGITS62[1 + i % 61]


def _card_size(node: dict) -> tuple[int, int]:
    """The size the plugin gives a card on load (measured in plugin 1.9.0): 400 wide, a title that wraps at
    about 45 characters, and room for the key image when the type shows one and the node embeds one."""
    lines = max(1, math.ceil(len(node["title"]) / 45))
    h = 67 + 27 * (lines - 1)
    if node["type"].get("keyImage") and "![[" in node["path"].read_text():
        h += 265
    return 400, h


def _unique(nodes: list[dict]) -> list[dict]:
    seen, out = set(), []
    for n in nodes:
        if n["path"] not in seen:
            seen.add(n["path"])
            out.append(n)
    return out


def _card(n: dict, x: float, y: float, index: str) -> tuple[dict, str]:
    """A discourse-node shape and the blockref lines the plugin resolves it through."""
    w, h = _card_size(n)
    block = str(uuid.uuid4())
    rec = {
        "x": x, "y": y, "rotation": 0, "isLocked": False, "opacity": 1, "meta": {},
        "id": "shape:" + nanoid(), "type": "discourse-node",
        "props": {"w": w, "h": h, "src": f"asset:obsidian.blockref.{block}", "title": n["title"],
                  "nodeTypeId": n["type"]["id"], "size": "s", "fontFamily": "sans"},
        "parentId": "page:page", "index": index, "typeName": "shape",
    }
    return rec, f"[[{n['title']}]]\n^{block}\n"


def _arrow(rel: dict, rtype: dict, src: dict, dst: dict, index: str) -> list[dict]:
    """A discourse-relation shape bound to two card shapes, plus its two bindings."""
    x0, y0 = src["x"] + src["props"]["w"] / 2, src["y"] + src["props"]["h"] / 2
    x1, y1 = dst["x"] + dst["props"]["w"] / 2, dst["y"] + dst["props"]["h"] / 2
    sid = "shape:" + nanoid()
    out = [{
        "x": x0, "y": y0, "rotation": 0, "isLocked": False, "opacity": 1,
        "meta": {"relationInstanceId": rel["id"]},
        "id": sid, "type": "discourse-relation", "typeName": "shape",
        "parentId": "page:page", "index": index,
        "props": {"dash": "draw", "size": "s", "fill": "none", "color": rtype.get("color", "black"),
                  "labelColor": "black", "bend": 0, "start": {"x": 0, "y": 0}, "end": {"x": x1 - x0, "y": y1 - y0},
                  "arrowheadStart": "none", "arrowheadEnd": "arrow", "text": rtype["label"],
                  "labelPosition": 0.5, "font": "draw", "scale": 1, "kind": "arc", "elbowMidPoint": 0,
                  "relationTypeId": rtype["id"]},
    }]
    for terminal, target in (("start", src), ("end", dst)):
        out.append({
            "meta": {}, "id": "binding:" + nanoid(), "type": "discourse-relation",
            "fromId": sid, "toId": target["id"],
            "props": {"isPrecise": False, "isExact": False, "normalizedAnchor": {"x": 0.5, "y": 0.5},
                      "snap": "none", "terminal": terminal},
            "typeName": "binding",
        })
    return out


def _drawable(rels: dict, on_canvas: set, include_tentative: bool) -> list[dict]:
    return [r for r in rels.values() if r["source"] in on_canvas and r["destination"] in on_canvas
            and (include_tentative or r.get("tentative") is not False)]


def _layout(settings: dict, nodes: list[dict], rels: list[dict]) -> dict[str, tuple[float, float]]:
    """Rows by type (questions on top); within a row, cards sit under the neighbours already placed."""
    rows: dict[int, list[dict]] = {}
    for n in nodes:
        rows.setdefault(CANVAS_ROWS.get(type_prefix(n["type"]), 3), []).append(n)
    neighbours: dict[str, set] = {}
    for r in rels:
        neighbours.setdefault(r["source"], set()).add(r["destination"])
        neighbours.setdefault(r["destination"], set()).add(r["source"])
    type_order = [type_prefix(t) for t in settings["nodeTypes"]]
    centre: dict[str, float] = {}
    pos: dict[str, tuple[float, float]] = {}
    gap_x, gap_y, y = 48, 150, 0.0
    for row in sorted(rows):
        members = rows[row]

        def key(n):
            xs = [centre[o] for o in neighbours.get(n["fields"]["nodeInstanceId"], ()) if o in centre]
            return (sum(xs) / len(xs) if xs else 1e9, type_order.index(type_prefix(n["type"])), n["title"])

        members.sort(key=key)
        sizes = [_card_size(n) for n in members]
        x = -(sum(w for w, _ in sizes) + gap_x * (len(members) - 1)) / 2
        for n, (w, _) in zip(members, sizes):
            pos[n["fields"]["nodeInstanceId"]] = (x, y)
            centre[n["fields"]["nodeInstanceId"]] = x + w / 2
            x += w + gap_x
        y += max(h for _, h in sizes) + gap_y
    return pos


def canvas_path(settings: dict, name: str) -> Path:
    return VAULT / (settings.get("canvasFolderPath") or "Canvas") / f"{safe_filename(name)}.md"


def _write_canvas(path: Path, data: dict, tail: list[str], head: str | None = None, old_tail: str = "") -> None:
    head = head or "---\ntldr-dg: true\n---\n\n\n"
    body = "```json " + TLDATA_START + "\n" + json.dumps(data, indent="\t", ensure_ascii=False) + "\n" + TLDATA_END + "\n```\n"
    rest = old_tail.rstrip("\n") + "\n" if old_tail.strip() else ""
    if tail:
        rest += "\n" + "\n".join(tail)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(head + body + rest)


def make_canvas(settings: dict, name: str, refs: list[str] | None = None,
                include_tentative: bool = False) -> Path:
    """Draws a new canvas, replacing any file of that name. update_canvas keeps a person's layout."""
    tpl = json.loads(CANVAS_TEMPLATE.read_text())
    nodes = _unique(all_nodes(settings) if not refs else [find_node(settings, r) for r in refs])
    for n in nodes:
        ensure_instance_id(n)
    by_iid = {n["fields"]["nodeInstanceId"]: n for n in nodes}
    rels = _drawable(load_relations()["relations"], set(by_iid), include_tentative)
    rtypes = {r["id"]: r for r in settings["relationTypes"]}
    pos = _layout(settings, nodes, rels)

    records = [dict(r) for r in tpl["records"]]
    cards: dict[str, dict] = {}
    tail = []
    idx = 0
    for n in nodes:
        iid = n["fields"]["nodeInstanceId"]
        rec, lines = _card(n, *pos[iid], _index_key(idx))
        idx += 1
        records.append(rec)
        cards[iid] = rec
        tail.append(lines)
    if cards:  # open the canvas looking at the cards: screen = (page + camera) * zoom
        min_x = min(c["x"] for c in cards.values())
        max_x = max(c["x"] + c["props"]["w"] for c in cards.values())
        zoom = max(0.3, min(1.0, 1200 / (max_x - min_x + 80)))
        for r in records:
            if r["typeName"] == "camera":
                r.update(x=40 / zoom - min_x, y=40 / zoom, z=zoom)
    for r in rels:
        if r["type"] in rtypes:
            records += _arrow(r, rtypes[r["type"]], cards[r["source"]], cards[r["destination"]], _index_key(idx))
            idx += 1
    data = {"meta": {"uuid": str(uuid.uuid4()), "plugin-version": PLUGIN_VERSION, "tldraw-version": TLDRAW_VERSION},
            "raw": {"tldrawFileFormatVersion": 1, "schema": tpl["schema"], "records": records}}
    path = canvas_path(settings, name)
    _write_canvas(path, data, tail)
    return path


def update_canvas(settings: dict, name: str, refs: list[str] | None = None,
                  include_tentative: bool = False) -> tuple[Path, int, int]:
    """Adds to an existing canvas without moving anything on it: cards for the given nodes (or every
    node) that aren't on it yet, in a column to the right, then arrows for relations between cards
    on it that aren't drawn yet. Returns (path, cards added, arrows added)."""
    path = canvas_path(settings, name)
    if not path.exists():
        raise DGError(f"No canvas at {path.relative_to(VAULT)}")
    text = path.read_text()
    m = re.search(r"```json " + re.escape(TLDATA_START) + r"\n(.*?)\n" + re.escape(TLDATA_END) + r"\n```\n?", text, re.S)
    if not m:
        raise DGError(f"{path.name}: no tldraw data block")
    data = json.loads(m.group(1))
    records = data["raw"]["records"]
    shapes = [r for r in records if r.get("typeName") == "shape"]
    top = max((r["index"] for r in shapes), default="a0")
    cards: dict[str, dict] = {}
    for r in shapes:
        if r.get("type") == "discourse-node":
            try:
                n = find_node(settings, r["props"]["title"])
            except DGError:
                continue
            cards[ensure_instance_id(n)] = r

    wanted = _unique(all_nodes(settings) if not refs else [find_node(settings, x) for x in refs])
    new = [n for n in wanted if ensure_instance_id(n) not in cards]
    right = max((r["x"] + r.get("props", {}).get("w", 0) for r in shapes), default=0) + 160
    y = min((r["y"] for r in shapes), default=0)
    tail, i = [], 0
    for n in new:
        rec, lines = _card(n, right, y, _index_after(top, i))
        i += 1
        y += rec["props"]["h"] + 40
        records.append(rec)
        cards[n["fields"]["nodeInstanceId"]] = rec
        tail.append(lines)

    drawn = {r.get("meta", {}).get("relationInstanceId") for r in shapes if r.get("type") == "discourse-relation"}
    rtypes = {r["id"]: r for r in settings["relationTypes"]}
    arrows = 0
    for r in _drawable(load_relations()["relations"], set(cards), include_tentative):
        if r["id"] in drawn or r["type"] not in rtypes:
            continue
        records += _arrow(r, rtypes[r["type"]], cards[r["source"]], cards[r["destination"]], _index_after(top, i))
        i += 1
        arrows += 1
    if new or arrows:
        _write_canvas(path, data, tail, head=text[:m.start()], old_tail=text[m.end():])
    return path, len(new), arrows


def read_canvas(path: Path) -> tuple[dict, dict[str, str]]:
    text = path.read_text()
    m = re.search(r"```json " + re.escape(TLDATA_START) + r"\n(.*?)\n" + re.escape(TLDATA_END) + r"\n```", text, re.S)
    if not m:
        raise DGError(f"{path.name}: no tldraw data block")
    blocks = dict((bid, link) for link, bid in re.findall(r"\[\[([^\]]+)\]\]\s*\n\^([0-9a-f\-]+)", text[m.end():]))
    return json.loads(m.group(1)), blocks


def strip_local_paths(settings: dict) -> int:
    """Removes card image paths (app://..., this computer's absolute paths) the plugin caches in canvases."""
    n = 0
    for cp in sorted((VAULT / (settings.get("canvasFolderPath") or "Canvas")).glob("*.md")):
        text = cp.read_text()
        m = re.search(r"```json " + re.escape(TLDATA_START) + r"\n(.*?)\n" + re.escape(TLDATA_END), text, re.S)
        if not m:
            continue
        data = json.loads(m.group(1))
        hits = 0
        for r in data["raw"]["records"]:
            if str(r.get("props", {}).get("imageSrc", "")).startswith("app://"):
                r["props"].pop("imageSrc")
                hits += 1
        if hits:
            cp.write_text(text[:m.start(1)] + json.dumps(data, indent="\t", ensure_ascii=False) + text[m.end(1):])
            n += hits
    return n


# ---------- check ----------

def check(settings: dict) -> list[str]:
    errors, warnings = [], []
    for k in CREDENTIAL_KEYS:
        if settings.get(k):
            errors.append(f"settings: '{k}' is set in data.json. Run `python scripts/dg.py strip-credentials` before sharing.")
    nodes = all_nodes(settings)
    seen: dict[str, Path] = {}
    titles = {n["title"] for n in nodes}
    for n in nodes:
        prefix = n["type"]["format"].split("{content}")[0]
        if not n["title"].startswith(prefix):
            errors.append(f"{n['path'].relative_to(VAULT)}: title doesn't match format '{n['type']['format']}'")
        iid = n["fields"].get("nodeInstanceId")
        if not iid:
            warnings.append(f"{n['path'].relative_to(VAULT)}: no nodeInstanceId yet (added on first relate)")
        elif iid in seen:
            errors.append(f"{n['path'].relative_to(VAULT)}: duplicate nodeInstanceId with {seen[iid].relative_to(VAULT)}")
        else:
            seen[iid] = n["path"]
        body = n["path"].read_text()
        tp = type_prefix(n["type"])
        if tp == "EVD" and not re.search(r'^>\s*"', body, re.M):
            warnings.append(f"{n['path'].relative_to(VAULT)}: EVD has no verbatim quote line (> \"...\")")
        if tp == "RES" and "![[" not in body:
            warnings.append(f"{n['path'].relative_to(VAULT)}: RES embeds no figure or output")
    by_iid = {n["fields"].get("nodeInstanceId"): n for n in nodes}
    rtypes = {r["id"]: r for r in settings["relationTypes"]}
    rels = load_relations()["relations"]
    triples = set()
    for rid, r in rels.items():
        s, d = by_iid.get(r["source"]), by_iid.get(r["destination"])
        if not s or not d:
            errors.append(f"relations.json {rid}: endpoint not found in vault")
            continue
        if r["type"] not in rtypes:
            errors.append(f"relations.json {rid}: unknown relation type {r['type']}")
            continue
        if not allowed(settings, s["type"]["id"], r["type"], d["type"]["id"]):
            errors.append(f"relations.json {rid}: {s['title']} {rtypes[r['type']]['label']} {d['title']} isn't in the schema")
        t = (r["type"], r["source"], r["destination"])
        if t in triples:
            errors.append(f"relations.json {rid}: duplicate relation")
        triples.add(t)
    canvas_dir = VAULT / (settings.get("canvasFolderPath") or "Canvas")
    for cp in sorted(canvas_dir.glob("*.md")):
        try:
            data, blocks = read_canvas(cp)
        except (DGError, json.JSONDecodeError) as e:
            errors.append(f"{cp.relative_to(VAULT)}: {e}")
            continue
        recs = data["raw"]["records"]
        if any("imageSrc" in r.get("props", {}) and str(r["props"]["imageSrc"]).startswith("app://") for r in recs):
            warnings.append(f"{cp.relative_to(VAULT)}: holds this computer's file paths (card images). "
                            "Run `python scripts/dg.py strip-credentials` before sharing; the plugin restores them on open.")
        shape_ids = {r["id"] for r in recs if r.get("typeName") == "shape"}
        for r in recs:
            if r.get("type") == "discourse-node" and r.get("typeName") == "shape":
                bid = r["props"]["src"].split("obsidian.blockref.")[-1]
                link = blocks.get(bid)
                if not link:
                    errors.append(f"{cp.name}: card '{r['props']['title']}' has no ^{bid} block")
                elif link.split("|")[0] not in titles:
                    errors.append(f"{cp.name}: card links [[{link}]], which isn't a node file")
            if r.get("type") == "discourse-relation" and r.get("typeName") == "shape":
                rid = r.get("meta", {}).get("relationInstanceId")
                if rid and rid not in rels:
                    errors.append(f"{cp.name}: arrow points to relation {rid}, which isn't in relations.json")
            if r.get("typeName") == "binding" and (r["fromId"] not in shape_ids or r["toId"] not in shape_ids):
                errors.append(f"{cp.name}: binding {r['id']} points to a missing shape")
    return [f"ERROR {e}" for e in errors] + [f"warn  {w}" for w in warnings]


# ---------- cli ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="dg.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")
    sub.add_parser("types", help="node types, relation types, and which triples are allowed")
    p = sub.add_parser("list", help="nodes in the vault, with their ids")
    p.add_argument("--type", help="only this type, e.g. EVD or Evidence")
    p = sub.add_parser("new", help="make a node file from the type's template")
    p.add_argument("type", help="QUE, HYP, CLM, EVD, EXP, RES, SRC (or @), ISS")
    p.add_argument("content", help="the statement, without the PREFIX - part")
    p.add_argument("--drafted-by", default="claude")
    p.add_argument("--body-file", help="use this file's text as the body instead of the template")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="extra frontmatter field")
    p = sub.add_parser("promote", help="turn a #xxx-candidate line into a node; the line becomes a link")
    p.add_argument("file", help="note path relative to the vault, e.g. Inbox/notes.md")
    p.add_argument("line", type=int, help="line number, counting from 1 (grep -n shows it)")
    p.add_argument("--drafted-by", default="claude")
    p = sub.add_parser("relate", help="add a relation; tentative (not yet accepted) unless --accept")
    p.add_argument("source", help="node title, with or without [[ ]]")
    p.add_argument("label", help="e.g. supports, or a reverse label such as 'is supported by'")
    p.add_argument("target", help="node title")
    p.add_argument("--accept", action="store_true", help="record as accepted, or accept an existing tentative one")
    p = sub.add_parser("canvas", help="draw a canvas, or add what's missing to an existing one")
    p.add_argument("name")
    p.add_argument("--node", action="append", help="node title; repeat for more (default: every node)")
    p.add_argument("--all", action="store_true", help="every node")
    p.add_argument("--include-tentative", action="store_true",
                   help="also draw relations not yet accepted (all of them on the canvas, not just new ones)")
    p.add_argument("--replace", action="store_true", help="redraw from scratch, losing any hand layout")
    sub.add_parser("check", help="validate nodes, relations, canvases and plugin settings")
    sub.add_parser("strip-credentials", help="remove sync credentials from the plugin settings before sharing")
    a = ap.parse_args(argv)
    try:
        s = load_settings()
        if a.cmd == "types":
            for t in s["nodeTypes"]:
                print(f"{type_prefix(t):4} {t['name']:11} format '{t['format']}'  tag #{t.get('tag', '')}")
            print()
            for d in s["discourseRelations"]:
                src, dst = type_by_id(s, d["sourceId"]), type_by_id(s, d["destinationId"])
                rt = next(r for r in s["relationTypes"] if r["id"] == d["relationshipTypeId"])
                print(f"{type_prefix(src)} {rt['label']} {type_prefix(dst)}")
        elif a.cmd == "list":
            for n in all_nodes(s):
                if a.type and find_type(s, a.type)["id"] != n["type"]["id"]:
                    continue
                print(f"{n['title']}    ({n['fields'].get('nodeInstanceId', 'no id')})")
        elif a.cmd == "new":
            extra = dict(kv.split("=", 1) for kv in a.set)
            body = Path(a.body_file).read_text() if a.body_file else None
            print(new_node(s, a.type, a.content, drafted_by=a.drafted_by, body=body, extra=extra).relative_to(VAULT))
        elif a.cmd == "promote":
            print(promote(s, a.file, a.line, a.drafted_by).relative_to(VAULT))
        elif a.cmd == "relate":
            rid, status = relate(s, a.source, a.label, a.target, a.accept)
            note = "" if a.accept or status != "added" else " (tentative: accept it in the Discourse Context panel)"
            print(f"{status} {rid}{note}")
        elif a.cmd == "canvas":
            refs = None if a.all or not a.node else a.node
            if canvas_path(s, a.name).exists() and not a.replace:
                path, n_cards, n_arrows = update_canvas(s, a.name, refs, a.include_tentative)
                print(f"{path.relative_to(VAULT)}: added {n_cards} cards and {n_arrows} arrows; nothing moved")
            else:
                print(make_canvas(s, a.name, refs, a.include_tentative).relative_to(VAULT))
        elif a.cmd == "check":
            lines = check(s)
            print("\n".join(lines) if lines else "ok")
            return 1 if any(x.startswith("ERROR") for x in lines) else 0
        elif a.cmd == "strip-credentials":
            removed = [k for k in CREDENTIAL_KEYS if k in s]
            for k in removed:
                s.pop(k)
            s["spaceNames"] = {}
            SETTINGS_PATH.write_text(json.dumps(s, indent=2))
            n = strip_local_paths(s)
            if n:
                removed.append(f"local image paths from {n} canvas cards")
            print("removed: " + (", ".join(removed) or "nothing"))
    except DGError as e:
        print(f"dg.py: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
