#!/usr/bin/env python3
"""Archive pre-1.1 GDHistory level records into VitaGDPS's restrictive GD1 format.

Requires Python 3.11+. Conservative: no conversion of unsupported objects or
properties; a record must be dated no later than 2013-10-01. Run on a branch.
"""
import base64
import gzip
import hashlib
import json
import plistlib
import re
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://history.geometrydash.eu"
ARCHIVED_2013 = [120,130,131,145,146,154,174,296,308,465,528,658,718,
                 1026,1046,1047,1048,1049,1052,1428,1432,1474,1477,1553]
SETTINGS = set("kS1 kS2 kS3 kS4 kS5 kS6 kA1".split())
PROPS = {str(n) for n in range(1,11)}
TIMEOUT = 15
OUT = Path("gdhistory-preview")
HEADERS = {"User-Agent":"VitaGDPS-1p0-archive-tool/0.1",
           "Accept":"application/json,application/octet-stream;q=0.9,*/*;q=0.5"}

def fetch(path, limit=900000):
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        payload = response.read(limit + 1)
    if len(payload) > limit:
        raise ValueError("GDHistory response larger than permitted")
    return payload

def parse_gmd(payload):
    payload = payload.strip()
    for old,new in ((b"<d>",b"<dict>"),(b"</d>",b"</dict>"),
                    (b"<k>",b"<key>"),(b"</k>",b"</key>"),
                    (b"<s>",b"<string>"),(b"</s>",b"</string>"),
                    (b"<i>",b"<integer>"),(b"</i>",b"</integer>"),
                    (b"<r>",b"<real>"),(b"</r>",b"</real>"),
                    (b"<t />",b"<true />"),(b"<t/>",b"<true />")):
        payload = payload.replace(old,new)
    if payload.startswith(b"<dict>"):
        payload = b'<?xml version="1.0"?><plist version="1.0">' + payload + b"</plist>"
    obj = plistlib.loads(payload)
    if not isinstance(obj,dict):
        raise ValueError("GMD is not a plist dictionary")
    return obj

def unpack_k4(s):
    if not isinstance(s,str) or not s:
        raise ValueError("missing k4")
    if s.startswith("kS"):
        return s
    data = base64.urlsafe_b64decode(s + "="*((-len(s))%4))
    plain = gzip.decompress(data).decode("utf-8")
    if not plain.startswith("kS"):
        raise ValueError("unrecognized geometry prefix")
    return plain

def validate(data):
    if not data.endswith(";") or len(data)>98304 or not re.fullmatch(r"[0-9kAS,;.\-]+",data):
        raise ValueError("invalid legacy level data")
    rows = data[:-1].split(";")
    if not 2 <= len(rows) <= 5001:
        raise ValueError("out-of-range object count")
    for pos,row in enumerate(rows):
        bits = row.split(",")
        if len(bits)>20 or len(bits)%2:
            raise ValueError("invalid object property count")
        props = {}
        for k,v in zip(bits[::2],bits[1::2]):
            if k not in (SETTINGS if pos==0 else PROPS) or k in props:
                raise ValueError("unsupported or duplicated geometry property " + k)
            if len(v)>12 or not re.fullmatch(r"-?\d+(?:\.\d+)?",v):
                raise ValueError("invalid numeric geometry property " + k)
            n = float(v)
            if abs(n)>100000:
                raise ValueError("oversized numeric geometry property")
            if pos==0 and (not n.is_integer() or n<0 or n>(6 if k=="kA1" else 255)):
                raise ValueError("unsupported GD1 settings")
            if pos and k=="1" and (not n.is_integer() or not 1<=n<=41):
                raise ValueError("unsupported GD1 object ID " + v)
            if pos and k=="2" and not 0<=n<=60000:
                raise ValueError("X coordinate out of range")
            if pos and k=="3" and not -1024<=n<=5000:
                raise ValueError("Y coordinate out of range")
            props[k] = v
        if pos==0 and set(props)!=SETTINGS:
            raise ValueError("level settings missing keys")
        if pos>0 and not {"1","2","3"}<=set(props):
            raise ValueError("object missing required GD1 keys")
    return len(rows)-1

def ascii_safe(s,maxlen):
    return (isinstance(s,str) and len(s)<=maxlen and
            re.fullmatch(r"[ -~]+",s) is not None and
            not any(ch in s for ch in "#:|~&<>"))

def candidates(levelid):
    obj = json.loads(fetch(f"/api/v1/level/{levelid}/?count=150"))
    if not isinstance(obj,dict):
        raise ValueError("unexpected JSON response")
    found = []
    for r in obj.get("records",[]):
        date = str(r.get("real_date") or r.get("cache_real_date") or "")[:10]
        if (date and date <= "2013-10-01" and
            r.get("level_string_available") and not r.get("is_invalid")):
            found.append((date,r))
    return [r for _,r in sorted(found,key=lambda v:(v[0],int(v[1].get("id") or 0)))]

def build(levelid, rec, blob):
    obj = parse_gmd(blob)
    if str(obj.get("k1"))!=str(levelid):
        raise ValueError("wrong original level ID")
    name = obj.get("k2") or rec.get("level_name")
    creator = rec.get("username") or obj.get("k5") or "Unknown"
    if not ascii_safe(name,31) or not ascii_safe(creator,50):
        raise ValueError("unsupported title or creator")
    song = obj.get("k8",rec.get("official_song"))
    length = obj.get("k23",rec.get("length"))
    if not str(song).isdigit() or int(song)>6:
        raise ValueError("unsupported song")
    if not str(length).isdigit() or int(length)>4:
        raise ValueError("unsupported length")
    desc = f"Original by {creator} (GD ID {levelid})"
    if not ascii_safe(desc,127):
        raise ValueError("unsupported original creator attribution")
    geometry = unpack_k4(obj.get("k4"))
    count = validate(geometry)
    vid = str(10000000 + levelid)
    lev = {"title":name,"author":"MrArchiver","desc":desc,
           "song":str(song),"length":str(length),"data":geometry}
    digest = hashlib.sha256(json.dumps(lev,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    meta = {"id":vid,"title":name,"author":"MrArchiver","desc":desc,
            "song":str(song),"length":str(length),"digest":digest,
            "originalCreator":creator,"originalId":str(levelid),
            "source":"GDHistory","sourceRecord":str(rec["id"]),
            "sourceUrl":f"{BASE}/level/{levelid}/{rec['id']}/download/"}
    return meta,lev,count

def main():
    OUT.mkdir(exist_ok=True)
    (OUT/"raw").mkdir(exist_ok=True)
    report = []
    ready = []
    for levelid in ARCHIVED_2013:
        try:
            records = candidates(levelid)
            if not records:
                raise ValueError("no level data in GDHistory records dated before Oct 2013")
            errors = []
            for rec in records[:10]:
                try:
                    blob = fetch(f"/level/{levelid}/{rec['id']}/download/",500000)
                    meta,lev,count = build(levelid,rec,blob)
                    (OUT/"raw"/f"{levelid}.gmd").write_bytes(blob)
                    ready.append((meta,lev))
                    report.append({"id":levelid,"status":"compatible",
                                   "objects":count,"record":rec["id"],
                                   "source":meta["sourceUrl"]})
                    print("OK",levelid,meta["title"],count,flush=True)
                    break
                except Exception as exc:
                    errors.append(str(exc))
            else:
                raise ValueError("no compatible revision; " + "; ".join(errors[:3]))
        except Exception as exc:
            report.append({"id":levelid,"status":"skipped","reason":str(exc)[:300]})
            print("SKIP",levelid,str(exc)[:150],flush=True)
        time.sleep(0.3)
    (OUT/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    (OUT/"ready-index-fragment.json").write_text(json.dumps([m for m,_ in ready],indent=2)+"\n")
    if not ready:
        print("No files to publish. Existing index was left unchanged.")
        return
    index_path = Path("levels/index.json")
    index = json.loads(index_path.read_text())
    existing = {str(m["id"]) for m in index}
    for meta,lev in ready:
        if meta["id"] in existing:
            print("Already present:",meta["id"])
            continue
        vid=meta["id"]
        (Path("levels")/(vid+".json")).write_text(json.dumps(lev,separators=(",",":"),ensure_ascii=False)+"\n")
        line = "|".join(meta[k] for k in ("id","title","author","desc","song","length"))
        (Path("levels")/(vid+".gd1")).write_text(line+"|"+lev["data"]+"\n")
        index.insert(0,meta)
        existing.add(vid)
    index_path.write_text(json.dumps(index,separators=(",",":"))+"\n")
    (Path("levels/catalog.txt")).write_text("".join(
        "|".join(str(m[k]) for k in ("id","title","author","desc","song","length"))+"\n"
        for m in index if not m.get("hidden")))
    print("READY:",len(ready),"archive candidates, staged on branch",flush=True)

if __name__=="__main__":
    main()
