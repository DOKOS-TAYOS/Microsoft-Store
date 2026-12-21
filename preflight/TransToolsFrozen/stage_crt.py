"""Disposable CRT-only candidate gate for the actual and synthetic onedir trees.

The production recipe, original frozen directories and pinned source are not changed.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import importlib.metadata as md
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys

from inspect_freeze import inventory, lock_entries, sha

BASE_BLOBS = {
    'tt-r152-frozen-inventory.json': '3d1b999c5ee6f0dd461cf716805be7777a0c1678',
    'tt-r160-runtime-import-summary.json': '73901a51437e0ad17ce200fc319ae95b0858626b',
    'tt-r161-vc145-reference-summary.json': '7bb61d326afeaa34f7423e3bb95804eb01e35f0e',
}
ROOT_NAMES = {'msvcp140.dll','vcomp140.dll','vcruntime140.dll','vcruntime140_1.dll'}
ALIASES = {
    'msvcp140-8f141b4454fa78db34bc1f28c571b4da.dll': 'msvcp140.dll',
    'msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll': 'msvcp140.dll',
}
CRT_NAME = re.compile(r'(?i)^(?:msvcp140|vcruntime140|vcomp140|concrt140).*\.dll$')
NAMED_DLL = re.compile(rb'(?i)(?:msvcp140(?:[-_][a-z0-9_]+)?|vcruntime140(?:_1)?|vcomp140|ucrtbase|api-ms-win-(?:crt|core)-[a-z0-9-]+|tbb12)\.dll')
TBB_PATH = '_internal/numba/np/ufunc/tbbpool.cp312-win_amd64.pyd'


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, data) -> None:
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=2)
        f.write('\n')


def load_basis(directory: Path) -> tuple[dict, dict, dict]:
    docs = []
    for name, blob in BASE_BLOBS.items():
        data = (directory/name).read_bytes().replace(b'\r\n', b'\n')
        require(hashlib.sha1(f'blob {len(data)}\0'.encode('ascii')+data).hexdigest()==blob, f'Unreviewed evidence: {name}')
        docs.append(json.loads(data))
    prior, known, ref = docs
    require(prior['pe_count']==329 and prior['pe_architectures']=={'x64':329}, 'Unexpected r152 evidence')
    require(known['observations']['matched_frozen_pe_paths']==279, 'Unexpected r160 evidence')
    require(ref['validation']['conclusion']=='success' and ref['counts']['r160-consumer-exports']==144, 'Unexpected r161 evidence')
    return prior, known, ref


def indexed(inv: dict, *, pe_only: bool=False) -> dict:
    rows = {r['path'].lower():r for r in inv['files'] if not pe_only or r.get('machine')=='x64'}
    require(len(rows)==sum(not pe_only or r.get('machine')=='x64' for r in inv['files']), 'Case collision in inventory')
    return rows


def compare(before: dict, after: dict) -> dict:
    a,b=indexed(before),indexed(after)
    same=lambda x,y:(x['sha256'],x['bytes'],x.get('machine'))==(y['sha256'],y['bytes'],y.get('machine'))
    return {'removed':[a[k] for k in sorted(a.keys()-b.keys())], 'added':[b[k] for k in sorted(b.keys()-a.keys())], 'changed':[{'before':a[k], 'after':b[k]} for k in sorted(a.keys()&b.keys()) if not same(a[k],b[k])]}


def ordinary_delay(pe) -> list[dict]:
    pe.parse_data_directories(directories=[1,13])
    rows=[]
    for kind,attr,index in [('normal','DIRECTORY_ENTRY_IMPORT',1),('delay','DIRECTORY_ENTRY_DELAY_IMPORT',13)]:
        entries=getattr(pe,attr,[])
        require(not pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].VirtualAddress or bool(entries), 'Unparsed import directory')
        for e in entries:
            name=e.dll.decode('ascii').lower()
            require(re.fullmatch(r'[a-z0-9_][a-z0-9_.-]*\.(?:dll|drv|exe)',name) is not None and '..' not in name, 'Unexpected import name')
            symbols=sorted({x.name.decode('ascii') if x.name is not None else f'#{x.ordinal}' for x in e.imports})
            require(bool(symbols), 'Empty import descriptor')
            rows.append({'type':kind,'name':name,'symbols':symbols})
    return sorted(rows,key=lambda x:(x['type'],x['name'],x['symbols']))


def graph(root: Path, inv: dict, pefile) -> list[dict]:
    result=[]
    for r in indexed(inv,pe_only=True).values():
        p=root/r['path'];data=p.read_bytes()
        require(len(data)==r['bytes'] and digest(data)==r['sha256'], f'Inventory bytes changed: {r["path"]}')
        with pefile.PE(data=data,fast_load=True) as pe:
            require(pe.FILE_HEADER.Machine==0x8664 and pe.OPTIONAL_HEADER.Magic==0x20b, f'Non-x64 PE: {r["path"]}')
            imports=ordinary_delay(pe)
            require(not any('import' in w.lower() for w in pe.get_warnings()), f'Import parser warning: {r["path"]}')
            result.append({**r, 'imports':imports, 'linker_version':[pe.OPTIONAL_HEADER.MajorLinkerVersion,pe.OPTIONAL_HEADER.MinorLinkerVersion], 'certificate_directory_present':bool(pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size), 'bound_directory_present':bool(pe.OPTIONAL_HEADER.DATA_DIRECTORY[11].Size), 'warnings':pe.get_warnings()})
    return sorted(result,key=lambda r:r['path'].lower())


def check_baseline(inv: dict, rows: list[dict], prior: dict, known: dict, refs: dict) -> dict:
    old=indexed(prior,pe_only=True);new=indexed(inv,pe_only=True)
    old[inv['entry'].lower()]=old.pop(prior['entry'].lower())
    old[inv['entry'].lower()]={**old[inv['entry'].lower()],'path':inv['entry']}
    require(set(old)==set(new), 'Current full PE path set differs from r152 (see actual graph)')
    expected={x['path'].lower():x for x in known['observations']['observed_pe_identities']}
    drift=[]
    for key, x in expected.items():
        y=new[key]
        if (x['sha256'],x['bytes'])==(y['sha256'],y['bytes']):continue
        base=PurePosixPath(key).name
        require(key==f'_internal/{base}' and base in ROOT_NAMES and y['sha256']==refs[base]['sha256'], f'Unexpected exact r160 PE change: {x["path"]}')
        drift.append({'path':y['path'],'r160_sha256':x['sha256'],'current_sha256':y['sha256'],'scope':'already matches selected exact r161 root REDIST'})
    return {'full_pe_paths':len(new),'r160_identities_checked':len(expected),'allowed_known_root_reference_drift':drift,'former_50_actual_pe_paths':[{k:v for k,v in new[x['path'].lower() if x['path']!=prior['entry'] else inv['entry'].lower()].items()} for x in known['observations']['unavailable_pe_paths']], 'pe_differences_from_r152':[{'path':new[k]['path'],'r152_sha256':old[k]['sha256'],'current_sha256':new[k]['sha256']} for k in sorted(new) if new[k]['sha256']!=old[k]['sha256']]}


def alias_consumers(rows: list[dict]) -> dict:
    result={}
    for r in rows:
        for i in r['imports']:
            if i['name'] in ALIASES:
                require(i['type']=='normal' and r['path'] not in result, 'Unexpected alias descriptor')
                result[r['path']]=i['name']
    return result


def replace_alias(data: bytes, e: dict, pefile) -> bytes:
    require(digest(data)==e['before_sha256'], f'Unexpected exact alias consumer: {e["path"]}')
    with pefile.PE(data=data,fast_load=True) as pe:
        original=ordinary_delay(pe)
        require(not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size and not pe.OPTIONAL_HEADER.DATA_DIRECTORY[11].Size, 'Signed or bound alias consumer')
        found=[x for x in pe.DIRECTORY_ENTRY_IMPORT if x.dll.decode('ascii').lower()==e['old_import']]
        require(len(found)==1 and found[0].struct.TimeDateStamp==0, 'Unreviewed alias descriptor')
        entry=found[0];offset=pe.get_offset_from_rva(entry.struct.Name);old=entry.dll
        require(offset==e['import_name_offset'] and len(old)==e['original_name_bytes'] and data[offset:offset+len(old)+1]==old+b'\0', 'Alias offset/bytes changed')
        target=e['new_import'].encode('ascii');require(len(target)<=len(old),'Alias target too long')
        changed=data[:offset]+target.ljust(len(old),b'\0')+data[offset+len(old):]
        require(sum(x!=y for x,y in zip(old,target.ljust(len(old),b'\0')))==e['changed_bytes'], 'Alias byte delta changed')
    with pefile.PE(data=changed,fast_load=True) as pe:
        expected=sorted([{**r,'name':e['new_import']} if r['type']=='normal' and r['name']==e['old_import'] else r for r in original],key=lambda x:(x['type'],x['name'],x['symbols']))
        require(ordinary_delay(pe)==expected,'Unexpected import/delay symbol change')
    require(len(changed)==len(data) and digest(changed)==e['hypothetical_after_sha256'], 'Unexpected alias post-edit bytes')
    require(not alias_hits(changed), 'Unresolved old DLL alias within edited PE')
    return changed


def alias_hits(data: bytes) -> list[str]:
    d=data.lower()
    return [n for n in ALIASES if n.encode('ascii') in d or n.encode('utf-16le') in d]


def record_rows(path: str, data: bytes, providers: dict) -> list[str]:
    """Only exact original wheel RECORD aliases may remain as historical metadata."""
    p=PurePosixPath(path)
    require(p.name=='RECORD' and p.parent.parent==PurePosixPath('_internal') and p.parent.name.endswith('.dist-info'), f'Unresolved alias outside wheel historical RECORD: {path}')
    distribution=p.parent.name.split('-',1)[0].lower()
    result=[]
    for row in csv.reader(io.StringIO(data.decode('utf-8'),newline=''),strict=True):
        require(len(row)==3, f'Invalid RECORD: {path}')
        if not any(n in field.lower() for n in ALIASES for field in row):continue
        require(not any(n in field.lower() for n in ALIASES for field in row[1:]), 'Alias in RECORD hash/size column')
        rel=row[0].lower();provider=providers.get('_internal/'+rel)
        require(provider is not None and PurePosixPath(rel).parent.name==distribution+'.libs', f'Unreviewed wheel RECORD alias row: {row[0]}')
        expected='sha256='+base64.urlsafe_b64encode(bytes.fromhex(provider['sha256'])).decode('ascii').rstrip('=')
        require(row[1]==expected and row[2]==str(provider['bytes']), f'Unexpected historical RECORD provenance: {row[0]}')
        result.append(row[0])
    require(bool(result),'No reviewed literal alias rows')
    return result


def source_leads(lock: Path, source: Path) -> list[dict]:
    entries=lock_entries(lock);found=[];observed=set()
    def scan(dist,rel,path):
        b=path.read_bytes()
        for i,line in enumerate(b.splitlines(),1):
            names=sorted({m.group().decode('ascii').lower() for m in NAMED_DLL.finditer(line)})
            if names:
                require(not any(n in ALIASES for n in names), f'Dynamic alias spelling in exact source: {dist}/{rel}:{i}')
                found.append({'distribution':dist,'path':rel,'line':i,'sha256':digest(b),'names':names})
    for d in md.distributions():
        name=re.sub(r'[-_.]+','-',d.metadata['Name']).lower()
        if name not in entries:continue
        require(name not in observed and d.version==entries[name][0], 'Source scan lock mismatch');observed.add(name)
        for f in d.files or ():
            p=PurePosixPath(f.as_posix())
            if p.suffix.lower() not in {'.py','.pyi'} or p.is_absolute() or '..' in p.parts:continue
            file=Path(d.locate_file(f))
            if file.is_file():scan(name,p.as_posix(),file)
    require(observed==set(entries),'Missing runtime source distributions')
    for p in source.rglob('*.py'):
        scan('TransTools-pinned',p.relative_to(source).as_posix(),p)
    return found


def target_requirements(rows: list[dict], ref_module, providers: dict, system) -> dict:
    required={};consumers={};optional=[]
    for r in rows:
        for i in r['imports']:
            name=i['name']
            if name=='tbb12.dll':
                require(r['path']==TBB_PATH and i['type']=='normal' and len(i['symbols'])==21,'Unexpected TBB consumer');optional.append({'path':r['path'],'symbols':i['symbols']});continue
            target=ALIASES.get(name,name)
            if not (CRT_NAME.fullmatch(target) or target=='ucrtbase.dll' or target.startswith(('api-ms-win-','ext-ms-win-'))):continue
            require(target in providers or ref_module.is_system_name(target),f'Unreviewed runtime dependency name: {name}')
            required.setdefault(target,set()).update(i['symbols'])
            consumers.setdefault(target,set()).add(r['path'])
    # The current-host system lookup is intentionally not an installed/minimum-OS claim.
    checked={}
    for name,symbols in sorted(required.items()):
        checked[name]={'consumers':len(consumers[name]),'symbols':len(symbols),'checks':[]}
        for s in sorted(symbols):checked[name]['checks'].append(ref_module.resolve_symbol(name,s,providers,system))
    return {'required':checked,'optional_tbb':optional}


def stage_one(root: Path, entry: str, dest: Path, evidence: Path, label: str, prior: dict, known: dict, ref: dict, refs: dict, providers: dict, ref_module, system, pefile) -> None:
    before_file=evidence/f'{label}-crt-before-inventory.json';inventory(root,entry,before_file);before=json.loads(before_file.read_text('utf-8'))
    rows=graph(root,before,pefile);write_json(evidence/f'{label}-crt-before-graph.json',rows)
    baseline=check_baseline(before,rows,prior,known,refs)
    reviewed={e['path']:e for e in ref['in_memory_alias_feasibility']['rows']}
    require(alias_consumers(rows)=={p:e['old_import'] for p,e in reviewed.items()}, 'Unreviewed alias consumer set')
    old=indexed(prior,pe_only=True);current=indexed(before,pe_only=True)
    alias_providers={k:x for k,x in old.items() if PurePosixPath(k).name in ALIASES}
    require(len(alias_providers)==3 and {k for k in current if PurePosixPath(k).name in ALIASES}==set(alias_providers),'Unreviewed alias provider set')
    nested={k:x for k,x in old.items() if k.startswith('_internal/sklearn/.libs/') and PurePosixPath(k).name in ROOT_NAMES}
    require(set(nested)=={'_internal/sklearn/.libs/msvcp140.dll','_internal/sklearn/.libs/vcomp140.dll'}, 'Unexpected nested preload paths')
    roots={k:x for k,x in old.items() if k==f'_internal/{PurePosixPath(k).name}' and PurePosixPath(k).name in ROOT_NAMES}
    require(len(roots)==4,'Unexpected root runtime paths')
    actual_runtime={k for k in current if CRT_NAME.fullmatch(PurePosixPath(k).name)}
    require(actual_runtime==set(alias_providers)|set(nested)|set(roots), 'Unexpected CRT payload entries')
    for k,x in alias_providers.items():require(current[k]['sha256']==x['sha256'],'Alias provider bytes differ')
    for k,x in nested.items():require(current[k]['sha256']==refs[PurePosixPath(k).name]['sha256'],'Nested sklearn REDIST bytes differ')
    for k,x in roots.items():require(current[k]['sha256'] in {x['sha256'],refs[PurePosixPath(k).name]['sha256']},'Root runtime is neither original nor selected reference')
    baseline_targets=target_requirements(rows,ref_module,providers,system)
    write_json(evidence/f'{label}-crt-baseline-targets.json',{'baseline':baseline,'target_checks':baseline_targets})
    require(not dest.exists() and not dest.is_relative_to(root) and not root.is_relative_to(dest),'Unsafe staging directory')
    shutil.copytree(root,dest)
    for p,e in reviewed.items():
        file=dest/p;file.write_bytes(replace_alias(file.read_bytes(),e,pefile))
    for k in alias_providers:(dest/current[k]['path']).unlink()
    for k in roots:
        name=PurePosixPath(k).name
        target=dest/current[k]['path'];target.write_bytes(refs[name]['data']);require(sha(target)==refs[name]['sha256'],'REDIST copy changed')
    residual=[]
    for p in dest.rglob('*'):
        if not p.is_file():continue
        data=p.read_bytes()
        if alias_hits(data):
            rel=p.relative_to(dest).as_posix();residual.append({'path':rel,'sha256':digest(data),'original_alias_rows':record_rows(rel,data,alias_providers)})
    after_file=evidence/f'{label}-crt-after-inventory.json';inventory(dest,entry,after_file);after=json.loads(after_file.read_text('utf-8'));diff=compare(before,after)
    expected_changed={p.lower() for p in reviewed}|{k for k in roots if current[k]['sha256']!=refs[PurePosixPath(k).name]['sha256']}
    require(not diff['added'] and {x['path'].lower() for x in diff['removed']}==set(alias_providers) and {x['after']['path'].lower() for x in diff['changed']}==expected_changed,'Unexpected staged payload delta')
    require(after['pe_count']==before['pe_count']-3 and after['file_count']==before['file_count']-3, 'Unexpected staged file/PE count')
    staged_rows=graph(dest,after,pefile);write_json(evidence/f'{label}-crt-after-graph.json',staged_rows)
    require(not alias_consumers(staged_rows), 'Alias imports remain in staged graph')
    after_targets=target_requirements(staged_rows,ref_module,providers,system)
    # Full target symbol coverage is checked against the exact selected reference/host;
    # old and new CRT providers have different own imports, so don't assume equal graph.
    recheck=evidence/f'{label}-crt-original-recheck.json';inventory(root,entry,recheck);original_diff=compare(before,json.loads(recheck.read_text('utf-8')))
    require(not any(original_diff.values()),'Original frozen directory changed')
    write_json(evidence/f'{label}-crt-stage-result.json',{'scope':'CRT-only temporary copy; UCRT/API-set and optional TBB payload unchanged; host-only OS coverage; not production or installed acceptance','before_files':before['file_count'],'before_pe':before['pe_count'],'after_files':after['file_count'],'after_pe':after['pe_count'],'diff':diff,'nested_unchanged':sorted(nested),'historical_records':residual,'target_checks':after_targets,'original_unchanged':True})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('hub','baseline','staging','evidence','selection','runtime_lock','app_source'):p.add_argument(arg,type=Path)
    args=p.parse_args();hub=args.hub.resolve();evidence=args.evidence.resolve();baseline=args.baseline.resolve();staging=args.staging.resolve()
    require(not staging.exists(),'Staging must not exist');staging.mkdir()
    sys.path.insert(0,str(hub/'preflight/TransToolsCRT'));import review_reference as ref_module
    import pefile
    prior,known,ref=load_basis(hub/'docs/evidence')
    selected=json.loads(args.selection.read_text('utf-8-sig'));expected={x['name']:x for x in ref['reference_identities']}
    require(set(expected)==ROOT_NAMES and len(selected['records'])==4 and {r['name'] for r in selected['records']}==ROOT_NAMES,'Unexpected reference selection')
    refs={};providers={}
    for r in selected['records']:
        name=r['name'];require(r['sha256']==expected[name]['sha256'] and r['bytes']==expected[name]['bytes'] and r['file_version']==expected[name]['file_version'],'Selected reference differs from verified r161 bytes; review drift')
        data=ref_module.validate_record(r,selected['redist_directory']);refs[name]={**r,'data':data};providers[name]=ref_module.parse_pe(data,pefile)
    write_json(evidence/'crt-source-name-leads.json',source_leads(args.runtime_lock,args.app_source))
    write_json(evidence/'crt-selected-reference.json',{'redist_directory':selected['redist_directory'],'records':[{k:v for k,v in r.items() if k!='local_path'} for r in selected['records']]})
    system=ref_module.SystemResolver()
    try:
        for name,label in [('TransTools','app'),('TransToolsProbe','probe')]:
            stage_one(baseline/name,name+'.exe',staging/name,evidence,label,prior,known,ref,refs,providers,ref_module,system,pefile)
    finally:system.close()


if __name__=='__main__':main()
