"""Audit disjoint exact scope of r175 non-PE historical data evidence."""
import argparse, hashlib, json
from pathlib import Path
import zipfile
from collections import Counter

def sha(b):return hashlib.sha256(b).hexdigest()
def need(cond,msg):
    if not cond: raise ValueError(msg)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--r168",type=Path,required=True)
    p.add_argument("--evidence-dir",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    need(not a.report.exists(),"new report path required")
    r168=a.r168.read_bytes()
    need(sha(r168)=="6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9","r168 zip identity")
    with zipfile.ZipFile(a.r168) as z:
        need(z.testzip() is None,"r168 CRC")
        raw=z.read("combined-evidence/app-combined-inventory.json")
        inv=json.loads(raw)
    expected={r["path"]:(r["bytes"],r["sha256"]) for r in inv["files"] if not r.get("machine")}
    need(len(expected)==2225 and sum(r[0] for r in expected.values())==22103784 and inv["file_count"]==2507 and inv["pe_count"]==282,"historical count")
    inputs={}
    def evidence(name):
        b=(a.evidence_dir/name).read_bytes();inputs[name]=sha(b);return json.loads(b)
    rows={}
    def add(path,n,digest,group,status):
        need(path in expected and expected[path]==(n,digest),"inventory mismatch: "+path)
        need(path not in rows,"duplicate group path: "+path)
        rows[path]={"group":group,"bytes":n,"sha256":digest,"status":status}
    t=evidence("tt-r175-tcltk-data-crosswalk.json")
    need(t["rows_format"][:4]==["r168_path","cab_member_id","bytes","sha256"],"Tcl/Tk schema")
    for path,member,n,digest,*_ in t["rows"]:add(path,n,digest,"CPY-TCLTK","exact-reference-identity")
    m=evidence("tt-r175-matplotlib-data-crosswalk.json")
    for r in m["rows"]:
        if r["category"]=="native-pyd": continue
        need(r["record_verified"],"Matplotlib RECORD missing")
        add(r["historical_path"],r["bytes"],r["sha256"],"MATPLOTLIB-data","exact-reference-identity")
    w=evidence("tt-r175-nonpe-wheel-crosswalk.json")
    need(w["file_row_columns"]==["historical_relative_path","bytes","sha256","class","status"],"wheel schema")
    for group,g in w["groups"].items():
        for path,n,digest,kind,status in g["files"]:
            if status!="exact":
                need(".dist-info/" in path and path.rsplit("/",1)[-1] in ("INSTALLER","REQUESTED","RECORD"),"unexpected nonexact member")
                need((path.endswith("/RECORD") and status=="different") or (not path.endswith("/RECORD") and status=="absent-in-original-wheel"),"unexpected metadata disposition")
            add(path,n,digest,"other-wheel-data", "exact-reference-identity" if status=="exact" else "historical-generated-metadata")
    r=evidence("tt-r175-app-resource-crosswalk.json")
    for item in r["records"]:
        need(item["identity_match"],"source resource match missing")
        add(item["historical_path"],item["bytes"],item["sha256"],"app-resource","exact-reference-identity")
    f=evidence("tt-r175-freezer-archive-crosswalk.json")
    rr=f["exact_separate_setuptools_data"]["inventory"]
    add(rr["path"],rr["bytes"],rr["sha256"],"setuptools-direct-data","exact-reference-identity")
    rr=f["cpython"]["base_library_inventory_only"]
    add(rr["path"],rr["bytes"],rr["sha256"],"base_library.zip","historical-generated-archive-inventory-only")
    need(set(rows)==set(expected),"unaccounted inventory paths")
    counts=Counter(r["status"] for r in rows.values()); bytes_by_status={k:sum(r["bytes"] for r in rows.values() if r["status"]==k) for k in counts}
    need(counts=={"exact-reference-identity":2212,"historical-generated-metadata":12,"historical-generated-archive-inventory-only":1},"unexpected closure counts")
    groups={}
    for group in sorted({r["group"] for r in rows.values()}):
        selected={p:r for p,r in rows.items() if r["group"]==group}
        groups[group]={"count":len(selected),"bytes":sum(r["bytes"] for r in selected.values()),"status_counts":dict(Counter(r["status"] for r in selected.values()))}
    out={"scope":"Disjoint union of historical non-PE inventory and exact/reference-vs-generated dispositions; name-level PYZ mapping and actual candidate separate; no rights, loader, or installed acceptance",
         "r168_zip_sha256":sha(r168),"r168_inventory_sha256":sha(raw),"inputs_sha256":inputs,
         "status_counts":dict(counts),"bytes_by_status":bytes_by_status,"groups":groups,
         "total_files":len(rows),"total_bytes":sum(r["bytes"] for r in rows.values()),
         "nonexact_paths":[{"path":p,**r} for p,r in sorted(rows.items()) if r["status"]!="exact-reference-identity"]}
    with a.report.open("x",encoding="utf-8",newline="\n") as o:json.dump(out,o,indent=2,sort_keys=True);o.write("\n")
if __name__=="__main__":main()
