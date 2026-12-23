"""Passively inspect the exact 68 historical sklearn .lib archive structures."""
import argparse, collections, hashlib, json, struct
from pathlib import Path
import zipfile

def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--r168",type=Path,required=True)
    p.add_argument("--wheel",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    need(not a.report.exists(),"new output only")
    need(sha(a.r168.read_bytes())=="6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9","r168 pin")
    need(sha(a.wheel.read_bytes())=="3b5d917bf6bb63e5734b090b9a6b24ff686d04a220888c8de9e0dcf4c9af956e","wheel pin")
    with zipfile.ZipFile(a.r168) as z:
        need(z.testzip() is None,"r168 CRC")
        inv={r["path"]:r for r in json.loads(z.read("combined-evidence/app-combined-inventory.json"))["files"]}
    rows=[r for r in inv.values() if r["path"].startswith("_internal/sklearn/") and r["path"].endswith(".lib")]
    need(len(rows)==68,"scope")
    result=[]
    with zipfile.ZipFile(a.wheel) as z:
        need(z.testzip() is None,"wheel CRC")
        for r in sorted(rows,key=lambda x:x["path"]):
            mem=r["path"][10:]; b=z.read(mem)
            need((len(b),sha(b))==(r["bytes"],r["sha256"]) and b[:8]==b"!<arch>\n","archive match")
            pos=8; counts=collections.Counter(); sections=[]; import_record=None
            while pos<len(b):
                hdr=b[pos:pos+60]
                need(len(hdr)==60 and hdr[58:]==b"`\n","archive member header")
                name=hdr[:16].decode("ascii").strip()
                size=int(hdr[48:58].decode("ascii").strip()); need(size>=0 and pos+60+size<=len(b),"member bounds")
                body=b[pos+60:pos+60+size];pos+=60+size+(size%2)
                if name in ("/","//"):
                    counts["linker-or-name-table"]+=1
                elif body.startswith(b"\x00\x00\xff\xff"):
                    need(name=="/0" and import_record is None and len(body)>=20,"short import bounds")
                    sig1,sig2,ver,machine,ts,data_size,hint,flags=struct.unpack_from("<HHHHIIHH",body,0)
                    need((sig1,sig2,ver,machine)==(0,0xffff,0,0x8664) and len(body)==20+data_size,"short import identity")
                    strings=body[20:].split(b"\0")
                    need(len(strings)==3 and strings[2]==b"","unexpected short import string list")
                    symbol,target=[v.decode("ascii") for v in strings[:2]]
                    need(symbol.startswith("PyInit_") and target.endswith(".pyd") and "/" not in target and "\\" not in target,"unexpected import target")
                    target_path=r["path"].rsplit("/",1)[0]+"/"+target
                    need(target_path==r["path"][:-4]+".pyd","unexpected paired path")
                    sibling=inv.get(target_path)
                    need(sibling is None or sibling.get("machine")=="x64","paired machine")
                    import_record={"export":symbol,"target_basename":target,"paired_historical_path":target_path,"paired_historical_pe_present":sibling is not None}
                    counts["short-import-object"]+=1
                else:
                    need(name=="/0" and len(body)>=20,"COFF member bounds")
                    machine,n,ts,symptr,nsym,opt,flags=struct.unpack_from("<HHIIIHH",body,0)
                    need(machine==0x8664 and opt==0 and 1<=n<=4 and len(body)>=20+40*n,"COFF header")
                    names=[]
                    for j in range(n):
                        sec=body[20+j*40:28+j*40].rstrip(b"\0").decode("ascii")
                        need(sec.startswith(".idata$") or sec==".debug$S","unexpected section")
                        names.append(sec)
                    sections.append(names)
                    counts["amd64-coff-import-metadata-object"]+=1
            need(pos==len(b) and counts=={"linker-or-name-table":3,"short-import-object":1,"amd64-coff-import-metadata-object":3},"archive structural scope")
            result.append({"path":r["path"],"bytes":r["bytes"],"sha256":r["sha256"],"member_counts":dict(counts),"coff_section_names":sections,"short_import":import_record})
    n_present=sum(r["short_import"]["paired_historical_pe_present"] for r in result)
    need(n_present==58,"paired PE count")
    report={"scope":"actual exact .lib archive headers/member structure and paired historical import target paths; no full object semantics, runtime need or rights decision","archive_count":len(result),"archive_bytes":sum(r["bytes"] for r in result),"paired_historical_pe_present":n_present,"paired_historical_pe_absent":len(result)-n_present,"rows":result}
    with a.report.open("x",encoding="utf-8",newline="\n") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
if __name__=="__main__":main()
