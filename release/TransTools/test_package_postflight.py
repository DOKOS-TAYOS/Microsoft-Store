"""Synthetic ZIP fixtures only (not real MSIX, executable, or artwork)."""
from __future__ import annotations

import base64
import copy
import hashlib
import io
import struct
import tempfile
import unittest
import warnings
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import manifest_contract as m
import package_postflight as p
from final_file_ledger import encode_ledger, read_ledger
from test_manifest_contract import synthetic_pe, synthetic_png


def row(name,raw):
    return {'path':name,'bytes':len(raw),'sha256':p.sha(raw)}


def b64(raw):
    return base64.b64encode(hashlib.sha256(raw).digest()).decode('ascii')


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'synthetic-fixture.zip'
        self.frozen={'TransTools.exe':synthetic_pe(), '_internal/data/empty.txt':b'',
                     '_internal/data/long name % á.txt':b'A'*p.BLOCK+b'B'*30,
                     '_internal/DATA2.JSON':b'{}', '_internal/README':b'fixture only'}
        self.base=encode_ledger([row(k,v) for k,v in self.frozen.items()])
        self.assets={name:synthetic_png(m.APPROVED_SHAPES[name],m.APPROVED_SHAPES[name]) for name in sorted(m.BASE_PATHS)}
        self.contract={'schema':m.SCHEMA,'identity':dict(m._RESERVATION),'version_review_ref':'synthetic review',
                       'architecture':'x64','entry':row('TransTools.exe',self.frozen['TransTools.exe']),
                       'process':{'application_id':'App','runtime_behavior':'win32App','trust_level':'mediumIL'},
                       'os':{'device_family':'Windows.Desktop','min_version':'10.0.19041.0', 'max_version_tested':'10.0.26100.0','review_ref':'synthetic review'},
                       'capabilities':['runFullTrust'],'capability_review_ref':'synthetic review','resource_languages':['en-US'],
                       'metadata_review_ref':'synthetic review','description':'Synthetic fixture only','background_color':'transparent','assets_review_ref':'synthetic review',
                       'assets':[dict(row(k,v),width=m.APPROVED_SHAPES[k],height=m.APPROVED_SHAPES[k],source_review_ref='synthetic review') for k,v in self.assets.items()]}
        self.contract_raw=m.encode_contract(self.contract)
        self.payload={**self.frozen,**self.assets,'AppxManifest.xml':m.render_manifest(self.contract_raw,p.sha(self.contract_raw))}
        self.ledger=p.staged_ledger(self.base,p.sha(self.base),self.contract_raw,p.sha(self.contract_raw))
        assert read_ledger(self.ledger,p.sha(self.ledger))==read_ledger(encode_ledger([row(k,v) for k,v in self.payload.items()]),p.sha(self.ledger))

    def make(self, *, payload=None, map_mut=None, ct_mut=None, extra=(), dirs=(), compress=False, raw_map=None, raw_ct=None, aliases=None, comment=b'', link_name=None):
        payload=self.payload if payload is None else payload
        root=ET.Element(p.xml_tag(p.BLOCK_NS,'BlockMap'),{'HashMethod':p.SHA_URI})
        ct=ET.Element(p.xml_tag(p.CT_NS,'Types'))
        with zipfile.ZipFile(self.path,'w') as zp:
            zp.comment=comment
            for k,raw in payload.items():
                archive_name=(aliases or {}).get(k,p.stored_name(k))
                method=zipfile.ZIP_DEFLATED if compress and 0<len(raw)<p.BLOCK else zipfile.ZIP_STORED
                if k==link_name:
                    header=zipfile.ZipInfo(archive_name);header.create_system=3;header.external_attr=0o120777<<16
                    zp.writestr(header,raw,compress_type=method)
                else:
                    zp.writestr(archive_name,raw,compress_type=method)
                info=zp.getinfo(archive_name)
                f=ET.SubElement(root,p.xml_tag(p.BLOCK_NS,'File'),{'Name':k.replace('/','\\'),'Size':str(len(raw)),'LfhSize':str(30+len(archive_name.encode('ascii')))})
                for i in range(0,len(raw),p.BLOCK):
                    attrs={'Hash':b64(raw[i:i+p.BLOCK])}
                    if method==zipfile.ZIP_DEFLATED:attrs['Size']=str(info.compress_size)
                    ET.SubElement(f,p.xml_tag(p.BLOCK_NS,'Block'),attrs)
                ET.SubElement(ct,p.xml_tag(p.CT_NS,'Override'),{'PartName':'/'+archive_name,'ContentType':'application/octet-stream'})
            ET.SubElement(ct,p.xml_tag(p.CT_NS,'Override'),{'PartName':'/AppxBlockMap.xml','ContentType':'application/xml'})
            if map_mut:map_mut(root)
            if ct_mut:ct_mut(ct)
            zp.writestr('AppxBlockMap.xml',ET.tostring(root,encoding='utf-8') if raw_map is None else raw_map)
            zp.writestr('[Content_Types].xml',ET.tostring(ct,encoding='utf-8') if raw_ct is None else raw_ct)
            for k in dirs:zp.writestr(k,b'')
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                for k,v in extra:zp.writestr(k,v)
        return self.path

    def check(self,ledger=None,package_sha=None):
        l=self.ledger if ledger is None else ledger
        raw=self.path.read_bytes()
        return p.verify_unsigned(self.path,len(raw),p.sha(raw) if package_sha is None else package_sha,l,p.sha(l),
                                 frozen_raw=self.base,frozen_sha=p.sha(self.base),
                                 contract_raw=self.contract_raw,contract_sha=p.sha(self.contract_raw))

    def bad(self,**kwargs):
        self.make(**kwargs)
        with self.assertRaises((ValueError,zipfile.BadZipFile,ET.ParseError,UnicodeDecodeError)):
            self.check()

    def test_exact_stored_package(self):
        self.make(dirs=('Assets/','_internal/','_internal/data/'))
        r=self.check()
        self.assertEqual(r['payload_files'],len(self.payload))
        self.assertEqual(r['verified_block_hashes'],sum((len(x)+p.BLOCK-1)//p.BLOCK for x in self.payload.values()))
        self.assertEqual(r['optional_zip_directory_entries'],3)
        self.assertEqual(r['manifest_sha256'],p.sha(self.payload['AppxManifest.xml']))
        self.assertFalse(r['sdk_validated']);self.assertFalse(r['signed'])

    def test_single_compressed_blocks(self):
        self.make(compress=True);self.check()

    def test_canonical_unicode_percent_names(self):
        self.assertEqual(p.stored_name('_internal/data/long name % á.txt'),'_internal/data/long%20name%20%25%20%C3%A1.txt')
        self.make();self.check()
        for alias in ('_internal/data/long%20name%20%25%20%c3%a1.txt','_internal/data/long name % á.txt'.replace('á','a'),'_internal%2Fdata/long%20name%20%25%20%C3%A1.txt'):
            with self.subTest(alias=alias):self.bad(aliases={'_internal/data/long name % á.txt':alias})

    def test_missing_and_changed_payload(self):
        for k in ('TransTools.exe','AppxManifest.xml','Assets/StoreLogo.png'):
            with self.subTest(k=k):
                data=dict(self.payload);del data[k];self.bad(payload=data)
        data=dict(self.payload);data['_internal/DATA2.JSON']=b'[]';self.bad(payload=data)

    def test_extra_signature_probe_and_path(self):
        for k in ('AppxSignature.p7x','TransToolsProbe.exe','../escaped.txt','%2E%2E/escaped.txt','_internal\\unexpected.txt','unknown/'):
            with self.subTest(k=k):self.bad(extra=[(k,b'x')])

    def test_duplicate_and_case_alias(self):
        for k in ('TransTools.exe','transtools.exe','AppxBlockMap.xml','Assets/','assets/'):
            with self.subTest(k=k):self.bad(dirs=('Assets/',),extra=[(k,b'')])

    def test_blockmap_missing_duplicate_unknown(self):
        for mut in (lambda r:r.remove(r[0]), lambda r:r.append(copy.deepcopy(r[0])), lambda r:r[0].set('Name','wrong.exe')):
            self.bad(map_mut=mut)

    def test_block_hash_and_counts(self):
        for mut in (lambda r:r[0][0].set('Hash',b64(b'wrong')),lambda r:r[0].remove(r[0][0]),lambda r:r[0].append(copy.deepcopy(r[0][0])),lambda r:r[0][0].set('Hash','bad@@')):
            self.bad(map_mut=mut)

    def test_blockmap_header_size_and_file_size(self):
        for mut in (lambda r:r[0].set('Size','1'),lambda r:r[0].set('LfhSize','31'),lambda r:r[0].set('LfhSize','0'),lambda r:r[0].set('Size','-1')):
            self.bad(map_mut=mut)

    def test_compressed_block_sizes(self):
        self.bad(compress=True,map_mut=lambda r:r[0][0].attrib.pop('Size'))
        self.bad(compress=True,map_mut=lambda r:r[0][0].set('Size','9999999'))
        self.bad(compress=True,map_mut=lambda r:r[0][0].set('Size','1'))
        self.bad(map_mut=lambda r:r[0][0].set('Size','1'))

    def test_unknown_map_hash_and_extension(self):
        self.bad(map_mut=lambda r:r.set('HashMethod','sha1'))
        self.bad(map_mut=lambda r:r.set('IgnorableNamespaces','b4'))
        self.bad(map_mut=lambda r:ET.SubElement(r[0],'{urn:unknown}FileHash',{'Hash':b64(b'x')}))

    def test_content_types_missing_duplicate_extra(self):
        for mut in (lambda r:r.remove(r[0]), lambda r:r.append(copy.deepcopy(r[0])),lambda r:ET.SubElement(r,p.xml_tag(p.CT_NS,'Override'),{'PartName':'/extra.exe','ContentType':'application/octet-stream'})):
            self.bad(ct_mut=mut)

    def test_content_types_defaults(self):
        def default(r):
            row=next(x for x in r if x.attrib['PartName']=='/TransTools.exe');r.remove(row)
            ET.SubElement(r,p.xml_tag(p.CT_NS,'Default'),{'Extension':'EXE','ContentType':'application/octet-stream'})
        self.make(ct_mut=default); self.check()

    def test_xml_dtd_and_invalid_utf8(self):
        self.bad(raw_map=b'<!DOCTYPE x [<!ENTITY x "payload">]><x>&x;</x>')
        self.bad(raw_ct=b'\xff\xfe\x00')
        self.bad(map_mut=lambda r:setattr(r[0],'text','Unexpected private text'))

    def test_package_digest(self):
        self.make()
        with self.assertRaises(ValueError):self.check(package_sha='0'*64)

    def test_package_comment(self):
        self.bad(comment=b'synthetic review metadata hidden outside ledger')

    def test_zip_crc(self):
        self.make();raw=bytearray(self.path.read_bytes())
        with zipfile.ZipFile(self.path) as z:
            info=z.getinfo('TransTools.exe')
        with self.path.open('rb') as f:off=info.header_offset+p.read_local_header(f,info)
        raw[off]^=1;self.path.write_bytes(raw)
        with self.assertRaises(zipfile.BadZipFile):self.check()

    def test_zip_local_filename_differs(self):
        self.make();raw=bytearray(self.path.read_bytes());raw[30]=ord('X');self.path.write_bytes(raw)
        with self.assertRaises(ValueError):self.check()

    def test_zip_symlink(self):
        self.make(link_name='TransTools.exe')
        with self.assertRaisesRegex(ValueError,'entry type'):
            self.check()

    def test_staged_ledger_cannot_replace_manifest_or_approved_assets(self):
        for changed in ("AppxManifest.xml", "Assets/StoreLogo.png"):
            with self.subTest(changed=changed):
                data = dict(self.payload)
                data[changed] = b"externally pinned but not composed"
                self.make(payload=data)
                wrong = encode_ledger([row(k, v) for k, v in data.items()])
                with self.assertRaisesRegex(ValueError, "contract composition"):
                    self.check(ledger=wrong)

    def test_local_zip_crc_and_size_header_disagreement(self):
        for offset in (14, 18, 22):
            with self.subTest(offset=offset):
                self.make()
                raw = bytearray(self.path.read_bytes())
                raw[offset] ^= 1
                self.path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "Local ZIP CRC/size"):
                    self.check()

    def test_closed_zip_layout_rejects_prefix_suffix_gap(self):
        for where in ("prefix", "suffix", "gap"):
            with self.subTest(where=where):
                self.make()
                raw = bytearray(self.path.read_bytes())
                if where == "prefix":
                    raw = b"junk" + raw
                elif where == "suffix":
                    raw += b"junk"
                else:
                    # Insert bytes immediately before the central directory and
                    # update its EOCD offset; all logical members stay identical.
                    central = struct.unpack_from("<I", raw, len(raw) - 6)[0]
                    raw[central:central] = b"junk"
                    struct.pack_into("<I", raw, len(raw) - 6, central + 4)
                self.path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    self.check()

    def test_nonempty_central_comment_and_extra_fields(self):
        # Build fixtures with only one nonempty entry field. Temporarily alter
        # fixture writer; file content and XML all remain exact.
        original = zipfile.ZipFile.writestr
        for field in ("extra", "comment"):
            with self.subTest(field=field):
                def altered(z, name, data, *args, **kwargs):
                    if name == "TransTools.exe":
                        info = zipfile.ZipInfo(name)
                        setattr(info, field, b"\x34\x12\x00\x00" if field == "extra" else b"comment")
                        name = info
                    return original(z, name, data, *args, **kwargs)
                try:
                    zipfile.ZipFile.writestr = altered
                    self.make()
                finally:
                    zipfile.ZipFile.writestr = original
                with self.assertRaisesRegex(ValueError, "extra field/comment"):
                    self.check()

    def test_zip_data_descriptors_checked(self):
        # Nonseekable writer causes standard ZIP32 data descriptors. Header
        # lengths excluding descriptors are unchanged, so existing metadata
        # generation remains valid.
        class Nonseekable(io.BytesIO):
            def seek(self, *args):
                raise io.UnsupportedOperation("fixture")
            def seekable(self):
                return False
        original = zipfile.ZipFile
        for mutation in (False, True):
            with self.subTest(mutation=mutation):
                stream = Nonseekable()
                try:
                    zipfile.ZipFile = lambda name, *args, **kwargs: original(stream, *args, **kwargs)
                    self.make(compress=True)
                finally:
                    zipfile.ZipFile = original
                raw = bytearray(stream.getvalue())
                if mutation:
                    with zipfile.ZipFile(io.BytesIO(raw)) as z:
                        info = z.getinfo("TransTools.exe")
                        off = p.read_local_header(io.BytesIO(raw), info) + info.compress_size
                    raw[off + 4] ^= 1  # descriptor CRC (after signature)
                self.path.write_bytes(raw)
                if mutation:
                    with self.assertRaisesRegex(ValueError, "descriptor CRC/size"):
                        self.check()
                else:
                    self.check()


    def test_stage_contract_rejects_reserved_root_and_bad_digest(self):
        for k in ('AppxManifest.xml','Assets/extra.png','appxmetadata/file.bin','AppxSignature.p7x','[Content_Types].xml'):
            with self.subTest(k=k):
                raw=encode_ledger([row(n,b) for n,b in self.frozen.items()]+[row(k,b'x')])
                with self.assertRaises(ValueError):p.staged_ledger(raw,p.sha(raw),self.contract_raw,p.sha(self.contract_raw))
        with self.assertRaises(ValueError):p.staged_ledger(self.base,'0'*64,self.contract_raw,p.sha(self.contract_raw))
        bad=dict(self.frozen);bad['TransTools.exe']=b'wrong'
        raw=encode_ledger([row(k,v) for k,v in bad.items()])
        with self.assertRaises(ValueError):p.staged_ledger(raw,p.sha(raw),self.contract_raw,p.sha(self.contract_raw))


if __name__=='__main__':unittest.main()
