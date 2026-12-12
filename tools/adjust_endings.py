"""Run after the original conversion, before node publish.mjs --rebuild."""
from pathlib import Path
import hashlib, json
root = Path("levels")
index = json.loads((root/"index.json").read_text())
def encode(v):
    return json.dumps(v,separators=(",",":"),ensure_ascii=False)
for row in index:
    lid=int(row["id"])
    if lid not in (61982,79275): continue
    path=root/f"{lid}.json"
    level=json.loads(path.read_text())
    old,new,y=(20925,20845,405) if lid==61982 else (23115,23056,315)
    marker=f"1,10,2,{old},3,{y},6,-90;"
    target=f"1,10,2,{new},3,{y},6,-90;"
    data=level["data"]
    if target in data: continue
    if data.count(marker)!=1: raise ValueError("Unexpected portal")
    data=data.replace(marker,target)
    if lid==79275:
        # Keep the landing clear and let the pad carry the cube over the triple.
        items=data.rstrip(";").split(";")
        moved=0
        for i,item in enumerate(items[1:],1):
            a=item.split(",")
            if 23235<=float(a[3])<=23296:
                a[3]=str(int(a[3])+45)
                if float(a[5])>50: a[5]=str(int(a[5])+90)
                items[i]=",".join(a)
                moved+=1
        if moved!=11: raise ValueError("Unexpected landing")
        items.append("1,35,2,23251,3,2")
        data=";".join(items)+";"
    level["data"]=data
    level["desc"]=row["desc"]="Original by Neptune. GD 1.0 conversion. Adjusted ending"
    row["conversion"]="1.0 static, final portal section tested separately in Vita3K"
    row["digest"]=hashlib.sha256(encode(level).encode()).hexdigest()
    path.write_text(encode(level)+"\n")
(root/"index.json").write_text(encode(index)+"\n")
