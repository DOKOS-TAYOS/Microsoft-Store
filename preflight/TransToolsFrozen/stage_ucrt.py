"""Third disposable current-host stage: remove exactly reviewed UCRT/API-set bytes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sys

from stage_crt import (compare, graph, indexed, require, target_requirements, write_json,
                       ROOT_NAMES, digest)
from inspect_freeze import inventory

R162_BLOB='da10285ce4be43e4acf568bbe996f76b7ab8570e'


def reviewed_removals(summary: dict) -> dict:
    def get(label):
        rows=summary[label]['former_50_actual_pe_paths']
        chosen={r['path'].lower():r for r in rows if
                PurePosixPath(r['path']).name.lower()=='ucrtbase.dll'
                or PurePosixPath(r['path']).name.lower().startswith('api-ms-win-')}
        require(len(chosen)==44 and all(k.startswith('_internal/') and k.count('/')==1
                and r['machine']=='x64' and k.endswith('.dll') for k,r in chosen.items()),
                'Unexpected r162 UCRT/API-set path set')
        return chosen
    a,b=get('app'),get('probe')
    require(a==b and '_internal/ucrtbase.dll' in a,'r162 app/probe UCRT identity disagreement')
    return a


def verify_removals(inv: dict, reviewed: dict) -> None:
    actual={k:r for k,r in indexed(inv).items() if
            PurePosixPath(k).name=='ucrtbase.dll' or PurePosixPath(k).name.startswith(('api-ms-win-','ext-ms-win-'))}
    require(actual==reviewed,'UCRT/API-set candidate inventory differs from exact reviewed r162 bytes')


def stage_one(root, entry, dest, evidence, label, reviewed, ref_module, system, pefile):
    before_path=evidence/f'{label}-crt-after-inventory.json'
    before=json.loads(before_path.read_text('utf-8'))
    require(before['file_count']==2551 and before['pe_count']==326 and before['pe_architectures']=={'x64':326},'Unexpected preceding VC145 stage')
    verify_removals(before,reviewed)
    recheck=evidence/f'{label}-ucrt-input-recheck.json'
    inventory(root,entry,recheck)
    require(not any(compare(before,json.loads(recheck.read_text('utf-8'))).values()),'Current preceding VC145 stage changed')
    require(not dest.exists() and not dest.is_relative_to(root) and not root.is_relative_to(dest),'Unsafe staging directory')
    shutil.copytree(root,dest)
    for r in reviewed.values():
        path=dest/r['path'];data=path.read_bytes()
        require(len(data)==r['bytes'] and digest(data)==r['sha256'],'Reviewed UCRT input changed')
        path.unlink()
    after_path=evidence/f'{label}-ucrt-after-inventory.json';inventory(dest,entry,after_path)
    after=json.loads(after_path.read_text('utf-8'))
    delta=compare(before,after)
    require(not delta['added'] and not delta['changed'] and {r['path'].lower():r for r in delta['removed']}==reviewed,'Unexpected UCRT-only path/hash delta')
    require(after['file_count']==2507 and after['pe_count']==282 and after['pe_architectures']=={'x64':282},'Unexpected UCRT-pruned counts')
    rows=graph(dest,after,pefile)
    write_json(evidence/f'{label}-ucrt-after-graph.json',rows)
    providers={}
    for name in ROOT_NAMES:
        p=indexed(after)[f'_internal/{name}'];providers[name]=ref_module.parse_pe((dest/p['path']).read_bytes(),pefile)
    checks=target_requirements(rows,ref_module,providers,system)
    recheck=evidence/f'{label}-ucrt-input-final-recheck.json';inventory(root,entry,recheck)
    require(not any(compare(before,json.loads(recheck.read_text('utf-8'))).values()),'Preceding VC145 stage was altered')
    write_json(evidence/f'{label}-ucrt-stage-result.json',{
        'scope':'Current-host UCRT/API-set removal only from disposable VC145 stage; not minimum OS, installed or production acceptance',
        'before_files':before['file_count'],'before_pe':before['pe_count'],'after_files':after['file_count'],
        'after_pe':after['pe_count'],'diff':delta,'prior_stage_unchanged':True,'target_checks':checks})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for a in ('hub','crt_stage','ucrt_stage','evidence'):parser.add_argument(a,type=Path)
    args=parser.parse_args();hub=args.hub.resolve();before=args.crt_stage.resolve();after=args.ucrt_stage.resolve();evidence=args.evidence.resolve()
    data=(hub/'docs/evidence/tt-r162-crt-frozen-summary.json').read_bytes().replace(b'\r\n',b'\n')
    require(hashlib.sha1(f'blob {len(data)}\0'.encode('ascii')+data).hexdigest()==R162_BLOB,'Unreviewed r162 evidence')
    reviewed=reviewed_removals(json.loads(data))
    require(not after.exists() and not after.is_relative_to(before) and not before.is_relative_to(after),'Unsafe stage root')
    sys.path.insert(0,str(hub/'preflight/TransToolsCRT'))
    import review_reference as ref_module
    import pefile
    after.mkdir()
    system=ref_module.SystemResolver()
    try:
        for name,label in [('TransTools','app'),('TransToolsProbe','probe')]:
            stage_one(before/name,name+'.exe',after/name,evidence,label,reviewed,ref_module,system,pefile)
    finally:system.close()


if __name__=='__main__':main()
