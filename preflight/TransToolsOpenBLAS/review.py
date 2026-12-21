"""Static PE/ABI and linker map gate for the isolated LP64 candidate."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

from prepare import require, file_sha, sha, write_json

WHEEL_SHA = 'c45f36fbfd6a20245c4a0dc18ef95ed4557e28089736c6aa51b40f8bb9a3405f'
WHEEL_SIZE = 7092522
DLL_MEMBER = 'scipy_openblas32/lib/libscipy_openblas.dll'
DLL_SHA = '197ee2fc9b4d071f7e048078cac741151a6585d871061cf5f88c0c73e31963a5'
DLL_SIZE = 20262912
REQ_SHA = '1a1589d4f3f3718e45ebe9c7d175648e17a61dbcb5ff0dc2fc38e4bdfffff32c'


def extract_baseline(wheel, output):
    require(wheel.stat().st_size == WHEEL_SIZE and file_sha(wheel) == WHEEL_SHA, 'Unexpected original wheel')
    with zipfile.ZipFile(wheel) as z:
        require(z.testzip() is None and z.namelist().count(DLL_MEMBER) == 1, 'Invalid original wheel')
        data = z.read(DLL_MEMBER)
    require(len(data) == DLL_SIZE and sha(data) == DLL_SHA, 'Unexpected historical DLL')
    with output.open('xb') as f:
        f.write(data)


def pe_report(path):
    import pefile
    data = path.read_bytes()
    with pefile.PE(data=data, fast_load=True, max_symbol_exports=16384) as pe:
        require(pe.FILE_HEADER.Machine == 0x8664 and pe.OPTIONAL_HEADER.Magic == 0x20b and
                bool(pe.FILE_HEADER.Characteristics & 0x2000), 'Expected x64 PE DLL')
        pe.parse_data_directories(directories=[0, 1, 13])
        exports = getattr(pe, 'DIRECTORY_ENTRY_EXPORT', None)
        require(exports is not None, 'Missing export table')
        named = {}
        unnamed = []
        for symbol in exports.symbols:
            if symbol.name is None:
                unnamed.append(symbol.ordinal)
                continue
            name = symbol.name.decode('ascii')
            require(name not in named, 'Duplicate export name')
            named[name] = {'ordinal': symbol.ordinal,
                           'forwarder': symbol.forwarder.decode('ascii') if symbol.forwarder else None}
        require(len(named) == exports.struct.NumberOfNames and len(named)+len(unnamed) >= exports.struct.NumberOfFunctions, 'Incomplete export enumeration')
        def imports(attr, index):
            rows = []
            for dll in getattr(pe, attr, []):
                rows.append({'dll': dll.dll.decode('ascii').lower(),
                             'symbols': sorted({x.name.decode('ascii') if x.name else f'#{x.ordinal}'
                                                for x in dll.imports})})
            require(not pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].VirtualAddress or rows, 'Unparsed import directory')
            return rows
        normal = imports('DIRECTORY_ENTRY_IMPORT', 1)
        delay = imports('DIRECTORY_ENTRY_DELAY_IMPORT', 13)
        warnings = pe.get_warnings()
        require(not any('import' in w.lower() or 'export' in w.lower() for w in warnings),
                'PE import/export parser warning')
        return {'sha256': sha(data), 'bytes': len(data), 'machine': 'x64',
                'named_exports': named, 'unnamed_export_ordinals': sorted(unnamed),
                'normal_imports': normal, 'delay_imports': delay,
                'warnings': warnings}


def parse_map(text):
    # GNU ld map distinguishes inclusion records from all later mentions;
    # garbage collection means even inclusion != proof every byte survives.
    header = 'Archive member included to satisfy reference by file (symbol)'
    require(text.count(header) == 1, 'Missing or ambiguous archive inclusion table')
    tail = text.split(header, 1)[1]
    endings = re.compile(r'^\s*(?:Allocating common symbols|Discarded input sections|Memory Configuration|Linker script and memory map|Merging program properties|As-needed library included to satisfy reference by file)', re.M)
    end = endings.search(tail)
    require(end is not None, 'Cannot delimit archive inclusion table')
    pattern = re.compile(r'([^\s()]+\.a)\(([^()\r\n]+)\)', re.I)
    def rows(s):
        return sorted({(name.replace('\\', '/'), member) for name, member in pattern.findall(s)})
    included = rows(tail[:end.start()])
    mentions = rows(text)
    require(bool(included), 'Empty archive inclusion table')
    def grouped(xs):
        result = defaultdict(list)
        for path, member in xs:
            result[path].append(member)
        return [{'path': path, 'basename': PurePosixPath(path).name, 'count': len(members), 'members': members}
                for path, members in sorted(result.items())]
    inc, all_refs = grouped(included), grouped(mentions)
    return {'inclusion_table': inc, 'all_map_archive_references': all_refs,
            'included_pair_count': len(included), 'all_reference_pair_count': len(mentions),
            'quadmath_member_mentions': len(re.findall(r'libquadmath\.a\(', text, re.I)),
            'included_libgfortran': any(r['basename'].lower() == 'libgfortran.a' for r in inc),
            'scope': 'Archive inclusion records and all map references; discarded sections may mean not all included bytes survived.'}


def validate_abi(original, candidate, required):
    a=original['named_exports']; b=candidate['named_exports']
    diff={'missing_original_named_exports':sorted(set(a)-set(b)),
          'additional_candidate_named_exports':sorted(set(b)-set(a)),
          'missing_original_required_exports':sorted(set(required)-set(a)),
          'missing_candidate_required_exports':sorted(set(required)-set(b)),
          'candidate_required_forwarders':sorted(s for s in required if s in b and b[s]['forwarder'] is not None),
          'different_shared_export_ordinals':sum(a[n]['ordinal']!=b[n]['ordinal'] for n in set(a)&set(b)),
          'new_import_dlls':sorted({x['dll'] for x in candidate['normal_imports']}-{x['dll'] for x in original['normal_imports']}),
          'candidate_delay_imports':candidate['delay_imports']}
    passed=(len(a)==9547 and all(not diff[k] for k in ('missing_original_named_exports','additional_candidate_named_exports',
             'missing_original_required_exports','missing_candidate_required_exports','candidate_required_forwarders',
             'new_import_dlls','candidate_delay_imports')) and not original['delay_imports'])
    return passed, diff


def review(baseline, candidate, requirements, evidence):
    raw = requirements.read_bytes().replace(b'\r\n', b'\n')
    require(sha(raw) == REQ_SHA, 'Unreviewed r163 SciPy import names')
    req = json.loads(raw)
    names = req['required_exports']
    require(req['consumer_count']==15 and len(set(names))==len(names)==1644 and
            not any(x.startswith('#') for x in names), 'Unexpected r163 import scope')
    require(file_sha(baseline) == DLL_SHA, 'Original DLL changed after extraction')
    old, new = pe_report(baseline), pe_report(candidate)
    passed, delta = validate_abi(old, new, names)
    report = {'baseline': old, 'candidate': new, 'r163_consumer_count':15,
              'r163_required_names':1644, 'r163_required_exports_sha256':REQ_SHA,
              'named_export_sets_exact':set(old['named_exports'])==set(new['named_exports']),
              'differences':delta, 'passed':passed}
    write_json(evidence/'abi-review.json', report)
    map_path=evidence/'output.map'
    map_data=map_path.read_bytes()
    map_result=parse_map(map_data.decode('utf-8'))
    map_result.update({'map_bytes':len(map_data),'map_sha256':sha(map_data)})
    write_json(evidence/'map-review.json',map_result)
    require(map_result['quadmath_member_mentions']==0, 'Unexpected libquadmath.a member reference')
    require(map_result['included_libgfortran'], 'Expected actual libgfortran.a inclusion records')
    require(passed, 'LP64 named ABI/import requirements changed; inspect report')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('extract')
    p.add_argument('wheel',type=Path);p.add_argument('output',type=Path)
    p=sub.add_parser('review')
    for name in ('baseline','candidate','requirements','evidence'):p.add_argument(name,type=Path)
    a=parser.parse_args()
    if a.command=='extract':extract_baseline(a.wheel,a.output)
    else:review(a.baseline,a.candidate,a.requirements,a.evidence)


if __name__=='__main__':main()
