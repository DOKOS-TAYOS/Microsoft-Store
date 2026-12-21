"""Read-only scratch verifier for an exact private unsigned TT package.

Does not produce or modify a package. Strict reviewed ZIP/member and base
SHA256 AppxBlockMap subset; actual SDK validation remains mandatory.
"""
from __future__ import annotations

import base64
import hashlib
import re
import stat
import struct
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from final_file_ledger import read_ledger, encode_ledger, hash_regular_file, safe_stat
from manifest_contract import PACKAGE_RESERVED_ROOT, read_contract, render_manifest

METADATA = {"AppxBlockMap.xml", "[Content_Types].xml"}
ESCAPED_ASCII = frozenset(" !#$%&'()+,;=@[]^`{}")
BLOCK_NS = "http://schemas.microsoft.com/appx/2010/blockmap"
SHA_URI = "http://www.w3.org/2001/04/xmlenc#sha256"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
BLOCK = 65536
MAX_XML = 16 * 1024**2
MAX_PACKAGE = 2 * 1024**3


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def staged_ledger(frozen_raw: bytes, frozen_sha: str,
                  contract_raw: bytes, contract_sha: str) -> bytes:
    """Compose expected final rows, without treating staging/ZIP as authority."""
    frozen_rows = read_ledger(frozen_raw, frozen_sha)
    contract = read_contract(contract_raw, contract_sha)
    require(contract['entry'] in frozen_rows, 'Contract entry differs from frozen ledger')
    require(not any(row['path'].split('/')[0].casefold() in PACKAGE_RESERVED_ROOT
                    for row in frozen_rows), 'Frozen ledger collides with package footprint')
    manifest = render_manifest(contract_raw, contract_sha)
    return encode_ledger(frozen_rows + [
        {k: row[k] for k in ('path','bytes','sha256')} for row in contract['assets']
    ] + [{'path':'AppxManifest.xml','bytes':len(manifest),'sha256':sha(manifest)}])


def stored_name(logical: str) -> str:
    """Encode approved names (TNE verifier convention), never decode input ZIP names."""
    return ''.join(''.join(f'%{b:02X}' for b in ch.encode('utf8'))
                   if ch in ESCAPED_ASCII or ord(ch)>127 else ch for ch in logical)


def plain_xml(raw: bytes, label: str) -> ET.Element:
    # The reviewed SDK subset is UTF-8. Reject DTD/entity declarations before
    # parsing, not just external resolution. No arbitrary XML roundtrip.
    require(0 < len(raw) <= MAX_XML, f'Invalid {label} size')
    text = raw.decode('utf-8-sig',errors='strict')
    require('<!DOCTYPE' not in text.upper() and '<!ENTITY' not in text.upper(),
            f'Unreviewed XML declaration: {label}')
    root=ET.fromstring(text)
    require(all(not (node.text or '').strip() and not (node.tail or '').strip() for node in root.iter()),
            f'Unexpected XML text: {label}')
    return root


def num(value: str, *, lo: int, hi: int, label: str) -> int:
    require(type(value) is str and re.fullmatch(r'0|[1-9][0-9]{0,15}',value) is not None,
            f'Invalid integer: {label}')
    n=int(value)
    require(lo<=n<=hi,f'Out of range: {label}')
    return n


def hash_b64(text: str) -> bytes:
    try:
        val=base64.b64decode(text,validate=True)
    except (ValueError,TypeError) as e:
        raise ValueError('Invalid block hash') from e
    require(len(val)==32 and base64.b64encode(val).decode('ascii')==text,'Noncanonical SHA256 block hash')
    return val


def xml_tag(ns: str, local: str) -> str:
    return f'{{{ns}}}{local}'


def read_local_header(stream, info: zipfile.ZipInfo) -> int:
    stream.seek(info.header_offset)
    raw = stream.read(30)
    require(len(raw) == 30 and raw[:4] == b'PK\x03\x04', 'Missing local ZIP header')
    flag, method = struct.unpack_from('<HH', raw, 6)
    crc, comp, uncomp = struct.unpack_from('<III', raw, 14)
    fn, extra = struct.unpack_from('<HH', raw, 26)
    # Narrow explicit ZIP32 subset. Alternate name/size extra fields, unknown
    # flags and per-entry comments require a separate SDK-observed review.
    require(not extra and not info.extra and not info.comment,
            'Unreviewed ZIP extra field/comment')
    name = stream.read(fn)
    require(len(name) == fn and name == info.orig_filename.encode('utf-8' if flag & 0x800 else 'cp437'),
            'Local ZIP name differs')
    require(flag == info.flag_bits and method == info.compress_type, 'Local ZIP flags/method differ')
    allowed = 0x808 | (0x6 if method == zipfile.ZIP_DEFLATED else 0)
    require(not flag & ~allowed, 'Unreviewed ZIP flags')
    expected = (info.CRC, info.compress_size, info.file_size)
    if flag & 8:
        require(all(actual in (0, want) for actual, want in zip((crc, comp, uncomp), expected)),
                'Local ZIP data-descriptor values differ')
    else:
        require((crc, comp, uncomp) == expected, 'Local ZIP CRC/size differs')
    return 30 + fn


def closed_zip_layout(stream, infos: list[zipfile.ZipInfo], header_lengths: dict[int, int],
                      package_size: int) -> None:
    """Reject hidden prefix/gaps/suffix, unsupported ZIP64 and split archives."""
    require(package_size >= 22, 'Missing ZIP end record')
    stream.seek(package_size - 22)
    end = stream.read(22)
    require(len(end) == 22 and end[:4] == b'PK\x05\x06', 'Unreviewed ZIP suffix/end record')
    _, disk, central_disk, local_count, total_count, central_size, central_offset, comment = struct.unpack(
        '<4sHHHHIIH', end)
    require(disk == central_disk == comment == 0 and local_count == total_count == len(infos)
            and total_count < 65535 and central_size < 0xFFFFFFFF and central_offset < 0xFFFFFFFF
            and central_offset + central_size == package_size - 22,
            'Unreviewed ZIP end record/ZIP64/disk/layout')
    ordered = sorted(infos, key=lambda x: x.header_offset)
    require(bool(ordered) and ordered[0].header_offset == 0, 'Unreviewed ZIP prefix')
    require(len(header_lengths) == len(ordered), 'Duplicate local ZIP offset')
    for i, info in enumerate(ordered):
        limit = ordered[i + 1].header_offset if i + 1 < len(ordered) else central_offset
        data_end = info.header_offset + header_lengths[info.header_offset] + info.compress_size
        require(data_end <= limit, 'Overlapping local ZIP regions')
        remaining = limit - data_end
        if info.flag_bits & 8:
            require(remaining in (12, 16), 'Unreviewed ZIP descriptor/layout')
            stream.seek(data_end)
            descriptor = stream.read(remaining)
            if remaining == 16:
                require(descriptor[:4] == b'PK\x07\x08', 'Wrong ZIP descriptor signature')
                descriptor = descriptor[4:]
            require(descriptor == struct.pack('<III', info.CRC, info.compress_size, info.file_size),
                    'ZIP descriptor CRC/size differs')
        else:
            require(remaining == 0, 'Gap after local ZIP region')


def map_rows(raw: bytes, expected: dict[str,dict]) -> dict[str,tuple[int,list[tuple[bytes,int|None]]]]:
    """Strict base schema; a different real SDK extension requires review."""
    root=plain_xml(raw,'AppxBlockMap.xml')
    require(root.tag==xml_tag(BLOCK_NS,'BlockMap') and root.attrib=={'HashMethod':SHA_URI},
            'Unexpected block-map schema/hash/extension')
    # Block-map names use Windows separators. Expected-set encoding, not
    # path normalization of untrusted names. Confirm actual SDK variant later.
    names={p.replace('/','\\'):p for p in expected}
    result={}
    for node in root:
        require(node.tag==xml_tag(BLOCK_NS,'File') and set(node.attrib)=={'Name','Size','LfhSize'},
                'Unexpected block-map file element')
        logical=names.get(node.attrib['Name'])
        require(logical is not None and logical not in result,'Unexpected/duplicate block-map file')
        size=num(node.attrib['Size'],lo=0,hi=MAX_PACKAGE,label='file size')
        require(size==expected[logical]['bytes'],'Block-map file size differs')
        lfh=num(node.attrib['LfhSize'],lo=30,hi=65536,label='local header size')
        require(len(node)==(size+BLOCK-1)//BLOCK,'Unexpected block count')
        blocks=[]
        for b in node:
            require(b.tag==xml_tag(BLOCK_NS,'Block') and set(b.attrib) in ({'Hash'},{'Hash','Size'}) and not len(b),
                    'Unexpected block element/extension')
            blocks.append((hash_b64(b.attrib['Hash']),num(b.attrib['Size'],lo=1,hi=MAX_PACKAGE,label='compressed size') if 'Size' in b.attrib else None))
        result[logical]=(lfh,blocks)
    require(set(result)==set(expected),'Block-map coverage differs from staged ledger')
    return result


def content_types(raw: bytes, stored_files: set[str]) -> dict:
    """Narrow structural coverage; no claim that MIME mapping is SDK-valid."""
    root=plain_xml(raw,'[Content_Types].xml')
    require(root.tag==xml_tag(CT_NS,'Types') and not root.attrib,'Unexpected content-types root')
    defaults={};overrides={}
    for row in root:
        require(not len(row),'Nested content-type element')
        if row.tag==xml_tag(CT_NS,'Default'):
            require(set(row.attrib)=={'Extension','ContentType'},'Invalid default content type')
            key=row.attrib['Extension'].casefold(); target=defaults
            require(re.fullmatch(r'[a-z0-9_+-]+',key) is not None,'Unreviewed content extension')
        elif row.tag==xml_tag(CT_NS,'Override'):
            require(set(row.attrib)=={'PartName','ContentType'},'Invalid override content type')
            key=row.attrib['PartName'];target=overrides
            require(key.startswith('/') and key[1:] in stored_files,'Unexpected content-type part')
        else:
            raise ValueError('Unreviewed content-type element')
        value=row.attrib['ContentType']
        require(re.fullmatch(r'[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+',value) is not None and key not in target,
                'Invalid or duplicate content type')
        target[key]=value
    # Extensionless files need explicit overrides; only the actual SDK output
    # determines valid representations for this closed set.
    used_defaults=set()
    for name in stored_files:
        if '/'+name in overrides:
            continue
        leaf=name.rsplit('/',1)[-1];ext=leaf.rsplit('.',1)[-1].casefold() if '.' in leaf else ''
        require(ext in defaults,'Missing content-type mapping: '+name)
        used_defaults.add(ext)
    return {'default_entries':len(defaults),'override_entries':len(overrides),
            'unused_default_extensions':sorted(set(defaults)-used_defaults)}


def verify_unsigned(package: Path, expected_package_size: int, expected_package_sha: str,
                    reviewed_raw: bytes, reviewed_sha: str, *,
                    frozen_raw: bytes, frozen_sha: str,
                    contract_raw: bytes, contract_sha: str) -> dict:
    """Inspect an independently pinned MSIX without extraction or execution.

    Require independently pinned staged, frozen and contract bytes, and exact
    correspondence with composition, without treating the package as authority.
    This is an additive independent check for a closed nonconcurrent builder;
    Python ZIP/XML checks are not a complete hostile-archive or SDK validator.
    """
    package=Path(package)
    require('..' not in package.parts, 'Package path contains parent traversal')
    package=package.absolute()
    for ancestor in reversed(package.parents):
        safe_stat(ancestor, directory=True)
    require(type(expected_package_size) is int and 0<expected_package_size<=MAX_PACKAGE,
            'Package size outside reviewed bound')
    require(safe_stat(package, directory=False).st_size == expected_package_size,
            'Package size differs')
    require(hash_regular_file(package)==(expected_package_size,expected_package_sha),'Package identity differs')
    rows=read_ledger(reviewed_raw,reviewed_sha)
    require(reviewed_raw == staged_ledger(frozen_raw, frozen_sha, contract_raw, contract_sha),
            'Staged ledger differs from reviewed frozen/manifest contract composition')
    expected={r['path']:r for r in rows}
    require({'AppxManifest.xml','TransTools.exe','Assets/StoreLogo.png','Assets/Square44x44Logo.png','Assets/Square150x150Logo.png'}<=set(expected),
            'Required reviewed payload entries absent')
    require(not any(p.split('/')[0].casefold() in {'appxblockmap.xml','[content_types].xml','appxsignature.p7x','appxmetadata'} for p in expected),
            'Reviewed payload contains generated/reserved footprint')
    require(sum(r['bytes'] for r in rows)<=MAX_PACKAGE,'Reviewed uncompressed payload too large')
    files={stored_name(p):p for p in expected}
    require(len(files)==len(expected) and not set(files)&METADATA,'Encoded file collision')
    dirs={stored_name('/'.join(p.split('/')[:i]))+'/': '/'.join(p.split('/')[:i])
          for p in expected for i in range(1,len(p.split('/')))}
    observed={};seen=set();meta={};dir_count=0;header_lengths={}
    with package.open('rb') as physical, zipfile.ZipFile(physical) as z:
        require(not z.comment,'Unexpected ZIP comment')
        for info in z.infolist():
            raw=info.orig_filename
            isdir=raw.endswith('/')
            logical=dirs.get(raw) if isdir else raw if raw in METADATA else files.get(raw)
            require(logical is not None and logical.casefold() not in seen,'Unexpected/duplicate package path: '+raw)
            seen.add(logical.casefold())
            mode=(info.external_attr>>16)&0o170000
            require(mode in (0,stat.S_IFDIR if isdir else stat.S_IFREG) and not info.flag_bits&1
                    and not info.external_attr&0x400,
                    'Unexpected ZIP entry type/encryption')
            require(info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'Unreviewed ZIP compression')
            lfh=read_local_header(physical,info)
            require(info.header_offset not in header_lengths, 'Duplicate local ZIP offset')
            header_lengths[info.header_offset]=lfh
            if isdir:
                require(info.file_size==0 and z.read(info)==b'','Nonempty directory entry')
                dir_count+=1
            elif logical in METADATA:
                require(0<info.file_size<=MAX_XML,'Generated metadata outside bounds')
                meta[logical]=z.read(info)
            else:
                require(info.file_size==expected[logical]['bytes'],'Package member size differs: '+logical)
                observed[logical]=(info,lfh)
        require(set(observed)==set(expected) and set(meta)==METADATA,'Package member roster differs')
        closed_zip_layout(physical, z.infolist(), header_lengths, expected_package_size)
        bm=map_rows(meta['AppxBlockMap.xml'],expected)
        total_blocks=0
        for logical,(info,lfh) in observed.items():
            map_lfh,blocks=bm[logical]
            require(map_lfh==lfh,'Local header size differs: '+logical)
            size=info.file_size
            if info.compress_type==zipfile.ZIP_STORED:
                require(all(s is None for _,s in blocks) and info.compress_size==size,'Stored block-size mismatch')
            else:
                require(all(s is not None for _,s in blocks),'Missing compressed block size')
                # Sizes of independently compressed chunks are format/layout
                # observations. Exact segment-stream validation (including
                # final deflate marker) is reserved for the actual SDK.
                require(sum(s for _,s in blocks)<=info.compress_size,'Compressed block sizes exceed ZIP data')
                if len(blocks)==1:
                    require(blocks[0][1]==info.compress_size,'Single compressed block size differs')
            digest=hashlib.sha256();n=0
            with z.open(info) as member:
                for block_hash,_ in blocks:
                    chunk=member.read(min(BLOCK,size-n));n+=len(chunk)
                    require(chunk and hashlib.sha256(chunk).digest()==block_hash,'Block hash differs: '+logical)
                    digest.update(chunk);total_blocks+=1
                require(n==size and not member.read(1),'ZIP member length differs')
            require(digest.hexdigest()==expected[logical]['sha256'],'Package member digest differs: '+logical)
        ct=content_types(meta['[Content_Types].xml'],set(files)|{'AppxBlockMap.xml'})
    require(hash_regular_file(package)==(expected_package_size,expected_package_sha),'Package changed during inspection')
    return {'scope':'Independent unsigned content/CRC/block-hash verification of strict base-schema subset; not SDK validation or signed/installed acceptance',
            'package_bytes':expected_package_size,'package_sha256':expected_package_sha,
            'reviewed_frozen_ledger_sha256':frozen_sha,'reviewed_manifest_contract_sha256':contract_sha,'reviewed_staged_ledger_sha256':reviewed_sha,'payload_files':len(expected),
            'payload_bytes':sum(r['bytes'] for r in rows),'manifest_sha256':expected['AppxManifest.xml']['sha256'],
            'verified_block_hashes':total_blocks,'optional_zip_directory_entries':dir_count,
            'generated_metadata_sha256':{k:sha(v) for k,v in sorted(meta.items())},
            'content_types_structure':ct,'sdk_validated':False,'signed':False,'installed':False,'redistribution_approved':False}
