#!/usr/bin/env python3
"""Convert the seven supplied Neptune v2 .gmd exports to VitaGDPS-1p0.

Preserves all 1.0 objects and source files. Replaces newer solid-block
styles with older counterparts, removes later-version visual decorations,
and approximates blue gravity pads using native gravity portals.
All gameplay conversions REQUIRE Vita3K/hardware playtesting.
"""
import base64, collections, gzip, hashlib, json, plistlib, re, zlib
from pathlib import Path

NAMES = {
    59767:"stereo madness v2", 61982:"Back on Track v2",
    65106:"Polargeist v2", 71485:"Dry out v2",
    77879:"Base After Base v2", 79275:"Cant let go v2",
    87960:"Jumper v2",
}
# 1.3-style blocks -> corresponding 1.0 geometries, except wavy slab/
# small spike which are approximations and need playtests.
MAP = {62:40, 73:5, 83:1, 90:1, 91:2, 92:3, 93:4,
       94:5, 95:6, 96:7, 103:39}
DECOR = {50,54,58,59,110,236}
# User-reported gameplay fixes, in editor units (half-block / 15px left).
# Keys identify original blue pad coordinates, not arbitrary 1.0 portals.
PORTAL_X_NUDGES = {(61982,20715,9): -15, (79275,22951,11): -15}
HEADER = ("kS1","kS2","kS3","kS4","kS5","kS6","kA1")
PROPS = {str(n) for n in range(1,11)}
SOURCE_DIR = Path("sources/neptune-v2")
LEVELS_DIR = Path("levels")
REPORT_DIR = Path("conversion-reports")

def gmd(path):
    raw = path.read_bytes()
    for a,b in ((b"<d>",b"<dict>"),(b"</d>",b"</dict>"),
                (b"<k>",b"<key>"),(b"</k>",b"</key>"),
                (b"<s>",b"<string>"),(b"</s>",b"</string>"),
                (b"<i>",b"<integer>"),(b"</i>",b"</integer>"),
                (b"<r>",b"<real>"),(b"</r>",b"</real>"),
                (b"<t />",b"<true/>"),(b"<t/>",b"<true/>")):
        raw = raw.replace(a,b)
    data = plistlib.loads(b'<?xml version="1.0"?><plist version="1.0">'+raw+b"</plist>")
    s = data["k4"]
    if s.startswith("kS"):
        geom = s
    else:
        packed = base64.urlsafe_b64decode(s + "="*((-len(s))%4))
        geom = (gzip.decompress(packed) if packed[:2] == b"\x1f\x8b"
                else zlib.decompress(packed)).decode("utf8")
    if not geom.endswith(";"):
        raise ValueError(f"{path}: incomplete object stream")
    out = []
    for row in geom[:-1].split(";"):
        parts = row.split(",")
        if len(parts)%2:
            raise ValueError(f"{path}: odd key/value count")
        obj = dict(zip(parts[::2],parts[1::2]))
        if len(obj)*2 != len(parts):
            raise ValueError(f"{path}: duplicate property key")
        out.append(obj)
    return data, out[0], out[1:]

def encode(obj):
    return ",".join(p for k,v in obj.items() for p in (k,v))

def convert(level_id):
    path = SOURCE_DIR / (str(level_id)+".gmd")
    m, header, src = gmd(path)
    assert int(m["k1"]) == level_id
    assert m["k2"].lower() == NAMES[level_id].lower()
    title = m["k2"]
    song,length = str(m["k8"]),str(m["k23"])
    assert song in [str(i) for i in range(7)]
    assert length in [str(i) for i in range(5)]
    out_header = {k:header[k] for k in HEADER}
    gravity = "normal"
    prev_cluster = None
    events = []
    for obj in sorted((o for o in src if o["1"] in {"10","11","67"}),
                      key=lambda x: float(x["2"])):
        oid = int(obj["1"])
        x,y = float(obj["2"]),float(obj["3"])
        if oid in (10,11):
            gravity = "normal" if oid==10 else "inverted"
            prev_cluster = None
            continue
        cluster = (obj.get("5")=="1",round(y))
        repeated = (prev_cluster is not None and
                    prev_cluster[1]==cluster and abs(x-prev_cluster[0])<=45)
        if not repeated:
            gravity = "inverted" if gravity=="normal" else "normal"
        events.append({"x":x,"y":y,"portal":10 if gravity=="normal" else 11,
                       "duplicate":repeated,"old_gravity":gravity})
        prev_cluster = (x,cluster)
    counts, deleted, lost = collections.Counter(),collections.Counter(),collections.Counter()
    result,pads=[],[]
    applied_nudges = []
    pending=events[:]
    for obj in src:
        oid = int(obj["1"])
        if oid in DECOR:
            deleted[str(oid)] += 1
            continue
        if not (1<=oid<=41 or oid in MAP or oid==67):
            raise ValueError(f"{level_id}: unknown gameplay object {oid}; no automatic deletion")
        dst = {k:v for k,v in obj.items() if k in PROPS}
        for k in obj:
            if k not in dst:
                lost[k] += 1
        if oid in MAP:
            dst["1"] = str(MAP[oid])
            counts[f"{oid}>{MAP[oid]}"] += 1
        elif oid==67:
            x,y = float(obj["2"]),float(obj["3"])
            e = next((e for e in pending if e["x"]==x and e["y"]==y),None)
            if e is None:
                raise ValueError("blue pad event was lost")
            pending.remove(e)
            if e["duplicate"]:
                deleted["67-cluster-duplicate"] += 1
                continue
            dst["1"] = str(e["portal"])
            nudge_key = (level_id,int(x),int(y))
            dx = PORTAL_X_NUDGES.get(nudge_key,0)
            if dx:
                if e["portal"] != 11:
                    raise ValueError(f"{level_id}: intended blue portal is not inverted")
                dst["2"] = str(int(x + dx))
                applied_nudges.append(nudge_key)
            new_y = y-65 if obj.get("5")=="1" else y+65
            dst["3"] = str(int(new_y)) if new_y.is_integer() else str(new_y)
            dst.pop("5",None)
            dst.pop("6",None)
            counts[f"67>{e['portal']}"] += 1
            entry = {"x":x,"y":y,"newY":dst["3"],"newObject":e["portal"],
                     "requiresPlaytest":True}
            if dx:
                entry.update({"shiftX":dx,"finalX":int(x+dx),
                              "reason":"User-reported portal timing adjustment"})
            pads.append(entry)
        if not {"1","2","3"} <= set(dst):
            raise ValueError(f"{level_id}: missing coordinates")
        result.append(dst)
    expected_nudges = [k for k in PORTAL_X_NUDGES if k[0] == level_id]
    if sorted(applied_nudges) != sorted(expected_nudges):
        raise ValueError(f"{level_id}: expected blue gravity portal shift not applied exactly once")
    geometry = encode(out_header)+";"+";".join(map(encode,result))+";"
    if len(geometry)>98304 or len(result)>5000:
        raise ValueError(f"{level_id}: GD1 size/object limit")
    lev = {"title":title,"author":"MrArchiver",
           "desc":"Original by Neptune. Converted to GD 1.0 (untested)",
           "song":song,"length":length,"data":geometry}
    digest = hashlib.sha256(json.dumps(lev,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    idx = {"id":str(level_id),"title":title,"author":"MrArchiver","desc":lev["desc"],
           "song":song,"length":length,"digest":digest,"originalCreator":"Neptune",
           "originalId":str(level_id),"convertedFrom":"GMD modern export",
           "conversion":"1.0 static; gameplay untested"}
    report = {"originalId":level_id, "title":title,
              "sourceGameVersion":m.get("k17"), "sourceRevision":m.get("k16"),
              "originalObjects":len(src),"convertedObjects":len(result),
              "retentionPct":round(100*len(result)/len(src),2),
              "replacements":dict(counts),"removedVisuals":dict(deleted),
              "strippedProperties":dict(lost),"padsToPortals":pads,
              "sourceSHA256":hashlib.sha256(path.read_bytes()).hexdigest(),
              "geometryBytes":len(geometry),"testedInGame":False}
    return idx,lev,report

def main():
    LEVELS_DIR.mkdir(exist_ok=True)
    REPORT_DIR.mkdir(exist_ok=True)
    index_path = LEVELS_DIR/"index.json"
    index = json.loads(index_path.read_text())
    known = {str(row["id"]) for row in index}
    result=[]
    new=[]
    for lid in NAMES:
        entry,lev,rep = convert(lid)
        if entry["id"] in known:
            raise ValueError("Refusing to overwrite existing level "+entry["id"])
        known.add(entry["id"])
        (LEVELS_DIR/(str(lid)+".json")).write_text(json.dumps(lev,separators=(",",":"),ensure_ascii=False)+"\n")
        meta = "|".join(str(lev[k]) for k in ("title","author","desc","song","length"))
        (LEVELS_DIR/(str(lid)+".gd1")).write_text(str(lid)+"|"+meta+"|"+lev["data"]+"\n")
        result.append(rep)
        new.append(entry)
        print(f"CONVERTED {lid}: {rep['originalObjects']} -> {rep['convertedObjects']} objects")
    index = new + index
    index_path.write_text(json.dumps(index,separators=(",",":"),ensure_ascii=False)+"\n")
    (LEVELS_DIR/"catalog.txt").write_text("".join(
        "|".join(str(m[k]) for k in ("id","title","author","desc","song","length"))+"\n"
        for m in index if not m.get("hidden")))
    (REPORT_DIR/"neptune-v2.json").write_text(json.dumps(result,indent=2)+"\n")
    print("All 7 exports written; run node publish.mjs --rebuild to validate digest and geometry.")

if __name__=="__main__":
    main()
