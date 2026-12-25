"""Standard-library tests only, with synthetic PE and PNG fixtures; no real art."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

from final_file_ledger import capture_tree, encode_ledger
import manifest_contract as m


def digest(b):
    return hashlib.sha256(b).hexdigest()


def synthetic_pe(machine=0x8664, subsystem=2, flags=0x22, magic=0x20B):
    # Header fragment, NOT a valid runnable executable.
    dos = bytearray(64)
    dos[:2] = b"MZ"
    struct.pack_into("<I", dos, 60, 64)
    optional = bytearray(240)
    struct.pack_into("<H", optional, 0, magic)
    struct.pack_into("<H", optional, 68, subsystem)
    return bytes(dos) + b"PE\0\0" + struct.pack("<HHIIIHH", machine, 0, 0, 0, 0, 240, flags) + bytes(optional)


def synthetic_png(w, h):
    # Plain test pixel bytes; not an app asset or proposed artwork.
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\x00" + b"\x00\x00\x00\xff" * w) * h))
            + chunk(b"IEND", b""))


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.freeze = self.root / "frozen"
        self.art = self.root / "synthetic_art"
        self.freeze.mkdir()
        self.art.mkdir()
        self.exe = self.freeze / "TransTools.exe"
        self.exe.write_bytes(synthetic_pe())
        self.c = {
            "schema": m.SCHEMA, "identity": dict(m._RESERVATION),
            "version_review_ref": "synthetic review version",
            "architecture": "x64", "entry": capture_tree(self.freeze)[0],
            "process": {"application_id": "App", "runtime_behavior": "win32App", "trust_level": "mediumIL"},
            "os": {"device_family": "Windows.Desktop", "min_version": "10.0.26100.0",
                   "max_version_tested": "10.0.26100.0", "review_ref": "synthetic review OS"},
            "capabilities": ["runFullTrust", "microphone"], "capability_review_ref": "synthetic review capabilities",
            "resource_languages": ["en-US", "es-ES"], "metadata_review_ref": "synthetic review metadata",
            "description": 'Prueba á & <example> "quoted"', "background_color": "transparent",
            "assets_review_ref": "synthetic review assets", "assets": [],
        }
        for path in sorted(m.BASE_PATHS):
            self.add_asset(path, w=m.APPROVED_SHAPES[path])

    def add_asset(self, path, w, h=None):
        h = w if h is None else h
        f = self.art / path.split("/")[-1]
        f.write_bytes(synthetic_png(w, h))
        self.c["assets"].append({
            "path": path, "width": w, "height": h, "bytes": f.stat().st_size,
            "sha256": digest(f.read_bytes()), "source_review_ref": "synthetic source review",
        })
        self.c["assets"].sort(key=lambda row: row["path"])

    def repin(self, path):
        for row in self.c["assets"]:
            if row["path"].split("/")[-1] == path.name:
                row.update(bytes=path.stat().st_size, sha256=digest(path.read_bytes()))

    def verify(self, c=None, ledger=None):
        raw = m.encode_contract(self.c if c is None else c)
        ledger = encode_ledger(capture_tree(self.freeze)) if ledger is None else ledger
        return m.verify_inputs(raw, digest(raw), frozen=self.freeze, frozen_ledger_raw=ledger,
                               frozen_ledger_sha256=digest(ledger), assets_directory=self.art)

    def test_deterministic_xml_and_shape(self):
        result = self.verify()
        xml = result["manifest_xml"]
        self.assertEqual(self.verify()["manifest_xml"], xml)
        self.assertEqual(result["manifest_sha256"], digest(xml))
        self.assertEqual(result["approved_asset_paths"], sorted(m.BASE_PATHS))
        self.assertTrue(result["additional_icon_variant_review"])
        ns = {"m": m.FOUNDATION, "u": m.UAP, "u10": m.UAP10, "r": m.RESCAP}
        root = ET.fromstring(xml)
        self.assertEqual(root.tag, "{" + m.FOUNDATION + "}Package")
        self.assertEqual(root.attrib, {"IgnorableNamespaces": "uap uap10 rescap"})
        self.assertEqual([e.tag.rsplit("}", 1)[-1] for e in root],
                         ["Identity", "Properties", "Resources", "Dependencies", "Capabilities", "Applications"])
        identity = root.find("m:Identity", ns)
        self.assertEqual(identity.attrib, {"Name": self.c["identity"]["name"],
                                          "Publisher": self.c["identity"]["publisher"],
                                          "Version": "1.0.0.0", "ProcessorArchitecture": "x64"})
        app = root.find("m:Applications/m:Application", ns)
        self.assertEqual(app.attrib, {"Id": "App", "Executable": "TransTools.exe",
                                      "{" + m.UAP10 + "}RuntimeBehavior": "win32App",
                                      "{" + m.UAP10 + "}TrustLevel": "mediumIL"})
        self.assertEqual(root.find("m:Properties/m:Logo", ns).text, r"Assets\StoreLogo.png")
        visual = app.find("u:VisualElements", ns)
        self.assertEqual(visual.attrib["Description"], self.c["description"])
        self.assertEqual(visual.attrib["Square44x44Logo"], r"Assets\Square44x44Logo.png")
        self.assertIn(b"&amp;", xml)
        self.assertIn(b"&lt;example&gt;", xml)
        self.assertIn(b"&quot;quoted&quot;", xml)
        self.assertEqual(root.find("m:Dependencies/m:TargetDeviceFamily", ns).attrib,
                         {"Name": "Windows.Desktop", "MinVersion": "10.0.26100.0",
                          "MaxVersionTested": "10.0.26100.0"})
        self.assertEqual([r.attrib["Language"] for r in root.findall("m:Resources/m:Resource", ns)],
                         ["en-US", "es-ES"])
        self.assertEqual(root.find("m:Capabilities/r:Capability", ns).attrib["Name"], "runFullTrust")
        self.assertEqual(root.find("m:Capabilities/m:DeviceCapability", ns).attrib["Name"], "microphone")

    def test_render_does_not_mutate_namespace_registry(self):
        raw = m.encode_contract(self.c)
        # ET uses a process-global registry; preserve the caller's state.
        before = dict(ET._namespace_map)
        try:
            ET.register_namespace("caller_uap", m.UAP)
            registered = dict(ET._namespace_map)
            rendered = m.render_manifest(raw, digest(raw))
            self.assertEqual(ET._namespace_map, registered)
            self.assertIn(b'xmlns:uap=', rendered)
            self.assertEqual(ET.fromstring(rendered).tag, "{" + m.FOUNDATION + "}Package")
        finally:
            ET._namespace_map.clear()
            ET._namespace_map.update(before)

    def test_declared_optional_header_must_fit(self):
        data = bytearray(synthetic_pe())
        struct.pack_into("<H", data, 64 + 20, 65535)
        self.exe.write_bytes(data)
        self.c["entry"] = capture_tree(self.freeze)[0]
        self.assertRaisesRegex(ValueError, "AMD64", self.verify)

    def test_no_overlapping_input_roots(self):
        raw = m.encode_contract(self.c)
        ledger = encode_ledger(capture_tree(self.freeze))
        with self.assertRaisesRegex(ValueError, "must not overlap"):
            m.verify_inputs(raw, digest(raw), frozen=self.freeze, frozen_ledger_raw=ledger,
                            frozen_ledger_sha256=digest(ledger), assets_directory=self.freeze)

    def test_mic_explicitly_absent(self):
        self.c["capabilities"] = ["runFullTrust"]
        xml = self.verify()["manifest_xml"]
        self.assertNotIn(b"microphone", xml)

    def test_reservation_all_fields_pinned(self):
        for key in self.c["identity"]:
            with self.subTest(key=key):
                c = copy.deepcopy(self.c)
                c["identity"][key] += "X"
                self.assertRaises(ValueError, m.encode_contract, c)

    def test_nonzero_fourth_or_new_version_rejected(self):
        for version in ("1.0.0.1", "2.0.0.0", "0.1.0.0", "01.0.0.0", "1.0.1"):
            with self.subTest(version=version):
                c = copy.deepcopy(self.c)
                c["identity"]["version"] = version
                self.assertRaises(ValueError, m.encode_contract, c)

    def test_bad_entry_or_process_or_arch(self):
        for key, value in (("architecture", "arm64"), ("entry", {"path": "Probe.exe",
                              "bytes": self.exe.stat().st_size, "sha256": digest(self.exe.read_bytes())}),
                           ("process", {"application_id": "App", "runtime_behavior": "packagedClassicApp",
                                        "trust_level": "mediumIL"})):
            with self.subTest(key=key):
                c = copy.deepcopy(self.c)
                c[key] = value
                self.assertRaises(ValueError, m.encode_contract, c)

    def test_wrong_entry_digest(self):
        self.c["entry"]["sha256"] = "0" * 64
        self.assertRaisesRegex(ValueError, "Executable row", self.verify)

    def test_wrong_pe_headers_even_pinned(self):
        for kwargs in ({"machine": 0x14C}, {"machine": 0xAA64}, {"subsystem": 3},
                       {"flags": 0x2022}, {"magic": 0x10B}, {"flags": 0}):
            with self.subTest(kwargs=kwargs):
                self.exe.write_bytes(synthetic_pe(**kwargs))
                self.c["entry"] = capture_tree(self.freeze)[0]
                self.assertRaisesRegex(ValueError, "AMD64", self.verify)

    def test_corrupt_pe(self):
        self.exe.write_bytes(b"not PE")
        self.c["entry"] = capture_tree(self.freeze)[0]
        self.assertRaises(ValueError, self.verify)

    def test_freeze_changes_and_reserved_root(self):
        ledger = encode_ledger(capture_tree(self.freeze))
        (self.freeze / "extra.dll").write_bytes(b"test")
        self.assertRaisesRegex(ValueError, "Frozen tree differs", self.verify, ledger=ledger)
        (self.freeze / "aSSeTS").mkdir()
        (self.freeze / "aSSeTS" / "existing.bin").write_bytes(b"fixture")
        self.assertRaisesRegex(ValueError, "collides", self.verify)

    def test_unreviewed_or_invalid_os(self):
        for key, value in (("min_version", "10.0.19041.0"), ("min_version", "10.0.26099.0"),
                           ("max_version_tested", "10.0.26099.0"),
                           ("min_version", "10.0.019041.0"), ("min_version", "10.0.65536.0"),
                           ("min_version", "10.0.19041"), ("device_family", "Windows.Universal"),
                           ("review_ref", "TBD")):
            with self.subTest(key=key, value=value):
                c = copy.deepcopy(self.c)
                c["os"][key] = value
                self.assertRaises(ValueError, m.encode_contract, c)

    def test_missing_fields_and_extra_fields(self):
        for key in ("version_review_ref", "capability_review_ref", "metadata_review_ref", "assets_review_ref",
                    "capabilities", "resource_languages", "os"):
            with self.subTest(key=key):
                c = copy.deepcopy(self.c)
                del c[key]
                self.assertRaises(ValueError, m.encode_contract, c)
        self.c["surprise"] = True
        self.assertRaises(ValueError, m.encode_contract, self.c)

    def test_capability_scope(self):
        for caps in ([], ["microphone"], ["runFullTrust", "internetClient"], ["microphone", "runFullTrust"],
                     ["runFullTrust", "runFullTrust"], "runFullTrust"):
            with self.subTest(caps=caps):
                c = copy.deepcopy(self.c)
                c["capabilities"] = caps
                self.assertRaises(ValueError, m.encode_contract, c)

    def test_placeholders_bad_language_and_metadata(self):
        for key, value in (("description", "TODO"), ("description", "ms-resource:Text"),
                           ("description", "bad\x00xml"), ("description", "bad\ud800"),
                           ("description", "x" * 2049), ("background_color", "default"),
                           ("resource_languages", ["x-generate"]), ("resource_languages", ["en-US", "en-US"]),
                           ("resource_languages", [])):
            with self.subTest(key=key, value=repr(value)[:50]):
                c = copy.deepcopy(self.c)
                c[key] = value
                self.assertRaises(ValueError, m.encode_contract, c)

    def test_contract_digest_canonical_and_duplicate_keys(self):
        raw = m.encode_contract(self.c)
        self.assertRaises(ValueError, m.render_manifest, raw, "0" * 64)
        noncanonical = json.dumps(self.c, ensure_ascii=False).encode("utf-8")
        self.assertRaisesRegex(ValueError, "canonical", m.render_manifest, noncanonical, digest(noncanonical))
        duplicate = raw.replace(b'{"architecture":', b'{"architecture":"x64","architecture":', 1)
        self.assertRaisesRegex(ValueError, "Duplicate", m.render_manifest, duplicate, digest(duplicate))

    def test_missing_extra_tampered_asset(self):
        p = self.art / "StoreLogo.png"
        data = p.read_bytes()
        p.unlink()
        self.assertRaisesRegex(ValueError, "Asset directory", self.verify)
        p.write_bytes(data)
        extra = self.art / "other.png"
        extra.write_bytes(data)
        self.assertRaisesRegex(ValueError, "Asset directory", self.verify)
        extra.unlink()
        p.write_bytes(data + b"x")
        self.assertRaisesRegex(ValueError, "Asset directory", self.verify)

    def test_unexpected_asset_ids_and_metadata(self):
        for val in ("Assets/storelogo.png", "Assets/../StoreLogo.png", "Assets/StoreLogo.scale-100.png",
                    "Assets/StoreLogo.jpg", "Assets/StoreLogo.targetsize-16.png", "Assets/TransTools_logo.png"):
            with self.subTest(path=val):
                c = copy.deepcopy(self.c)
                c["assets"][-1]["path"] = val
                self.assertRaises(ValueError, m.encode_contract, c)
        c = copy.deepcopy(self.c)
        c["assets"].append(copy.deepcopy(c["assets"][-1]))
        self.assertRaisesRegex(ValueError, "Duplicate", m.encode_contract, c)
        c = copy.deepcopy(self.c)
        c["assets"][-1]["width"] = 1011
        self.assertRaisesRegex(ValueError, "dimensions", m.encode_contract, c)

    def test_wide_original_or_bad_png_rejected_even_pinned(self):
        p = self.art / "StoreLogo.png"
        for raw in (synthetic_png(1011, 423), b"not png", synthetic_png(50, 50)[:-1],
                    synthetic_png(50, 50) + b"trailing"):
            with self.subTest(length=len(raw)):
                p.write_bytes(raw)
                self.repin(p)
                self.assertRaises(ValueError, self.verify)

    def test_png_crc_rejected_even_pinned(self):
        p = self.art / "StoreLogo.png"
        data = bytearray(p.read_bytes())
        data[29] ^= 1
        p.write_bytes(data)
        self.repin(p)
        self.assertRaisesRegex(ValueError, "CRC", self.verify)

    def test_approved_scaled_and_target_variants(self):
        p1 = "Assets/Square44x44Logo.scale-200.png"
        p2 = "Assets/Square44x44Logo.targetsize-16_altform-unplated.png"
        self.add_asset(p1, 88)
        self.add_asset(p2, 16)
        result = self.verify()
        for p in (p1, p2):
            self.assertIn(p, result["approved_asset_paths"])
            self.assertNotIn(p, result["additional_icon_variant_review"])

    def test_symlink_and_hardlink_rejected(self):
        p = self.art / "StoreLogo.png"
        outside = self.root / "outside.png"
        outside.write_bytes(p.read_bytes())
        p.unlink()
        try:
            p.symlink_to(outside)
        except OSError:
            self.skipTest("symlinks unsupported by fixture filesystem")
        self.assertRaisesRegex(ValueError, "Unsafe", self.verify)
        p.unlink()
        os.link(outside, p)
        self.assertRaisesRegex(ValueError, "Unsafe", self.verify)


if __name__ == "__main__":
    unittest.main()
