"""Read-only input verification and creation of a disposable LP64 source tree."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path, PurePosixPath
import re
import subprocess

SOURCE_COMMIT = '5ffbf38b41a1fe494d038efcb09cf22f4d527c22'
SOURCE_TREE = 'e516cf1a43009760c60dbf0cb6254c83bb6afa1c'
SOURCE_FILE_COUNT = 12550
RECIPE_COMMIT = '606fd9de93e44edfc20366c9be1a6a2667abdc01'
RECIPE_TREE = '88357b2e68ecdb80e294029af01196c745fe950d'
PATCH_BLOB = '1e4d4aeb2772badd8244399303e583fcfec30941'
PATCH_SHA = 'd77d006b8f58267c2b416738fbd31e1a9e4ff629e82cccf8ca8565de182ecc17'
SCRIPT_BLOB = '5ae3cc36786d544b1fa4e679ca7deca03bde7dfe'
WORKFLOW_BLOB = 'c2b34608aaa48d251281a5cc635316863d97660e'
SOURCE_MAKE_SHA = '2aef9e82d7c5c4c45de15d85bb0805919ec6332127e7438290e36c0af2db485f'
PATCHED_MAKE_SHA = 'a71f8411561f998118ebe65ce17e0e829af21c29fd094a94351603f72c942158'
RTOOLS_SHA = 'a44c6bf6099c5ed18e2feba5dd1fdc4a62a5fd1dc06683e39ca0f0d720af9a6a'
RTOOLS_SIZE = 218808742
RTOOLS_PACKAGES = {'mingw-w64-ucrt-x86_64-gcc': '10.3.0-9804',
                  'mingw-w64-ucrt-x86_64-gcc-fortran': '10.3.0-9804'}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode('ascii')+data).hexdigest()


def write_json(path, data):
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=2, ensure_ascii=True)
        f.write('\n')


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def require_checkout(root, commit, tree):
    require(git(root, 'rev-parse', 'HEAD').decode().strip() == commit, 'Wrong source commit')
    require(git(root, 'rev-parse', 'HEAD^{tree}').decode().strip() == tree, 'Wrong source tree')
    require(not git(root, 'status', '--porcelain', '--untracked-files=all'), 'Unexpected checkout changes')


def recipe_blobs(root):
    require_checkout(root, RECIPE_COMMIT, RECIPE_TREE)
    paths = {'patches-windows/openblas-make-libs.patch': PATCH_BLOB,
             'tools/build_steps_windows.sh': SCRIPT_BLOB,
             '.github/workflows/windows.yml': WORKFLOW_BLOB}
    out = {}
    for path, digest in paths.items():
        data = git(root, 'show', 'HEAD:'+path)
        require(blob(data) == digest, f'Unexpected recipe blob: {path}')
        out[path] = {'git_blob': digest, 'sha256': sha(data)}
    require(out['patches-windows/openblas-make-libs.patch']['sha256'] == PATCH_SHA, 'Unexpected patch bytes')
    require(git(root, 'show', 'HEAD:openblas_commit.txt').strip() == b'v0.3.31-22-g5ffbf38b',
            'Unexpected historical source selector')
    return out


def patch_makefile(data):
    require(sha(data) == SOURCE_MAKE_SHA, 'Unreviewed OpenBLAS Makefile bytes')
    old = b'\t-shared -o ../$(LIBDLLNAME) -Wl,--out-implib,../$(IMPLIBNAME) \\\n'
    new = b'\t-shared -o ../$(LIBDLLNAME) -Wl,-gc-sections -Wl,-s -Wl,-Map,output.map \\\n'
    end = b'\t-Wl,--whole-archive ../$(LIBNAME) -Wl,--no-whole-archive $(FEXTRALIB) $(EXTRALIB)\n'
    require(data.count(old+end) == 1, 'Expected exactly one reviewed link recipe')
    revised = data.replace(old+end, new+end+b'\tdlltool -D $(LIBDLLNAME) -d $(LIBPREFIX).def -l ../$(LIBDLLNAME).a\n')
    require(sha(revised) == PATCHED_MAKE_SHA, 'Unexpected patched bytes')
    return revised


def tree_manifest(root):
    out = {}
    for line in git(root, 'ls-tree', '-r', '-z', '--full-tree', 'HEAD').split(b'\0'):
        if not line:
            continue
        header, name = line.split(b'\t', 1)
        mode, kind, digest = header.decode('ascii').split()
        path = name.decode('utf-8')
        pure = PurePosixPath(path)
        require(kind == 'blob' and mode in ('100644', '100755'),
                f'Unexpected nonregular Git tree member: {path}')
        require(not pure.is_absolute() and '..' not in pure.parts and '\\' not in path, 'Unsafe source path')
        require(path.lower() not in out, 'Case-colliding source paths')
        out[path.lower()] = (path, digest)
    return out


def materialize_tree(source, expected, work, tree):
    """Read raw verified blobs directly, never checkout/archive filters."""
    require(not tree.exists(), 'Source staging already exists')
    tree.mkdir()
    ordered = sorted(expected.values())
    manifest = b''.join(f'{digest}\t{path}\n'.encode('utf-8') for path,digest in ordered)
    requests = work/'source-blob-requests.txt'
    with requests.open('xb') as f:
        for _,digest in ordered:
            f.write(digest.encode('ascii')+b'\n')
    with requests.open('rb') as inputs:
        with subprocess.Popen(['git','-C',str(source),'cat-file','--batch'],
                              stdin=inputs,stdout=subprocess.PIPE) as proc:
            try:
                for path,digest in ordered:
                    header=proc.stdout.readline().decode('ascii').strip().split()
                    require(len(header)==3 and header[:2]==[digest,'blob'], f'Unexpected raw blob: {path}')
                    size=int(header[2])
                    data=proc.stdout.read(size)
                    require(len(data)==size and proc.stdout.read(1)==b'\n' and blob(data)==digest,
                            f'Raw Git blob verification failed: {path}')
                    dest=tree/path
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    with dest.open('xb') as f:f.write(data)
                require(not proc.stdout.read(1), 'Unexpected additional raw blob')
                require(proc.wait()==0, 'Git raw blob retrieval failed')
            except BaseException:
                proc.kill()
                raise
    actual={p.relative_to(tree).as_posix().lower() for p in tree.rglob('*') if p.is_file()}
    require(actual==set(expected), 'Materialized file set differs from Git tree')
    for path,digest in ordered:
        require(blob((tree/path).read_bytes())==digest,f'Materialized bytes differ: {path}')
    return sha(manifest)


def verify_retained_tree(expected, work, tree):
    """Resume only a complete, unpatched raw-blob tree; never rewrite its files."""
    ordered = sorted(expected.values())
    manifest = b''.join(f'{digest}\t{path}\n'.encode('utf-8') for path,digest in ordered)
    requests = b''.join(digest.encode('ascii')+b'\n' for _,digest in ordered)
    require((work/'source-blob-requests.txt').read_bytes() == requests,
            'Retained request list differs from pinned Git tree')

    def check_regular(info, path, directory=False):
        require(not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f'Unexpected reparse point: {path}')
        require((stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode),
                f'Unexpected filesystem member: {path}')

    check_regular(tree.lstat(), tree, directory=True)
    remaining = dict(expected)
    expected_dirs = {str(parent) for path, _ in ordered
                     for parent in PurePosixPath(path).parents if str(parent) != '.'}
    pending = [(tree, '')]
    count = 0
    print(f'Verifying {len(remaining)} retained raw Git blobs (no extraction)', flush=True)
    while pending:
        directory, prefix = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                path = prefix + entry.name
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    check_regular(info, path, directory=True)
                    require(path in expected_dirs, f'Unexpected directory: {path}')
                    pending.append((Path(entry.path), path+'/'))
                    continue
                check_regular(info, path)
                wanted = remaining.pop(path.lower(), None)
                require(wanted is not None and wanted[0] == path, f'Unexpected file: {path}')
                require(blob(Path(entry.path).read_bytes()) == wanted[1],
                        f'Retained raw Git blob differs: {path}')
                count += 1
                if count % 500 == 0:
                    print(f'Verified {count}/{len(expected)} retained blobs', flush=True)
    require(not remaining, f'Missing retained files: {len(remaining)}')
    print(f'Verified all {count} retained blobs', flush=True)
    return sha(manifest)


def prepare_source(source, recipe, work, evidence, *, resume=False):
    require_checkout(source, SOURCE_COMMIT, SOURCE_TREE)
    recipe_report = recipe_blobs(recipe)
    expected = tree_manifest(source)
    require(len(expected)==SOURCE_FILE_COUNT, 'Unexpected exact Git tree file count')
    tree=work/'source'
    require(not (evidence/'source-inputs.json').exists(), 'Source preparation report already exists')
    manifest_sha=(verify_retained_tree(expected,work,tree) if resume else
                  materialize_tree(source,expected,work,tree))
    makefile = tree/'exports/Makefile'
    before = makefile.read_bytes()
    after = patch_makefile(before)
    makefile.write_bytes(after)
    write_json(evidence/'source-inputs.json', {
        'source_commit': SOURCE_COMMIT, 'source_tree': SOURCE_TREE,
        'recipe_commit': RECIPE_COMMIT, 'recipe_tree': RECIPE_TREE,
        'source_files_verified': len(expected), 'raw_git_blob_materialization':True,
        'source_member_manifest_sha256':manifest_sha,
        'resumed_retained_materialization': resume,
        'recipe_blobs': recipe_report, 'modified_only': 'exports/Makefile',
        'original_make_sha256': sha(before), 'patched_make_sha256': sha(after),
        'patch_application': 'Two exact guarded line edits; equals locally reviewed upstream patch application (offset 3, fuzz 1).',
        'scope': 'Candidate recipe, not authenticated original wheel build or production selection.'})


def read_desc(text):
    result = {}
    key = None
    for line in text.splitlines():
        if re.fullmatch(r'%[A-Z0-9_]+%', line):
            key = line[1:-1]
            require(key not in result, 'Duplicate package descriptor field')
            result[key] = []
        elif line:
            require(key is not None, 'Invalid package descriptor')
            result[key].append(line)
    return result


def scalar(fields, key):
    values = fields.get(key, [])
    require(len(values) == 1, f'Missing or ambiguous package field: {key}')
    return values[0]


def verify_package_versions(packages):
    for name, version in RTOOLS_PACKAGES.items():
        require(packages.get(name, {}).get('version') == version, f'Wrong target package: {name}')


def verify_rtools_archive(archive):
    require(archive.stat().st_size == RTOOLS_SIZE and file_sha(archive) == RTOOLS_SHA,
            'Rtools bytes differ from previously observed archive; do not extract or execute')


def toolchain_report(archive, root, evidence):
    verify_rtools_archive(archive)
    db = root/'var/lib/pacman/local'
    require(db.is_dir(), 'Missing historical package database')
    packages = {}
    for desc in sorted(db.glob('*/desc')):
        fields = read_desc(desc.read_text('utf-8'))
        name = scalar(fields, 'NAME')
        require(name not in packages, 'Duplicate package name')
        packages[name] = {'version': scalar(fields, 'VERSION'),
                          'descriptor_sha256': file_sha(desc),
                          'descriptor': fields}
    verify_package_versions(packages)
    wanted = ('ucrt64/bin/gcc.exe', 'ucrt64/bin/gfortran.exe', 'ucrt64/bin/ld.exe',
              'ucrt64/bin/as.exe', 'ucrt64/bin/ar.exe', 'ucrt64/bin/ranlib.exe',
              'ucrt64/bin/dlltool.exe', 'ucrt64/bin/objdump.exe',
              'usr/bin/make.exe', 'usr/bin/bash.exe', 'usr/bin/sha256sum.exe')
    tools = {}
    for path in wanted:
        p = root/path
        require(p.is_file(), f'Historical tool missing: {path}')
        tools[path] = {'bytes': p.stat().st_size, 'sha256': file_sha(p)}
    write_json(evidence/'toolchain-inputs.json', {
        'archive_bytes': archive.stat().st_size, 'archive_sha256': RTOOLS_SHA,
        'archive_hash_basis': 'Publisher-observed r115 archive hash, independently matched here, not an official release digest.',
        'tool_identity': tools, 'package_count': len(packages), 'packages': packages})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('source', 'resume-source'):
        p = sub.add_parser(command)
        for name in ('source','recipe','work','evidence'):
            p.add_argument(name, type=Path)
    p = sub.add_parser('archive')
    p.add_argument('archive', type=Path)
    p = sub.add_parser('toolchain')
    for name in ('archive','root','evidence'):
        p.add_argument(name,type=Path)
    a = parser.parse_args()
    if a.command in ('source', 'resume-source'):
        prepare_source(a.source.resolve(), a.recipe.resolve(), a.work.resolve(), a.evidence.resolve(),
                       resume=a.command == 'resume-source')
    elif a.command == 'archive':
        verify_rtools_archive(a.archive.resolve())
    else:
        toolchain_report(a.archive.resolve(), a.root.resolve(), a.evidence.resolve())


if __name__ == '__main__':
    main()

