"""Static file crosswalk for selected historical r168 non-PE paths.

All paths are verified from exact previously locked wheel archives. Nothing
is installed, imported from runtime wheels, or executed. Does not assess rights.
"""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path
import zipfile

PINS={
    "r168":"6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9",
    "r142":"61672ed9b889ec5d8fab2c8e655a9f1ed5fd1f3f3096492f6211970a5516172f",
    "notice_index":"41d7fcd8aca87b495ce18e21db6f5b250c430ae5992c9284492316a4a25b7b9e",
    "notice_corpus":"fa319735292fef81ef08b2e1ae3dd003309891db551414a28ab81decf7e49546",
}
GROUPS={
    "certifi":("certifi","certifi-2026.11.20-py3-none-any.whl"),
    "tzdata":("tzdata","tzdata-2026.6-py2.py3-none-any.whl"),
    "reportlab":("reportlab","reportlab-5.1.3-py3-none-any.whl"),
    "librosa":("librosa","librosa-1.0.1-py3-none-any.whl"),
    "librosa-1.0.1.dist-info":("librosa","librosa-1.0.1-py3-none-any.whl"),
    "typing_extensions-4.16.0.dist-info":("typing-extensions","typing_extensions-4.16.0-py3-none-any.whl"),
    "numpy-2.5.5.dist-info":("numpy","numpy-2.5.5-cp312-cp312-win_amd64.whl"),
    "cryptography-51.0.1.dist-info":("cryptography","cryptography-51.0.1-cp311-abi3-win_amd64.whl"),
    "pandas":("pandas","pandas-3.1.2-cp312-cp312-win_amd64.whl"),
    "sklearn":("scikit-learn","scikit_learn-1.10.0-cp312-cp312-win_amd64.whl"),
    "_sounddevice_data":("sounddevice","sounddevice-0.5.6-py3-none-win_amd64.whl"),
    "_soundfile_data":("soundfile","soundfile-0.14.0-py2.py3-none-win_amd64.whl"),
}


def require(b,msg):
    if not b: raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def classify(member):
    suffix=Path(member).suffix.lower()
    if ".dist-info/" in member:
        if "/licenses/" in member:return "dist-info-notice"
        if "/sboms/" in member:return "dist-info-sbom"
        return "dist-info-metadata"
    if member.startswith("tzdata/"):return "timezone-package-data"
    if member.startswith("reportlab/fonts/"):
        return "font-binary" if suffix in (".pfb",".ttf",".otf") else "font-metrics" if suffix==".afm" else "font-source-design" if suffix==".sfd" else "font-reference-text"
    if member.startswith("certifi/"):return "certificate-bundle" if suffix==".pem" else "typing-marker"
    if suffix==".lib":return "linker-archive-not-runtime-pe"
    if suffix in (".pyx",".pxd",".pxi",".tp",".c",".h",".cpp",".hpp"):return "source-or-header-material"
    if suffix in (".py",".pyi"):return "source-or-stub"
    if member.endswith("meson.build") or suffix in (".toml",".cfg",".ini"):return "build-or-config-material"
    if suffix==".tpl":return "template"
    return "other-data"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in PINS:p.add_argument("--"+key.replace("_","-"),dest=key,type=Path,required=True)
    p.add_argument("--wheel-dir",type=Path,action="append",required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--compact-report",type=Path)
    args=p.parse_args()
    require(not args.report.exists(),"New report path required")
    require(args.compact_report is None or (args.compact_report!=args.report and not args.compact_report.exists()),"New distinct compact report path required")
    for key,h in PINS.items():
        require(sha(getattr(args,key).read_bytes())==h,"Pinned input mismatch: "+key)
    with zipfile.ZipFile(args.r168) as z:
        require(z.testzip() is None,"r168 CRC mismatch")
        inventory=json.loads(z.read("combined-evidence/app-combined-inventory.json"))
    with zipfile.ZipFile(args.r142) as z:
        require(z.testzip() is None,"r142 CRC mismatch")
        locked=json.loads(z.read("locked-wheel-audit.json"))
    require(locked["lock_sha256"]=="2f5ff23549cc1ea30f2d2aee69189b4635e478700f714ee0a9ed22d429c63c7c","Lock mismatch")
    lock={r["name"]:r for r in locked["wheels"]}
    notice_index=json.loads(args.notice_index.read_bytes())
    all_rows=inventory["files"]
    require(len(all_rows)==2507 and inventory["pe_count"]==282,"Historical tree changed")
    inventory_by_path={r["path"]:r for r in all_rows}
    by_group=collections.defaultdict(list)
    for row in all_rows:
        if row.get("machine") or not row["path"].startswith("_internal/"):continue
        rel=row["path"][10:]
        group=rel.split("/",1)[0]
        if group in GROUPS:by_group[group].append(row)
    require(set(by_group)==set(GROUPS) and sum(map(len,by_group.values()))==1089,"Applicability scope changed")
    metadata={"INSTALLER","REQUESTED","RECORD"}
    report={"scope":"Historical r168 selected directly inventoried non-PE wheel paths, exact original wheel comparisons and notice witnesses; no final candidate, no legal conclusions",
            "pinned_inputs_sha256":PINS,"groups":{},"wheels":{},"counts":{}}
    with zipfile.ZipFile(args.notice_corpus) as corpus:
        require(corpus.testzip() is None,"Notice corpus CRC mismatch")
        for group,rows in sorted(by_group.items()):
            dist,filename=GROUPS[group]
            optional=[d/filename for d in args.wheel_dir if (d/filename).is_file()]
            require(len(optional)==1,"Exact single wheel required: "+filename)
            raw=optional[0].read_bytes()
            expected=lock[dist]["wheel_sha256"]
            require(sha(raw)==expected,"Lock wheel mismatch: "+filename)
            wheel_identity={"name":dist,"version":lock[dist]["version"],"filename":filename,"bytes":len(raw),"sha256":expected}
            report["wheels"][dist]=wheel_identity
            recs=[]
            with zipfile.ZipFile(optional[0]) as z:
                require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"Wheel CRC/duplicate names")
                names=set(z.namelist())
                notices=[]
                for ref in notice_index["refs"]:
                    if ref.get("role")!="original-runtime-wheel" or ref["source"].get("sha256")!=expected:continue
                    member=ref["source_member"]
                    require(member in names,"Notice member unavailable")
                    data=z.read(member)
                    require(len(data)==ref["bytes"] and sha(data)==ref["sha256"] and corpus.read(ref["content_path"])==data,"Notice witness mismatch")
                    actual=inventory_by_path.get("_internal/"+member)
                    nstatus="exact-standalone-path" if actual and (actual["bytes"],actual["sha256"])==(len(data),sha(data)) else "no-exact-standalone-at-member-path"
                    notices.append({"member":member,"sha256":ref["sha256"],"bytes":ref["bytes"],"component":ref["component"],"prior_applicability":ref["applicability"],"historical_status":nstatus})
                for r in sorted(rows,key=lambda x:x["path"]):
                    mem=r["path"][10:]
                    rec={"path":r["path"],"bytes":r["bytes"],"sha256":r["sha256"],"class":classify(mem),"wheel_member":mem}
                    if mem in names:
                        data=z.read(mem)
                        rec["reference_bytes"]=len(data);rec["reference_sha256"]=sha(data)
                        rec["status"]="exact" if (len(data),sha(data))==(r["bytes"],r["sha256"]) else "different"
                    else:
                        rec["status"]="absent-in-original-wheel"
                    if rec["status"]!="exact" and ".dist-info/" in mem and mem.rsplit("/",1)[-1] in metadata:
                        rec["disposition"]="installer-or-freezer-metadata-not-exact-original"
                    elif rec["status"]!="exact":
                        rec["disposition"]="unresolved-difference"
                    else:
                        rec["disposition"]="exact-original-wheel-member"
                    recs.append(rec)
                # Additional visibly relevant text paths within the precise
                # resource subtree, distinct from root .dist-info notices.
                data_text=[]
                afm_names=[]
                if group=="reportlab":
                    for n in sorted(names):
                        if n.startswith("reportlab/fonts/") and n.lower().endswith((".txt",".md",".lic",".license")):
                            b=z.read(n)
                            data_text.append({"member":n,"bytes":len(b),"sha256":sha(b),"observed_as_exact":any(r["wheel_member"]==n and r["status"]=="exact" for r in recs)})
                        if n.startswith("reportlab/fonts/") and n.endswith(".afm"):
                            b=z.read(n)
                            m=re.search(rb"^FontName ([^\r\n]+)",b,re.M)
                            require(m is not None,"Missing AFM FontName")
                            partner=n[:-4]+".pfb"
                            require(any(r["wheel_member"]==partner and r["status"]=="exact" for r in recs),"Missing PFB partner")
                            afm_names.append({"afm":n,"pfb":partner,"font_name":m.group(1).decode("ascii").strip()})
            report["groups"][group]={"wheel":dist,"count":len(recs),"bytes":sum(r["bytes"] for r in recs),"status_counts":dict(collections.Counter(r["status"] for r in recs)),"class_counts":dict(collections.Counter(r["class"] for r in recs)),"notice_reference_witnesses":notices,"additional_font_text_candidates":data_text,"afm_font_pairs":afm_names,"files":recs}
    flat=[r for g in report["groups"].values() for r in g["files"]]
    report["counts"]={"files":len(flat),"bytes":sum(r["bytes"] for r in flat),"status_counts":dict(collections.Counter(r["status"] for r in flat)),"disposition_counts":dict(collections.Counter(r["disposition"] for r in flat)),"class_counts":dict(collections.Counter(r["class"] for r in flat))}
    sklearn=report["groups"]["sklearn"]["files"]
    subsets={}
    for label,check in [
        ("linker-archives",lambda r:r["class"]=="linker-archive-not-runtime-pe"),
        ("source-header-material",lambda r:r["class"]=="source-or-header-material"),
        ("build-config-material",lambda r:r["class"]=="build-or-config-material"),
        ("tests-paths",lambda r:"/tests/" in r["path"]),
        ("dataset-paths-excluding-tests",lambda r:"/datasets/" in r["path"] and "/tests/" not in r["path"]),
    ]:
        selected=[r for r in sklearn if check(r)]
        subsets[label]={"count":len(selected),"bytes":sum(r["bytes"] for r in selected),"paths":[r["path"] for r in selected]}
    report["sklearn_review_subsets_overlap"]=subsets
    with args.report.open("x",encoding="utf-8",newline="\n") as f:json.dump(report,f,ensure_ascii=True,sort_keys=True,separators=(",",":"));f.write("\n")
    if args.compact_report:
        report["full_report_sha256"]=sha(args.report.read_bytes())
        report["file_row_columns"]=["historical_relative_path","bytes","sha256","class","status"]
        report["exact_row_rule"]="Exact means the original wheel member path = historical path without _internal/ and same size and SHA-256; no separate duplicate digest."
        for group in report["groups"].values():
            rows=group.pop("files")
            group["files"]=[[r[k] for k in ("path","bytes","sha256","class","status")] for r in rows]
            group["nonexact_details"]=[r for r in rows if r["status"]!="exact"]
        with args.compact_report.open("x",encoding="utf-8",newline="\n") as f:json.dump(report,f,ensure_ascii=True,sort_keys=True,separators=(",",":"));f.write("\n")


if __name__=="__main__":
    main()
