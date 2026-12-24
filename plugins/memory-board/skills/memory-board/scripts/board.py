#!/usr/bin/env python3
"""Keeps a memory board in step with memory, without printing the board into the chat.

DIR holds the board's collections as saved by a list-as-file call: topics.jsonl, edits.jsonl,
blocked.jsonl, notes.jsonl (a missing file counts as empty).

  board.py plan DIR                     the owner's waiting edits, as changes to make in memory
  board.py apply DIR [--path ID=PATH] [--done KEY] [--keep KEY]
                                        put those edits on the board copy (after memory is updated);
                                        --done drops a note that was a request you have now carried out,
                                        --keep leaves an edit waiting
  board.py build DIR OUTLINE            add or refresh topics from an outline of memory notes
  board.py remove DIR ID...             take topics off the board whose memory file is gone
  board.py writes DIR --owner NAME --categories "A,B"   list the documents to save

Outline, one block per topic ("=" keeps what the board already has):
  # id | Title | Category | status | memory path
  > one-line note shown under the title (optional)
  - a fact, word for word
  - [own] Item name | Reel: ... | Line: ...     (own, considering, sold)
  ~ a read-only log line
  ? why the line above needs a look (optional)
"""
import argparse, datetime, hashlib, json, os, re, sys

TOPIC = {"info", "active", "idea", "paused", "done", "dropped"}
ITEM = {"own", "considering", "sold"}
NOW = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
KNOWN = {"topic.new", "topic.status", "topic.delete", "fact.add", "fact.edit", "fact.confirm", "fact.delete", "block", "unblock", "note"}
NEW = "New since your last visit. Is it right?"


def fid(t):
    return hashlib.sha1(t.encode()).hexdigest()[:10]


def load(d, name):
    """id -> {data, version, dirty}. Also reads this script's own saved copy."""
    out = {}
    for f in (os.path.join(d, name + ".state"), os.path.join(d, name + ".jsonl")):
        if os.path.exists(f):
            for line in open(f, encoding="utf-8"):
                if line.strip().startswith("{"):
                    r = json.loads(line)
                    if r.get("id"):
                        out[r["id"]] = r
            break
    return out


def store(d, name, rows):
    with open(os.path.join(d, name + ".state"), "w", encoding="utf-8") as f:
        for r in rows.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def ordered(edits):
    return sorted(edits.items(), key=lambda e: str(e[1]["data"].get("at", "")))


def detail(e):
    x = "; ".join(f"{k}: {v}" for k, v in (e.get("x") or {}).items() if v)
    return (f" [{e['s']}]" if e.get("s") else "") + (f" ({x})" if x else "")


def plan(d, a):
    T, E = load(d, "topics"), load(d, "edits")
    if not E:
        print("No waiting edits.")
    killed = {k for k, r in E.items() if r["data"]["do"] in ("fact.delete", "topic.delete", "block")}
    for key, r in ordered(E):
        e = r["data"]
        t = T.get(e.get("topic"), {}).get("data", {})
        where = f"{t.get('path', 'new')} ({t.get('title') or e.get('title') or ''})"
        old = next((f for f in t.get("facts", []) if f["id"] == e.get("fact")), {})
        do = e["do"]
        if do == "fact.confirm":
            if t.get("path") == "new":
                print(f"SAVE to {where}: {old.get('t', e.get('from'))}{detail(old)}")
        elif do == "fact.edit":
            print(f"CHANGE in {where}:\n  from: {old.get('t', e.get('from'))}\n  to:   {e['to']}{detail(e)}")
        elif do == "fact.add":
            print(f"ADD to {where}: {e['to']}{detail(e)}")
        elif do == "fact.delete":
            print(f"DELETE from {where}: {old.get('t', e.get('from'))}")
        elif do == "topic.status":
            print(f"STATUS of {where}: {e.get('from')} -> {e['to']}")
        elif do == "topic.delete":
            print(f"DELETE TOPIC {where}")
        elif do == "topic.new":
            print(f"NEW TOPIC {e['title']} in {e['cat']}, {e['status']}: {e.get('to', '')}")
        elif do == "block":
            print(f"DON'T STORE \"{e['what']}\"; also remove from {where}: {old.get('t') or 'the whole topic'}")
        elif do == "note":
            if f"fact~{e.get('topic')}~{e.get('fact')}" in killed or f"topic~{e.get('topic')}" in killed:
                continue
            new = next((x["data"].get("to") for x in E.values() if x["data"]["do"] == "fact.add" and x["data"].get("fact") == e.get("fact")), None)
            on = {"all": "everything", "cat": f"the category {e.get('cat')}", "topic": where}.get(e["on"]) or f"{where}, on: {old.get('t') or new}"
            print(f"NOTE [{key}] {on}\n  " + (e["to"] or f"(removed; it said: {e.get('from')})"))
        elif do == "unblock":
            print(f"ALLOW AGAIN \"{e['what']}\"")
    n = sum(r["data"]["do"] == "fact.confirm" for r in E.values())
    if n:
        print(f"{n} confirmed; nothing else to change in memory for those.")
    print("Memory files on the board: " + ", ".join(sorted({r["data"].get("path", "") for r in T.values()})))


def apply(d, a):
    T, E, B, N = load(d, "topics"), load(d, "edits"), load(d, "blocked"), load(d, "notes")
    moved, left, old_version = {}, 0, False  # a fact's id follows its text, so notes find it after an edit
    for eid, r in ordered(E):
        e = r["data"]
        if eid in (a.keep or []):
            left += 1
            continue
        do, tid = e["do"], e.get("topic")
        row = T.get(tid)
        t = row and row["data"]
        want = moved.get((tid, e.get("fact")), e.get("fact"))
        f = t and next((x for x in t["facts"] if x["id"] == want), None)
        if do == "topic.new":
            T[tid] = row = {"id": tid, "data": {"title": e["title"], "cat": e["cat"], "status": e["status"], "path": "new", "facts": []}}
            if e.get("to"):
                row["data"]["facts"].append({"id": "first", "t": e["to"], "ok": NOW})
        elif do == "topic.status" and t:
            if e["to"] == "dropped":
                t["was"] = t.get("status", "idea")
            t["status"] = e["to"]
        elif do == "topic.delete" and t:
            row["gone"] = True
        elif do == "fact.add" and t:
            t["facts"].append({k: v for k, v in {"id": fid(e["to"]), "t": e["to"], "s": e.get("s"), "x": e.get("x"), "ok": NOW}.items() if v})
            moved[tid, e["fact"]] = fid(e["to"])
        elif do == "fact.edit" and f:
            moved[tid, e["fact"]] = fid(e["to"])
            f.update({k: v for k, v in {"id": fid(e["to"]), "t": e["to"], "s": e.get("s"), "x": e.get("x"), "ok": NOW}.items() if v})
            f.pop("look", None)
        elif do == "fact.confirm" and f:
            f["ok"] = NOW
            f.pop("look", None)
        elif do == "fact.delete" and f:
            t["facts"].remove(f)
        elif do == "block":
            bid = fid(e["what"])
            B[bid] = {"id": bid, "data": {"what": e["what"], "since": e["at"]}, "dirty": True}
            if f:
                t["facts"].remove(f)
            elif t:
                row["gone"] = True
        elif do == "unblock" and e.get("id") in B:
            B[e["id"]]["gone"] = True
        elif do == "note":
            text = "" if eid in (a.done or []) else e["to"]
            if e["on"] in ("all", "cat"):
                nid = fid(e.get("cat") or "all")
                n = N.setdefault(nid, {"id": nid})
                n["data"], n["dirty"], n["gone"] = {"text": text, **({"cat": e["cat"]} if e.get("cat") else {})}, True, not text
            elif (f if e["on"] == "fact" else t) is not None:
                on = f if e["on"] == "fact" else t
                on["mine"] = text
                if not text:
                    del on["mine"]
        elif do not in KNOWN:
            left += 1
            old_version = True
            continue
        if row:
            row["dirty"], row["data"]["updated"] = True, NOW
        r["gone"] = True
    for p in a.path or []:
        i, p = p.split("=", 1)
        T[i]["data"]["path"], T[i]["dirty"] = p, True
    for n, v in (("topics", T), ("edits", E), ("blocked", B), ("notes", N)):
        store(d, n, v)
    print(f"Applied {len(E) - left} edits." + (f" Left {left} on the board: this version of the plugin doesn't know them, so tell the user to update it." if old_version else f" Left {left} waiting." if left else ""))


def parse(path):
    out, t = [], None
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        mark, body = line[0], line[1:].strip()
        if mark == "#":
            p = [x.strip() for x in body.split("|")]
            if len(p) != 5 or p[3] not in TOPIC | {"="} or not re.fullmatch(r"[a-z0-9-]+", p[0]):
                sys.exit(f"line {n}: a topic needs id | Title | Category | status | memory path")
            t = dict(zip(("id", "title", "cat", "status", "path"), p), facts=[])
            out.append(t)
        elif t is None:
            sys.exit(f"line {n}: start with a # topic line")
        elif mark == ">":
            t["note"] = body
        elif mark in "-~":
            f, m = {"t": body}, re.match(r"\[(\w+)\]\s*(.+)", body)
            if mark == "~":
                f["ro"] = True
            elif m and m[1] in ITEM:
                name, *rest = [x.strip() for x in m[2].split("|")]
                f = {"t": name, "s": m[1], "x": {k.strip(): v.strip() for k, _, v in (r.partition(":") for r in rest)}}
                t["kind"] = "items"
            f["id"] = fid(f["t"])
            t["facts"].append(f)
        elif mark == "?" and t["facts"]:
            t["facts"][-1]["look"] = body
        else:
            sys.exit(f"line {n}: can't read this line")
    return out


def build(d, a):
    T = load(d, "topics")
    first, top = not T, max([r["data"].get("order", 0) for r in T.values()], default=-1)
    for t in parse(a.outline):
        i = t.pop("id")
        row = T.setdefault(i, {"id": i, "data": {}})
        old = row["data"]
        for k in ("title", "cat", "status", "path"):
            if t[k] == "=":
                if k not in old:
                    sys.exit(f"{i}: nothing on the board to keep for {k}")
                t[k] = old[k]
        for k in ("note", "kind", "was", "mine"):
            if k in old:
                t.setdefault(k, old[k])
        if "order" in old:
            t["order"] = old["order"]
        else:
            top += 1
            t["order"] = top
        was = {f["id"]: f for f in old.get("facts", [])}
        for f in t["facts"]:
            o = was.get(f["id"])
            if o:
                for k in ("ok", "look", "s", "x", "mine"):
                    if o.get(k):
                        f.setdefault(k, o[k])
            elif not first and not f.get("ro"):
                f.setdefault("look", NEW)
        row["data"], row["dirty"] = dict(t, updated=NOW), True
    store(d, "topics", T)
    print(f"{len(T)} topics on the board copy.")


def remove(d, a):
    T = load(d, "topics")
    for i in a.ids:
        T[i]["gone"] = True
    store(d, "topics", T)


def writes(d, a):
    files, dels = [], []
    os.makedirs(os.path.join(d, "out"), exist_ok=True)

    def put(path, data, version=None):
        f = os.path.abspath(os.path.join(d, "out", path.replace("/", "__") + ".json"))
        json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False)
        files.append({"op": "set", "path": path, "file_path": f, **({"ifVersion": version} if version else {})})

    for c in ("topics", "blocked", "notes", "edits"):
        for r in load(d, c).values():
            if r.get("gone"):
                if r.get("version"):
                    dels.append({"op": "delete", "path": f"{c}/{r['id']}", "ifVersion": r["version"]})
            elif r.get("dirty"):
                put(f"{c}/{r['id']}", r["data"], r.get("version"))
    meta = {"owner": a.owner, "categories": [x.strip() for x in a.categories.split(",")], "syncedAt": NOW, "v": 1}
    put("meta/board", meta, a.meta_version)
    for n in range(0, len(files), 50):
        print("WRITE FILES " + json.dumps(files[n:n + 50]))
    for n in range(0, len(dels), 50):
        print("DELETE " + json.dumps(dels[n:n + 50]))


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
s = p.add_subparsers(dest="cmd", required=True)
for name in ("plan", "apply", "build", "remove", "writes"):
    q = s.add_parser(name)
    q.add_argument("dir")
    if name == "apply":
        q.add_argument("--path", action="append", help="topic id=memory path, for a topic whose file was just created")
        q.add_argument("--done", action="append", help="key of a note that was a one-time request, now carried out")
        q.add_argument("--keep", action="append", help="key of an edit to leave waiting on the board")
    if name == "build":
        q.add_argument("outline")
    if name == "remove":
        q.add_argument("ids", nargs="+")
    if name == "writes":
        q.add_argument("--owner", required=True)
        q.add_argument("--categories", required=True)
        q.add_argument("--meta-version", type=int)
a = p.parse_args()
{"plan": plan, "apply": apply, "build": build, "remove": remove, "writes": writes}[a.cmd](a.dir, a)
