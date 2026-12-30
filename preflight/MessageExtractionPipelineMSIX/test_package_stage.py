"""Synthetic portable staging checks; never run an executable or make an MSIX."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib

import package_stage as package


def png(size: int) -> bytes:
    def chunk(name: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\x00\x40\x80\xff" * size) * size)) + chunk(b"IEND", b""))


def synthetic_pe() -> bytes:
    raw = bytearray(512)
    raw[:2] = b"MZ"
    struct.pack_into("<I", raw, 60, 64)
    raw[64:68] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", raw, 68, 0x8664, 1, 0, 0, 0, 240, 2)
    struct.pack_into("<H", raw, 88, 0x20B)
    struct.pack_into("<H", raw, 88 + 68, 2)
    return bytes(raw)


class StageTests(unittest.TestCase):
    def setUp(self) -> None:
        temp_root = Path(tempfile.gettempdir()).resolve()
        base = package.HUB.parent if temp_root == package.HUB or package.HUB in temp_root.parents else temp_root
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.payload, self.assets, self.output = (self.root / name for name in ("payload", "art", "stage"))
        self.payload.mkdir()
        self.assets.mkdir()
        for name in package.REQUIRED_PAYLOAD:
            path = self.payload / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(synthetic_pe() if name == package.EXECUTABLE else b"fictional notice only")
        for path in package.BASE_PATHS:
            (self.assets / Path(path).name).write_bytes(png(package.APPROVED_SHAPES[path]))
        self.pl, self.al = self.root / "payload.json", self.root / "assets.json"
        self.contract_file = self.root / "contract.json"
        self.contract = {
            "schema": package.SCHEMA,
            "distribution": {"profile": "keyless-local", "entrypoint": "store_launcher.py",
                             "executable_sha256": hashlib.sha256(synthetic_pe()).hexdigest(),
                             "review_ref": "fictional scope review"},
            "identity": {"name": "TestPublisher.MessageExtractionPipeline", "publisher": "CN=Test Publisher",
                         "publisher_display_name": "Test Publisher", "store_id": "9ZZZZZZZZZZZ",
                         "display_name": "Message Extraction Pipeline", "version": "1.0.0.0"},
            "identity_review_ref": "fictional test approval only",
            "description": "Mensajes & pedidos",
            "os": {"min_version": "10.0.26100.0", "max_version_tested": "10.0.26100.0", "review_ref": "test OS"},
            "resource_languages": ["es-ES"], "capability_review_ref": "test capability review",
            "runtime": {"route": "app-local-reviewed", "review_ref": "test runtime", "framework": None},
            "notice_review_ref": "fictional notice review", "asset_review_ref": "fictional asset review",
            "payload_ledger_sha256": "", "asset_ledger_sha256": "",
        }
        self.record()

    def record(self) -> None:
        for directory, path, key in ((self.payload, self.pl, "payload_ledger_sha256"),
                                     (self.assets, self.al, "asset_ledger_sha256")):
            raw = package.ledger.encode_ledger(package.ledger.capture_tree(directory))
            path.write_bytes(raw)
            self.contract[key] = hashlib.sha256(raw).hexdigest()
        self.write_contract()

    def write_contract(self) -> None:
        raw = json.dumps(self.contract).encode()
        self.contract_file.write_bytes(raw)
        self.contract_sha = hashlib.sha256(raw).hexdigest()

    def inputs(self) -> tuple:
        return self.contract_file, self.contract_sha, self.payload, self.pl, self.assets, self.al

    def plan(self) -> tuple[dict, bytes, list[dict]]:
        return package.reviewed_plan(*self.inputs())

    def test_readonly_plan_exact_xml(self) -> None:
        plan, raw, rows = self.plan()
        self.assertEqual(plan["distribution"], self.contract["distribution"])
        xml = ET.fromstring(raw)
        f = "{" + package.FOUNDATION + "}"
        self.assertEqual(xml.find(f + "Identity").attrib["ProcessorArchitecture"], "x64")
        app = xml.find(f + "Applications/" + f + "Application")
        self.assertEqual(app.attrib["Executable"], package.EXECUTABLE)
        self.assertEqual(app.attrib["{" + package.UAP10 + "}TrustLevel"], "mediumIL")
        self.assertEqual(app.attrib["{" + package.UAP10 + "}RuntimeBehavior"], "win32App")
        visuals = app.find("{" + package.UAP + "}VisualElements")
        self.assertEqual(visuals.attrib["Description"], "Mensajes & pedidos")
        caps = list(xml.find(f + "Capabilities"))
        self.assertEqual([(x.tag, x.attrib) for x in caps], [("{" + package.RESCAP + "}Capability", {"Name": "runFullTrust"})])
        self.assertEqual(plan["stage_ledger_sha256"], package.ledger.ledger_digest(package.ledger.encode_ledger(rows)))
        self.assertFalse(self.output.exists())
        names = {row["path"] for row in rows}
        self.assertIn("THIRD_PARTY_NOTICES.txt", names)
        self.assertIn("licenses/third_party/SBOM.cdx.json", names)
        self.assertNotIn("licenses/THIRD_PARTY_NOTICES.txt", names)
        self.assertNotIn(b"startupTask", raw)
        self.assertNotIn(b"PackageDependency", raw)

    def test_stage_exact_and_separately_confirmed(self) -> None:
        with self.assertRaisesRegex(ValueError, "authorization"):
            package.stage(*self.inputs(), self.output, confirmed=False)
        self.assertFalse(self.output.exists())
        plan, raw, rows = self.plan()
        self.assertEqual(package.stage(*self.inputs(), self.output, confirmed=True), plan)
        self.assertEqual((self.output / "AppxManifest.xml").read_bytes(), raw)
        self.assertEqual(package.ledger.capture_tree(self.output), rows)
        with self.assertRaisesRegex(ValueError, "absent"):
            package.stage(*self.inputs(), self.output, confirmed=True)

    def test_refuses_unreviewed_mutation(self) -> None:
        self.contract_file.write_bytes(self.contract_file.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "identity differs"):
            self.plan()
        self.write_contract()
        (self.payload / package.EXECUTABLE).write_bytes(b"not reviewed")
        with self.assertRaisesRegex(ValueError, "closed reviewed ledgers"):
            self.plan()

    def test_rejects_review_ledger_mutation(self) -> None:
        self.al.write_bytes(self.al.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "Ledger identity differs"):
            self.plan()

    def test_rejects_wrong_logo_dimensions_even_if_review_hashes_match(self) -> None:
        (self.assets / "StoreLogo.png").write_bytes(png(49))
        self.record()
        with self.assertRaisesRegex(ValueError, "dimensions differ"):
            self.plan()

    def test_rejects_extra_logo_and_missing_required_notice(self) -> None:
        extra = self.assets / "unreviewed.png"
        extra.write_bytes(png(10))
        self.record()
        with self.assertRaisesRegex(ValueError, "Unexpected asset"):
            self.plan()
        extra.unlink()
        # A legacy notice path does not substitute for the reviewed root index.
        notice = self.payload / "THIRD_PARTY_NOTICES.txt"
        notice.rename(self.payload / "licenses/THIRD_PARTY_NOTICES.txt")
        self.record()
        with self.assertRaisesRegex(ValueError, "Missing executable"):
            self.plan()

    def test_rejects_missing_or_empty_sbom(self) -> None:
        sbom = self.payload / "licenses/third_party/SBOM.cdx.json"
        # Avoid an unrepresented empty directory masking the missing-SBOM guard.
        sbom.with_name("other.txt").write_text("fictional")
        sbom.unlink()
        for empty in (False, True):
            with self.subTest(empty=empty):
                if empty:
                    sbom.touch()
                self.record()
                with self.assertRaisesRegex(ValueError, "SBOM"):
                    self.plan()

    def test_rejects_reserved_root_and_sensitive_inputs(self) -> None:
        for name in ("AppxManifest.xml", "desktop-state.bin", "outlook-state.bin", "direct_url.json", "model.gguf", "orders.db", ".env.local"):
            with self.subTest(name=name):
                path = self.payload / name
                path.touch()
                self.record()
                with self.assertRaisesRegex(ValueError, "Unexpected package-owned path"):
                    self.plan()
                path.unlink()

    def test_refuses_unreviewed_distribution_or_substituted_executable(self) -> None:
        original = copy.deepcopy(self.contract)
        for key, value in (("profile", "full"), ("entrypoint", "launcher.py"),
                           ("executable_sha256", "0" * 64), ("review_ref", "TBD")):
            with self.subTest(key=key):
                self.contract = copy.deepcopy(original)
                self.contract["distribution"][key] = value
                self.write_contract()
                with self.assertRaises(ValueError):
                    self.plan()
        self.contract = copy.deepcopy(original)
        self.contract["schema"] = "mep-private-stage-v1"
        self.write_contract()
        with self.assertRaisesRegex(ValueError, "schema"):
            self.plan()
        self.contract = copy.deepcopy(original)
        # Keep a valid PE header; update the payload ledger but not the scope review.
        (self.payload / package.EXECUTABLE).write_bytes(synthetic_pe() + b"changed")
        self.record()
        with self.assertRaisesRegex(ValueError, "distribution review"):
            self.plan()

    def test_rejects_invalid_executable_even_if_reviewed(self) -> None:
        (self.payload / package.EXECUTABLE).write_bytes(b"wrong PE")
        self.record()
        with self.assertRaisesRegex(ValueError, "DOS header"):
            self.plan()

    def test_rejects_identity_version_os_and_policy_placeholders(self) -> None:
        for key, value in (("store_id", "9NT9T20F509K"), ("name", "Other.TensorNetworkEditor"),
                           ("version", "1.0.0.1"), ("name", "TBD")):
            with self.subTest(key=key, value=value):
                c = copy.deepcopy(self.contract)
                c["identity"][key] = value
                with self.assertRaises(ValueError):
                    package.render_manifest(c)
        c = copy.deepcopy(self.contract)
        c["os"]["min_version"] = "10.0.19040.0"
        with self.assertRaisesRegex(ValueError, "OS range"):
            package.render_manifest(c)
        c = copy.deepcopy(self.contract)
        c["capabilities"] = ["microphone"]
        with self.assertRaisesRegex(ValueError, "fields"):
            package.render_manifest(c)

    def test_framework_only_explicit_reviewed_dependency(self) -> None:
        c = copy.deepcopy(self.contract)
        c["runtime"] = {"route": "vclibs-reviewed", "review_ref": "fictional runtime review",
                        "framework": {"name": package.FRAMEWORK, "publisher": package.FRAMEWORK_PUBLISHER,
                                      "min_version": "14.0.24217.0"}}
        raw = package.render_manifest(c)
        xml = ET.fromstring(raw)
        f = "{" + package.FOUNDATION + "}"
        dep = xml.find(f + "Dependencies/" + f + "PackageDependency")
        self.assertEqual(dep.attrib["Name"], package.FRAMEWORK)
        c["runtime"]["framework"]["publisher"] = "CN=Another publisher"
        with self.assertRaisesRegex(ValueError, "official VCLibs"):
            package.render_manifest(c)

    def test_refuses_overlapping_stage(self) -> None:
        with self.assertRaisesRegex(ValueError, "disjoint"):
            package.stage(*self.inputs(), self.payload / "stage", confirmed=True)
        self.assertFalse((self.payload / "stage").exists())


if __name__ == "__main__":
    unittest.main()
