"""Passive, bounded source and wheel verification for the isolated SoXR diagnostic.

This never imports/loads a wheel or executes source, and never modifies a wheel.
Only the explicitly selected fresh diagnostic roots receive bytes.
"""
from __future__ import annotations

import argparse
import base64
import csv
import difflib
import hashlib
import io
import json
import os
import re
import stat
import struct
import tarfile
import zipfile
from email.parser import BytesParser
from pathlib import Path

SDIST_SIZE = 175870
SDIST_SHA = 'e48aa895fe907029c83b0c3b3e711514d99fc70caf5cb30e85f932b797fefeef'
WHEEL_SIZE = 394527
WHEEL_SHA = 'a1e43e0fef9b87e58eddf4b760b0b3d5c23a58e29bf2a16b72f6b0b8880ec02c'
WHEEL_NAME = 'soxr-1.2.0-cp312-abi3-win_amd64.whl'
SOURCE = 'libsoxr/src/soxr.c'
SOURCE_BEFORE = 'd32d67ebb4858d0a90ecb9d891ce16d219ac5c41cdc7a05507374ae87fed160c'
SOURCE_AFTER = 'c353d5e7a62ca34c656fc97de6b1eda02880f23e52fe52c4bce81bc4d680f558'
PATCH_SHA = '65a8fbe84c8c1d268c758aca9542efa196a1b5f60d5a6b6cf52d1ee06efef732'
OLD = b'char const * soxr_engine(soxr_t p)\n{\n  return resampler_id();\n}\n'
MARKER = b'tt-r170-user-recombined-libsoxr'
NEW = b'char const * soxr_engine(soxr_t p)\n{\n  /* Local diagnostic 2026-12-21: metadata-only recombination marker. */\n  (void)p;\n  return "' + MARKER + b'";\n}\n'
LINK = 'libsoxr/inst-check-soxr-lsr'
LINK_TARGET = 'inst-check-soxr'
LINK_TARGET_PATH = 'libsoxr/inst-check-soxr'
LINK_SHA = '92b7e00d0dec30c01458386c7080ec74a5084a1cf4e15a7703fd079bd19b383a'
EXTENSION = 'soxr/soxr_ext.pyd'
EXT_SIZE = 422912
EXT_SHA = 'f3aece0ea1e8ac799c33d98db46026a5be24f8795d5037d009f3ae9f0998314b'
NORMALIZED_SHA = '918ef705fe64480030e07691f8a6b86c8518c30bd385c497360a125c80865b49'
ALIAS = 'msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll'
ALIAS_OFFSET = 398168
PACKAGE = ('soxr/__init__.py', 'soxr/_version.py', EXTENSION, 'soxr/soxr_ext.pyi')
DIST = 'soxr-1.2.0.dist-info/'
NOTICES = tuple(DIST + 'licenses/' + name for name in ('COPYING.LGPL', 'LICENSE-libsoxr.txt', 'LICENSE-PFFFT.txt', 'LICENSE.txt'))
REQUIRED = set(PACKAGE + NOTICES + tuple(DIST + n for n in ('METADATA', 'RECORD', 'WHEEL')))
# Source-derived bytes of the four upstream notices and the untouched Python wrapper.
# A locally built wheel is not delvewheel-repaired and must retain these LF bytes.
SOURCE_MEMBER_PINS = {
    DIST + 'licenses/COPYING.LGPL': '20e50fe7aae3e56378ebf0417d9de904f55a0e61e4df315333e632a4d3555d95',
    DIST + 'licenses/LICENSE.txt': 'aeeb7bce59a3dcc7bb08a48a2f012f340c6b28ec50cd22f0ad93194a7d254420',
    DIST + 'licenses/LICENSE-PFFFT.txt': 'a9f3d236f3c14a41a1293f176d4c7c46d85404403417fcb8df6d6c9707104e42',
    DIST + 'licenses/LICENSE-libsoxr.txt': 'dc98676341fdcd29d9f279c9679d6a75288785b174ded8d1b2e316c366166135',
    'soxr/__init__.py': '55447506895080a51ed67efcad3b86ec1789b682c5d2a47343f86e3997dd5e8c',
}
GENERATED_SOURCE = {'src/csoxr_ver_vcs.cpp', 'src/soxr/_version.py'}
MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_ENTRIES = 20000
RESERVED = re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)', re.I)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(data):
    return {'bytes': len(data), 'sha256': sha(data)}


def regular(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
            f'not a non-reparse regular file: {path.name}')
    return info


def file_bytes(path, limit=MAX_FILE):
    size = regular(path).st_size
    require(size <= limit, f'file too large: {path.name}')
    with path.open('rb') as f:
        data = f.read(limit + 1)
    require(len(data) == size, f'file changed or oversized: {path.name}')
    return data


def exact(path, size, digest):
    data = file_bytes(path, size)
    require(len(data) == size and sha(data) == digest, f'pin mismatch: {path.name}')
    return data


def safe_name(name):
    require(isinstance(name, str) and 0 < len(name) <= 512 and name.isascii(), 'unsafe path length/encoding')
    require(not any(c in name for c in ('\\', ':', '\x00', '<', '>', '|', '?', '*', '"')),
            f'unsafe path characters: {name!r}')
    parts = name.split('/')
    require(all(p not in ('', '.', '..') and not p.endswith(('.', ' ')) and not RESERVED.match(p) and not any(ord(c) < 32 for c in p) for p in parts),
            f'unsafe path segments: {name!r}')
    return name


def path_registry(paths, directories=()):
    """Detect case aliases, duplicates, and file/directory conflicts on Windows."""
    names = {}
    files = set()
    dirs = set()
    for name in directories:
        safe_name(name)
        require(name not in dirs, f'duplicate explicit directory: {name}')
        dirs.add(name)
    for name in paths:
        safe_name(name)
        require(name not in files, f'duplicate file: {name}')
        files.add(name)
    for name in sorted(files | dirs):
        parts = name.split('/')
        for count in range(1, len(parts)+1):
            part = '/'.join(parts[:count])
            previous = names.setdefault(part.casefold(), part)
            require(previous == part, f'case-colliding paths: {previous}, {part}')
            require(not (count < len(parts) and part in files), f'file as parent directory: {part}')
    require(not files & dirs, 'file/directory path collision')


def fresh_root(root):
    # A caller-controlled root must be new; all materialized members are relative.
    require(not root.exists() and not root.is_symlink(), 'output root already exists')
    require(root.parent.is_dir() and not root.parent.is_symlink(), 'output parent must be an existing directory')
    root.mkdir(exist_ok=False)


def write_files(root, files):
    path_registry(files)
    fresh_root(root)
    for name, data in sorted(files.items()):
        dest = root.joinpath(*name.split('/'))
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(data)


def save_report(path, data):
    # Report data is relative and contains no source bytes or machine-specific paths.
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, sort_keys=True, indent=2)
        f.write('\n')


def source_files(sdist):
    pinned = exact(sdist, SDIST_SIZE, SDIST_SHA)
    files = {}
    links = []
    names = []
    total = 0
    with tarfile.open(fileobj=io.BytesIO(pinned), mode='r:gz') as archive:
        for member in archive:
            require(len(names) < 168, 'unexpected additional tar member')
            prefix = 'soxr-1.2.0/'
            require(member.name.startswith(prefix), 'unexpected tar prefix')
            path = safe_name(member.name[len(prefix):])
            names.append(path)
            if member.issym():
                require(path == LINK and member.linkname == LINK_TARGET and member.size == 0,
                        'unexpected tar symlink')
                links.append(path)
                continue
            require(member.type == tarfile.REGTYPE and 0 <= member.size <= 1024*1024,
                    f'unsupported or oversized tar member: {path}')
            total += member.size
            require(total <= 671815, 'tar material size exceeds exact known bound')
            source = archive.extractfile(member)
            require(source is not None, f'missing member data: {path}')
            data = source.read(member.size + 1)
            require(len(data) == member.size, f'truncated tar member: {path}')
            require(path not in files, 'duplicate tar member')
            files[path] = data
    path_registry(names)
    require(len(files) == 167 and total == 671815 and links == [LINK], 'unexpected tar member roster')
    require(sha(files[LINK_TARGET_PATH]) == LINK_SHA, 'known link target does not match pin')
    files[LINK] = files[LINK_TARGET_PATH]
    return files


def patched(data):
    require(sha(data) == SOURCE_BEFORE and data.count(OLD) == 1, 'source or exact patch context mismatch')
    result = data.replace(OLD, NEW, 1)
    require(sha(result) == SOURCE_AFTER, 'patch result does not match pin')
    patch = b''.join(difflib.diff_bytes(difflib.unified_diff, data.splitlines(keepends=True), result.splitlines(keepends=True), fromfile=b'a/libsoxr/src/soxr.c', tofile=b'b/libsoxr/src/soxr.c', n=3))
    require(sha(patch) == PATCH_SHA, 'patch representation does not match pin')
    return result


def roster(files):
    return {name: identity(data) for name, data in sorted(files.items())}


def prepare(sdist, root, variant):
    files = source_files(sdist)
    changed = patched(files[SOURCE])
    if variant == 'marker':
        files[SOURCE] = changed
    write_files(root, files)
    return {
        'scope': 'isolated non-distribution source preparation; exact pinned sdist',
        'variant': variant, 'sdist': {'bytes': SDIST_SIZE, 'sha256': SDIST_SHA},
        'files': roster(files), 'materialized_symlink': {'path': LINK, 'relative_target': LINK_TARGET, 'sha256': LINK_SHA},
        'patch': {'applied': variant == 'marker', 'path': SOURCE, 'before_sha256': SOURCE_BEFORE,
                  'after_sha256': SOURCE_AFTER, 'patch_sha256': PATCH_SHA},
    }


def tree_roster(root):
    require(root.is_dir() and not root.is_symlink(), 'expected an existing ordinary directory')
    require(not getattr(root.lstat(), 'st_file_attributes', 0) & 0x400, 'reparse-point source root')
    files = {}
    dirs = []
    total = 0
    for current, subdirs, names in os.walk(root, followlinks=False):
        for dirname in subdirs:
            p = Path(current, dirname)
            st = p.lstat()
            require(stat.S_ISDIR(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & 0x400, 'nonregular source directory')
            dirs.append(p.relative_to(root).as_posix())
        for name in names:
            p = Path(current, name)
            rel = safe_name(p.relative_to(root).as_posix())
            require(len(files) < MAX_ENTRIES, 'excessive tree entries')
            size = regular(p).st_size
            total += size
            require(size <= MAX_FILE and total <= MAX_TOTAL, 'tree exceeds passive bounds')
            digest = hashlib.sha256()
            read = 0
            with p.open('rb') as f:
                for block in iter(lambda: f.read(1024*1024), b''):
                    read += len(block)
                    require(read <= size, 'file grew during hashing')
                    digest.update(block)
            require(read == size, 'file changed during hashing')
            files[rel] = {'bytes': size, 'sha256': digest.hexdigest()}
    path_registry(files, dirs)
    return dict(sorted(files.items()))


def compare_sources(baseline, marker):
    base, mod = tree_roster(baseline), tree_roster(marker)
    require(len(base) == len(mod) == 168 and set(base) == set(mod), 'unprepared source tree paths differ')
    changed = sorted(name for name in base if base[name] != mod[name])
    require(changed == [SOURCE], f'unexpected source delta: {changed}')
    require(base[SOURCE]['sha256'] == SOURCE_BEFORE and mod[SOURCE]['sha256'] == SOURCE_AFTER, 'unexpected patched source digests')
    original = file_bytes(baseline / SOURCE)
    require(file_bytes(marker / SOURCE) == patched(original), 'source bytes differ beyond exact patch')
    return {'scope': 'pre-build materialized trees', 'paths': len(base), 'added': [], 'removed': [],
            'changed': {SOURCE: {'baseline': base[SOURCE], 'marker': mod[SOURCE]}}, 'patch_sha256': PATCH_SHA}


def materials(root, prepared_report):
    prior = json.loads(file_bytes(prepared_report, 256*1024))
    require(prior['sdist'] == {'bytes': SDIST_SIZE, 'sha256': SDIST_SHA}, 'preparation report pin mismatch')
    before = prior['files']
    require(len(before) == 168, 'invalid preparation roster')
    path_registry(before)
    require(prior['variant'] in ('baseline', 'marker') and before[SOURCE]['sha256'] == (SOURCE_BEFORE if prior['variant'] == 'baseline' else SOURCE_AFTER), 'invalid preparation source hash')
    after = tree_roster(root)
    missing = sorted(set(before) - set(after))
    changed = sorted(name for name in before.keys() & after.keys() if before[name] != after[name])
    additions = sorted(set(after) - set(before))
    require(not missing and set(changed) <= GENERATED_SOURCE, f'unexpected retained source drift: missing={missing}, changed={changed}')
    require(all(name.startswith('build/') for name in additions), 'new path outside expected build directory')
    configs = {name: after[name] for name in additions if name.endswith(('CMakeCache.txt', 'soxr-config.h', 'build.ninja', 'rules.ninja', 'compile_commands.json', '.vcxproj', 'link.txt'))}
    objects = {name: after[name] for name in additions if name.lower().endswith(('.obj', '.o'))}
    linked = {name: after[name] for name in additions if name.lower().endswith(('.pyd', '.lib', '.a', '.dll', '.exp'))}
    require(any(name.endswith('soxr-config.h') for name in configs) and any(name.endswith('CMakeCache.txt') for name in configs), 'missing retained generated build configuration')
    require(any(name.lower().endswith(('/soxr.c.obj', '/soxr.obj', '/soxr.c.o')) for name in objects), 'missing retained libsoxr source object')
    require(any(name.lower().endswith('.pyd') for name in linked), 'missing retained linked Python extension')
    return {'scope': 'post-build retained source and generated build material identities, not a distributed relink kit',
            'variant': prior['variant'], 'retained_source_count': len(before),
            'generated_source_changes': {name: {'before': before[name], 'after': after[name]} for name in changed},
            'build_files': {name: after[name] for name in additions}, 'configuration_files': configs,
            'object_files': objects, 'linked_files': linked,
            'retained_source_files': {name: after[name] for name in sorted(before)}}


def pe_identity(data):
    """Strict little-endian PE32+ parser: no native libraries or execution."""
    def unpack(fmt, offset):
        n = struct.calcsize(fmt)
        require(isinstance(offset, int) and 0 <= offset <= len(data)-n, 'PE field outside file')
        return struct.unpack_from(fmt, data, offset)

    require(data[:2] == b'MZ', 'not an MZ image')
    pe, = unpack('<I', 0x3c)
    require(pe >= 64 and data[pe:pe+4] == b'PE\x00\x00', 'invalid PE signature')
    machine, count, timestamp, _, _, opt_size, characteristics = unpack('<HHIIIHH', pe+4)
    require(machine == 0x8664 and 1 <= count <= 96 and 112 <= opt_size <= 4096, 'not bounded x64 PE')
    opt = pe+24
    magic, = unpack('<H', opt)
    require(magic == 0x20b and characteristics & 0x2000, 'not PE32+ DLL')
    headers, = unpack('<I', opt+60)
    directory_count, = unpack('<I', opt+108)
    require(directory_count <= (opt_size-112)//8 and 13 < directory_count <= 32, 'unsupported PE directories')
    dirs = [unpack('<II', opt+112+8*i) for i in range(directory_count)]
    sect = opt+opt_size
    require(sect+40*count <= headers <= len(data), 'malformed PE headers')
    sections = []
    for i in range(count):
        _, rva, raw_size, raw = unpack('<IIII', sect+40*i+8)
        require(not raw_size or headers <= raw <= len(data)-raw_size, 'PE section raw bytes outside file')
        if raw_size:
            require(rva >= headers and rva+raw_size <= 0x100000000, 'invalid file-backed RVA')
            sections.append((rva, raw_size, raw))
    for i, (rv, sz, off) in enumerate(sections):
        for rv2, sz2, off2 in sections[:i]:
            require(rv+sz <= rv2 or rv2+sz2 <= rv, 'overlapping PE RVA ranges')
            require(off+sz <= off2 or off2+sz2 <= off, 'overlapping PE raw sections')

    def rva_to_file(rva, size=1):
        require(size > 0 and 0 < rva <= 0xffffffff, 'invalid PE RVA')
        if rva < headers:
            require(rva+size <= headers, 'header RVA crosses boundary')
            return rva
        matches = [raw+rva-start for start,n,raw in sections if start <= rva and rva+size <= start+n]
        require(len(matches) == 1, 'RVA is not unambiguously file-backed')
        return matches[0]

    def cstring(rva, max_bytes=1024):
        start = rva_to_file(rva)
        found = data.find(b'\x00', start, min(start+max_bytes+1, len(data)))
        require(found > start and rva_to_file(rva, found-start+1) == start, 'invalid PE C string')
        raw = data[start:found]
        require(all(32 <= x <= 126 for x in raw), 'non-ASCII PE import string')
        return raw.decode('ascii'), start

    def symbols(rva):
        entries = []
        for i in range(4096):
            pos = rva_to_file(rva+8*i, 8)
            value, = unpack('<Q', pos)
            if value == 0:
                return entries
            if value & (1 << 63):
                require(value & ~((1 << 63) | 0xffff) == 0, 'invalid ordinal import')
                entries.append({'ordinal': value & 0xffff})
            else:
                require(value <= 0xffffffff, 'invalid name import RVA')
                hint, = unpack('<H', rva_to_file(value, 2))
                name, _ = cstring(value+2)
                entries.append({'name': name, 'hint': hint})
        raise ValueError('PE thunk array exceeds bound')

    def parse_directory(index, delayed=False):
        rva,size = dirs[index]
        if rva == size == 0:
            return []
        width = 32 if delayed else 20
        require(rva > 0 and width <= size <= 100000, 'invalid import directory extent')
        start = rva_to_file(rva, size)
        out = []
        names = set()
        for i in range(min(size//width, 512)):
            offset = start+i*width
            values = unpack('<'+'I'*(width//4), offset)
            if not any(values):
                return out
            if delayed:
                attrs, name_rva, hmod, iat, intab, bound, unload, stamp = values
                require(attrs == 1 and intab > 0 and iat > 0, 'unsupported delay descriptor')
                thunk_rva = intab
            else:
                oft, stamp, forward, name_rva, iat = values
                require(iat > 0, 'invalid import descriptor')
                thunk_rva = oft or iat
            name, name_offset = cstring(name_rva, max_bytes=255)
            require(re.fullmatch(r'[A-Za-z0-9._-]+\.dll', name, re.I) is not None, 'invalid import DLL name')
            require(name.casefold() not in names, 'duplicate import DLL name')
            names.add(name.casefold())
            out.append({'name': name, 'name_offset': name_offset, 'descriptor_offset': offset,
                        'descriptor_fields': list(values), 'symbols': symbols(thunk_rva)})
        raise ValueError('missing bounded terminating import descriptor')

    normal = parse_directory(1)
    delay = parse_directory(13, True)
    return {'machine': 'x64', 'machine_hex': '0x8664', 'pe_timestamp': timestamp,
            'certificate_table': list(dirs[4]), 'bound_import_table': list(dirs[11]),
            'imports': [x['name'] for x in normal], 'delay_imports': [x['name'] for x in delay],
            'import_descriptors': normal, 'delay_import_descriptors': delay}


def wheel_files(wheel, variant):
    require(wheel.name == WHEEL_NAME, f'wheel filename must be {WHEEL_NAME}')
    raw = exact(wheel, WHEEL_SIZE, WHEEL_SHA) if variant == 'reference' else file_bytes(wheel, 16*1024*1024)
    files = {}
    dirs = []
    total = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(0 < len(archive.infolist()) <= 64, 'unexpected wheel entry count')
        for entry in archive.infolist():
            # zipfile truncates filename at NUL; check orig_filename as well.
            require(entry.orig_filename == entry.filename and not entry.flag_bits & 1, 'unsafe wheel member')
            name = safe_name(entry.filename.rstrip('/') if entry.is_dir() else entry.filename)
            mode = (entry.external_attr >> 16) & 0xffff
            require(not (entry.external_attr & 0x400), 'reparse-point wheel member')
            if entry.is_dir():
                require(stat.S_IFMT(mode) in (0, stat.S_IFDIR) and entry.file_size == 0, 'invalid wheel directory')
                dirs.append(name)
                continue
            require(stat.S_IFMT(mode) in (0, stat.S_IFREG) and name not in files, 'invalid wheel file type or duplicate')
            require(0 <= entry.file_size <= MAX_FILE, 'oversized wheel member')
            total += entry.file_size
            require(total <= 32*1024*1024, 'oversized decompressed wheel')
            files[name] = archive.read(entry)
            require(len(files[name]) == entry.file_size, 'wheel member size mismatch')
    path_registry(files, dirs)
    expected = REQUIRED | ({'soxr.libs/'+ALIAS, DIST+'DELVEWHEEL'} if variant == 'reference' else set())
    require(set(files) == expected, f'unexpected wheel path roster; missing={sorted(expected-set(files))}, extra={sorted(set(files)-expected)}')
    require(all(any(name.startswith(d+'/') for name in files) for d in dirs), 'empty unexpected wheel directory')
    meta = BytesParser().parsebytes(files[DIST+'METADATA'])
    require(meta.get_all('Name') == ['soxr'] and meta.get_all('Version') == ['1.2.0'] and meta.get_all('License-Expression') == ['LGPL-2.1-or-later'], 'unexpected wheel project metadata')
    whl = BytesParser().parsebytes(files[DIST+'WHEEL'])
    require(whl.get_all('Wheel-Version') == ['1.0'] and whl.get_all('Root-Is-Purelib') == ['false'] and whl.get_all('Tag') == ['cp312-abi3-win_amd64'], 'unexpected wheel tag metadata')
    rows = list(csv.reader(io.StringIO(files[DIST+'RECORD'].decode('utf-8'), newline='')))
    require(len(rows) == len(files), 'wheel RECORD roster mismatch')
    seen = set()
    for row in rows:
        require(len(row) == 3, 'wheel RECORD row arity')
        name, digest, size = row
        require(name in files and name not in seen, 'invalid RECORD path')
        seen.add(name)
        if name == DIST+'RECORD':
            require(not digest and not size, 'wheel RECORD self-entry should be unhashed')
        else:
            actual = base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).rstrip(b'=').decode('ascii')
            require(digest == 'sha256='+actual and size == str(len(files[name])), f'wheel RECORD mismatch: {name}')
    require(seen == set(files), 'wheel RECORD missing a member')
    if variant != 'reference':
        for name, digest in SOURCE_MEMBER_PINS.items():
            require(sha(files[name]) == digest, f'wheel member differs from exact source material: {name}')
    return raw, files


def extension_report(data):
    return {'path': EXTENSION, **identity(data), **pe_identity(data), 'marker_present': MARKER in data,
            'marker_count': data.count(MARKER+b'\x00')}


def inspect(wheel, variant):
    raw, files = wheel_files(wheel, variant)
    ext = extension_report(files[EXTENSION])
    require(ext['marker_present'] == (variant == 'marker') and ((ext['marker_count'] >= 1) if variant == 'marker' else ext['marker_count'] == 0), 'unexpected marker bytes')
    imports = {x.lower() for x in ext['imports'] + ext['delay_imports']}
    if variant == 'reference':
        require(ext['bytes'] == EXT_SIZE and ext['sha256'] == EXT_SHA and ALIAS in imports, 'reference PE identity mismatch')
    else:
        require(ALIAS not in imports and 'msvcp140.dll' in imports and not any('soxr' in x for x in imports), 'new wheel requires unexpected alias or external SoXR library')
    return {'scope': 'passive inspection only; no wheel import/execution/installation', 'variant': variant,
            'wheel_name': wheel.name, 'wheel_sha256': sha(raw), 'wheel_bytes': len(raw),
            'members': roster(files), 'record_verified': True, 'extension': ext}


def normalized_extension(original):
    require(len(original) == EXT_SIZE and sha(original) == EXT_SHA, 'exact reference extension pin failure')
    before = extension_report(original)
    require(not any(before['certificate_table']) and not any(before['bound_import_table']), 'signed or bound reference PE not supported')
    alias = ALIAS.encode('ascii')
    matches = [x for x in before['import_descriptors'] if x['name'].lower() == ALIAS]
    require(len(matches) == 1 and matches[0]['name_offset'] == ALIAS_OFFSET and matches[0]['name'] == ALIAS and matches[0]['descriptor_fields'][1] == 0,
            'reference alias descriptor pin mismatch')
    require(ALIAS not in {x.lower() for x in before['delay_imports']}, 'reference delay alias unexpected')
    require(original.count(alias) == 1 and original[ALIAS_OFFSET:ALIAS_OFFSET+len(alias)+1] == alias+b'\0', 'reference alias span not unique')
    end = ALIAS_OFFSET+len(alias)
    replacement = b'msvcp140.dll'.ljust(len(alias), b'\x00')
    altered = original[:ALIAS_OFFSET]+replacement+original[end:]
    require(len(altered) == EXT_SIZE and sha(altered) == NORMALIZED_SHA and alias not in altered, 'normalized extension identity mismatch')
    after = extension_report(altered)
    expected = json.loads(json.dumps(before))
    expected['imports'] = ['msvcp140.dll' if name == ALIAS else name for name in expected['imports']]
    for imp in expected['import_descriptors']:
        if imp['name'] == ALIAS:
            imp['name'] = 'msvcp140.dll'
    expected['sha256'] = NORMALIZED_SHA
    require(after == expected and altered[:ALIAS_OFFSET] == original[:ALIAS_OFFSET] and altered[end:] == original[end:], 'normalization affected data/imports beyond exact allowed span')
    return altered, before, after


def normalize_reference(wheel, root):
    raw, members = wheel_files(wheel, 'reference')
    normalized, before, after = normalized_extension(members[EXTENSION])
    loose = {name: members[name] for name in PACKAGE}
    loose[EXTENSION] = normalized
    write_files(root, loose)
    return {'scope': 'passive loose reference-package creation only; original wheel unchanged, no vendored DLL materialized',
            'wheel_sha256': sha(raw), 'wheel_bytes': len(raw), 'variant': 'reference-normalized',
            'files': roster(loose), 'original_extension': before, 'extension': after,
            'normalization': {'offset': ALIAS_OFFSET, 'length': len(ALIAS), 'from': ALIAS, 'to': 'msvcp140.dll',
                              'byte_range_exclusive_end': ALIAS_OFFSET+len(ALIAS), 'only_allowed_bytes_changed': True,
                              'original_vendor_alias_materialized': False}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--sdist', type=Path, required=True)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--variant', choices=('baseline', 'marker'), required=True)
    p = sub.add_parser('compare-sources')
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--marker', type=Path, required=True)
    p = sub.add_parser('materials')
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--prepared-report', type=Path, required=True)
    p = sub.add_parser('inspect')
    p.add_argument('--wheel', type=Path, required=True)
    p.add_argument('--variant', choices=('reference', 'baseline', 'marker'), required=True)
    p = sub.add_parser('normalize-reference')
    p.add_argument('--wheel', type=Path, required=True)
    p.add_argument('--root', type=Path, required=True)
    for p in sub.choices.values():
        p.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(argv)
    # No operation can silently overwrite evidence.
    require(not args.report.exists() and not args.report.is_symlink(), 'report path already exists')
    if args.operation == 'prepare':
        report = prepare(args.sdist, args.root, args.variant)
    elif args.operation == 'compare-sources':
        report = compare_sources(args.baseline, args.marker)
    elif args.operation == 'materials':
        report = materials(args.root, args.prepared_report)
    elif args.operation == 'inspect':
        report = inspect(args.wheel, args.variant)
    else:
        report = normalize_reference(args.wheel, args.root)
    save_report(args.report, report)
    print(f'{args.operation}: verified; report {args.report.name}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
