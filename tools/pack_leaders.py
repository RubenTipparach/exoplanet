"""Make the rigged leaders small enough to send (openspec change factions): each vertex value in as few bytes as it needs, the
place behind them as WebP, what clips (fit.json), and what the page has to know written into the model itself (its scene's extras).

Run after tools/blender/rig_leaders.py: python3 tools/pack_leaders.py [--two] <rig folder> <place folder> [faction ...]
"""
import json, pathlib, struct, sys
import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs/mockups/people"
TYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def pack(src, extras):
    d = src.read_bytes(); n = struct.unpack("<I", d[12:16])[0]; j = json.loads(d[20:20 + n]); blob = d[28 + n:]; [x.update(name=x["name"].split(".")[0]) for k in ("meshes", "materials") for x in j[k]]; views, out = j["bufferViews"], []; new = []
    def keep(b, target=None, stride=None):
        while sum(map(len, out)) % 4: out.append(b"\0")
        v = dict(buffer=0, byteOffset=sum(map(len, out)), byteLength=len(b)); out.append(b)
        if target: v["target"] = target
        if stride: v["byteStride"] = stride
        new.append(v); return len(new) - 1
    raw = lambda v: blob[views[v].get("byteOffset", 0):views[v].get("byteOffset", 0) + views[v]["byteLength"]]
    how = {}                                                                   # accessor: (type, scale) for the attributes that shrink
    for m in j["meshes"]:
        for p in m["primitives"]:
            for k, a in p["attributes"].items():
                if k == "NORMAL": how[a] = ("i1", 127)
                elif k.startswith("TEXCOORD"): how[a] = ("<u2", 65535)
                elif k.startswith(("WEIGHTS", "COLOR")): how[a] = ("u1", 255)
            how[p["indices"]] = ("index", 0)
    for m in j["meshes"]:
        if m["name"] == "skin": how[m["primitives"][0]["attributes"]["NORMAL"]] = ("<i2", 32767)      # a face is smooth enough to show the steps of a byte
    soft = {p["attributes"]["NORMAL"]: p["attributes"]["POSITION"] for m in j["meshes"] if m["name"] in ("hair", "whiskers") for p in m["primitives"]}; at = np.array([extras["head"][0], extras["head"][2] + .02, -extras["head"][1]]); floats = lambda i: np.frombuffer(raw(j["accessors"][i]["bufferView"]), "<f4", j["accessors"][i]["count"] * 3, j["accessors"][i].get("byteOffset", 0)).reshape(-1, 3)
    soft = {n: floats(p) - at for n, p in soft.items()}                         # hair is lit as one soft mass, not as a bundle of sticks
    for i, a in enumerate(j["accessors"]):
        if a.get("sparse"):
            for part in ("indices", "values"): a["sparse"][part]["bufferView"] = keep(raw(a["sparse"][part]["bufferView"]))
        if "bufferView" not in a: continue
        w = WIDE[a["type"]]; x = np.frombuffer(raw(a["bufferView"]), TYPES[a["componentType"]], a["count"] * w, a.get("byteOffset", 0)).reshape(-1, w); a.pop("byteOffset", None)
        if i not in how: a["bufferView"] = keep(x.tobytes(), 34962 if a["type"] != "MAT4" and a["componentType"] != 5126 else None); continue
        t, s = how[i]
        if i in soft: o = soft[i]; r = np.linalg.norm(o, axis=1, keepdims=True); o = o / r; k = np.clip((.36 - r) / .12, 0, 1); x = x * (1 - .25 * k) + o * .35 * k; x = x / np.linalg.norm(x, axis=1, keepdims=True)
        if t == "index":
            if x.max() < 65535: x = x.astype("<u2"); a["componentType"] = 5123
            a["bufferView"] = keep(x.tobytes(), 34963); continue
        if s == 65535 and (x.min() < 0 or x.max() > 1): a["bufferView"] = keep(x.tobytes(), 34962); continue
        if x.dtype.kind != "f": a["bufferView"] = keep(x.tobytes(), 34962); continue
        q = np.round(np.clip(x, -1 if t in ("i1", "<i2") else 0, 1) * s).astype(t)
        if a["type"] == "VEC4" and a["count"] and np.allclose(x.sum(1), 1, atol=1e-3): q = q.astype(int); q[np.arange(len(q)), q.argmax(1)] += 255 - q.sum(1); q = q.astype(t)      # weights still sum to one
        if w == 3: q = np.concatenate([q, np.zeros((len(q), 1), q.dtype)], 1)       # rows start on four bytes
        a["componentType"] = {"i1": 5120, "u1": 5121, "<i2": 5122, "<u2": 5123}[t]; a["normalized"] = True; a.pop("min", None); a.pop("max", None); a["bufferView"] = keep(q.tobytes(), 34962, 4 * q.itemsize if w == 3 else None)
    for im in j["images"]: im["bufferView"] = keep(raw(im["bufferView"]))
    j["bufferViews"] = new; body = b"".join(out); body += b"\0" * (-len(body) % 4); j["buffers"] = [dict(byteLength=len(body))]; j["scenes"][0]["extras"] = extras
    for k in ("extensionsUsed", "extensionsRequired"): j[k] = sorted({*j.get(k, []), "KHR_mesh_quantization"})
    text = json.dumps(j, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(body), b"BIN\0") + body


def main():
    global OUT
    if "--two" in sys.argv: sys.argv.remove("--two"); OUT = OUT / "2"; OUT.mkdir(exist_ok=True)      # the second set, kept beside the first
    rig, place = map(pathlib.Path, sys.argv[1:3]); FIT = OUT / "fit.json"; book = json.loads(FIT.read_text()) if FIT.exists() else {}
    for f in sorted(rig.glob("*.glb")):
        id = f.stem; info = json.loads((rig / f"{id}.json").read_text())
        if not sys.argv[3:] or id in sys.argv[3:]: clips = info.pop("clips"); faults = info.pop("faults"); b = pack(f, info); (OUT / f"{id}.glb").write_bytes(b); book[id] = dict(clips=clips, **faults); print(id, f.stat().st_size // 1024, "KB to", len(b) // 1024)
        p = place / f"{id}-place.png"
        if p.exists(): Image.open(p).convert("RGB").save(OUT / f"{id}-place.webp", quality=84, method=6)
    FIT.write_text(json.dumps(dict(sorted(book.items())), indent=1) + "\n")                    # what clips, shows a hole or flickers, checked by tests/leaders.test.mjs


main()
