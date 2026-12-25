"""Synthetic end-to-end gate composition only; never execute the PE fixtures."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import package_postflight as pp
import manifest_contract as mc
import notice_bundle as nb
import review_candidate as rc
import source_materials as sm
from final_file_ledger import capture_tree, encode_ledger, ledger_digest
from sbom_aliases import native_components
from test_manifest_contract import synthetic_pe, synthetic_png


def raw_json(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write(root, rel, raw):
    path = root.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return {"path": rel, "bytes": len(raw), "sha256": ledger_digest(raw)}


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.frozen, self.assets, self.private = [self.root / p for p in ("app", "art", "private")]
        for path in (self.frozen, self.assets, self.private):
            path.mkdir()
        self.exe = write(self.frozen, "TransTools.exe", synthetic_pe())
        # Synthetic PE, not PortAudio, same fixture length; patch only the
        # expected digest inside these tests. Production constant unchanged.
        audio = synthetic_pe().ljust(307712, b"\x00")
        self.audio = write(self.frozen, rc.PORTAUDIO, audio)
        self.fixture_pin = patch.object(rc, "PORTAUDIO_SHA", self.audio["sha256"])
        self.fixture_pin.start()
        self.addCleanup(self.fixture_pin.stop)
        self.notice_root = "notices"
        n = write(self.frozen / self.notice_root, "sample/LICENSE.txt", b"Synthetic fixture notice only\n")
        component = {"component_id": "sample", "source": {"reference": "synthetic material", "sha256": "a"*64}}
        self.roster = [component]
        self.notice = {"schema": nb.SCHEMA, "components": [dict(component, disposition="reviewed",
                       review_ref="synthetic review", notices=[dict(n, source_member="LICENSE.txt")])]}
        self.rows = capture_tree(self.frozen)
        self.freeze_raw = encode_ledger(self.rows)
        self.freeze_sha = ledger_digest(self.freeze_raw)
        natives = [rc.PORTAUDIO, "TransTools.exe"]
        files = [dict(r, machine="x64") if r["path"] in natives else r for r in self.rows]
        self.inventory = {"entry": "TransTools.exe", "file_count": len(files), "pe_count": 2,
                          "pe_architectures": {"x64": 2}, "files": files, "portaudio": dict(self.audio,machine="x64")}
        self.sbom = {"bomFormat": "CycloneDX", "specVersion": "1.6", "metadata": {"component": {"bom-ref": "app", "type": "application", "name": "fixture"}},
                     "components": native_components(self.rows, natives)}
        assets = []
        for role in sorted(mc.BASE_PATHS):
            size = mc.APPROVED_SHAPES[role]
            row = write(self.assets, role.removeprefix("Assets/"), synthetic_png(size, size))
            row["path"] = role
            assets.append(dict(row, width=size, height=size, source_review_ref="synthetic review"))
        self.contract = {"schema": mc.SCHEMA, "identity": dict(mc._RESERVATION), "version_review_ref": "synthetic review",
                         "architecture": "x64", "entry": self.exe,
                         "process": {"application_id": "App", "runtime_behavior":"win32App","trust_level":"mediumIL"},
                         "os": {"device_family":"Windows.Desktop", "min_version":"10.0.26100.0", "max_version_tested":"10.0.26100.0", "review_ref":"synthetic review"},
                         "capabilities":["runFullTrust"], "capability_review_ref":"synthetic review", "resource_languages":["en-US"],
                         "metadata_review_ref":"synthetic review", "description":"Synthetic fixture only", "background_color":"transparent",
                         "assets_review_ref":"synthetic review", "assets":assets}
        src = write(self.private, "sources/sample.tar", b"synthetic source archive")
        review = write(self.private, "review/decision.txt", b"synthetic decision record")
        self.sources = {"schema": "tt-private-source-materials-v1", "candidate_ledger_sha256": self.freeze_sha,
                        "decisions": [{"decision_id":"sample-source", "disposition":"reviewed", "review_ref":"fixture#decision", "record_path":review["path"]}],
                        "materials": [dict(src,kind="source_archive",decision_ids=["sample-source"]),
                                      dict(review,kind="review_record",decision_ids=["sample-source"])]}

    def evidence(self):
        return {"freeze_ledger":self.freeze_raw, "native_inventory":raw_json(self.inventory),
                "manifest_contract":mc.encode_contract(self.contract), "notice_manifest":nb.encode_manifest(self.notice),
                "notice_components":raw_json(self.roster), "source_manifest":sm.encode_manifest(self.sources), "sbom":raw_json(self.sbom)}

    def plan(self, evidence):
        return rc.encode_plan({"schema":rc.SCHEMA,"notice_root":self.notice_root,
                               "evidence_sha256":{k:ledger_digest(v) for k,v in evidence.items()}})

    def check(self, evidence=None, plan=None, trusted=None, **roots):
        evidence = self.evidence() if evidence is None else evidence
        plan = self.plan(evidence) if plan is None else plan
        return rc.verify_candidate(plan_raw=plan,trusted_plan_sha256=ledger_digest(plan) if trusted is None else trusted,
                   evidence=evidence, frozen=roots.get("frozen",self.frozen), assets=roots.get("assets",self.assets),
                   private_sources=roots.get("private_sources",self.private))

    def test_exact_coordinated_fixture(self):
        result = self.check()
        self.assertTrue(result["technical_input_match"])
        self.assertEqual(result["native_paths"],2)
        self.assertFalse(result["distribution_authorized"])
        self.assertFalse(result["minimum_windows_validated"])
        self.assertEqual(result["legal_clearance"],"not_assessed")

    def test_pins_are_independent(self):
        e=self.evidence(); plan=self.plan(e)
        e["sbom"]+=b" "
        with self.assertRaises(ValueError): self.check(e,plan)
        with self.assertRaises(ValueError): self.check(trusted="0"*64)

    def test_missing_and_extra_evidence(self):
        for key in rc.EVIDENCE:
            with self.subTest(key=key):
                e=self.evidence();plan=self.plan(e);del e[key]
                with self.assertRaises(ValueError):self.check(e,plan)
        e=self.evidence();plan=self.plan(e);e["unexpected"]=b"{}"
        with self.assertRaises(ValueError):self.check(e,plan)

    def test_ledger_inventory_join_and_actual_pe_scope(self):
        inv=copy.deepcopy(self.inventory)
        self.inventory["files"][0]["sha256"]="0"*64
        with self.assertRaises(ValueError):self.check()
        self.inventory=inv
        self.inventory["files"]=[{k:v for k,v in row.items() if k != "machine"} for row in inv["files"]]
        with self.assertRaises(ValueError):self.check()

    def test_wrong_entry_and_portaudio(self):
        self.inventory["entry"]="TransToolsProbe.exe"
        with self.assertRaises(ValueError):self.check()
        self.inventory["entry"]="TransTools.exe"
        self.inventory["portaudio"]["sha256"]="0"*64
        with self.assertRaises(ValueError):self.check()

    def test_portaudio_non_pe_variant_rejected(self):
        extra = write(self.frozen, "_internal/_sounddevice_data/portaudio-binaries/libportaudio.dylib", b"foreign fixture")
        self.inventory["files"].append(extra)
        self.inventory["file_count"] += 1
        raw = raw_json(self.inventory)
        with self.assertRaises(ValueError):
            rc.verify_native_inventory(self.frozen, capture_tree(self.frozen), raw, ledger_digest(raw))

    def test_notice_prefix_exact_spelling(self):
        self.notice_root = "Notices"
        with self.assertRaises(ValueError): self.check()

    def test_no_source_cross_candidate_or_unresolved(self):
        self.sources["candidate_ledger_sha256"]="0"*64
        with self.assertRaises(ValueError):self.check()
        self.sources["candidate_ledger_sha256"]=self.freeze_sha
        self.sources["decisions"][0]["disposition"]="unresolved"
        with self.assertRaises(ValueError):self.check()

    def test_no_material_root_overlap(self):
        with self.assertRaises(ValueError):self.check(private_sources=self.frozen)
        with self.assertRaises(ValueError):self.check(assets=self.frozen)

    def test_notice_roster_and_actual_freeze_bytes(self):
        self.roster[0]["component_id"]="other"
        with self.assertRaises(ValueError):self.check()
        self.roster[0]["component_id"]="sample"
        (self.frozen / "notices/sample/LICENSE.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):self.check()

    def test_sbom_missing_native_alias(self):
        self.sbom["components"].pop()
        with self.assertRaises(ValueError):self.check()

    def test_duplicate_json_and_noncanonical_plan(self):
        e=self.evidence();e["sbom"]=b'{"bomFormat":"CycloneDX","bomFormat":"CycloneDX"}'
        with self.assertRaises(ValueError): self.check(e)
        with self.assertRaises(ValueError):self.check(plan=self.plan(self.evidence())+b"\n")

    def test_private_material_copied_under_public_name_rejected(self):
        data = (self.frozen / "notices/sample/LICENSE.txt").read_bytes()
        copied = write(self.private, "sources/sample.tar", data)
        self.sources["materials"][0].update(copied)
        with self.assertRaises(ValueError): self.check()

    def test_composed_package_gate_and_external_staged_pin(self):
        from test_package_postflight import PackageTests
        payload = {r["path"]: self.frozen.joinpath(*r["path"].split("/")).read_bytes()
                   for r in self.rows}
        payload.update({r["path"]: (self.assets / r["path"].removeprefix("Assets/")).read_bytes()
                        for r in self.contract["assets"]})
        evidence = self.evidence()
        contract_sha = ledger_digest(evidence["manifest_contract"])
        payload["AppxManifest.xml"] = mc.render_manifest(evidence["manifest_contract"], contract_sha)
        fixture = PackageTests(methodName="test_exact_stored_package")
        fixture.payload, fixture.path = payload, self.root / "synthetic-package.zip"
        path = fixture.make()
        package = path.read_bytes()
        plan = self.plan(evidence)
        staged = pp.staged_ledger(self.freeze_raw, self.freeze_sha,
                                  evidence["manifest_contract"], contract_sha)
        kwargs = dict(plan_raw=plan, trusted_plan_sha256=ledger_digest(plan), evidence=evidence,
                      frozen=self.frozen, assets=self.assets, private_sources=self.private,
                      package=path, package_size=len(package), package_sha256=ledger_digest(package),
                      staged_raw=staged, trusted_staged_sha256=ledger_digest(staged))
        result = rc.verify_candidate_and_unsigned_package(**kwargs)
        self.assertTrue(result["candidate_review"]["technical_input_match"])
        self.assertFalse(result["unsigned_package_review"]["sdk_validated"])
        kwargs["trusted_staged_sha256"] = "0" * 64
        with self.assertRaises(ValueError): rc.verify_candidate_and_unsigned_package(**kwargs)

    def test_pe_classifier_rejects_malformed_and_wrong_arch(self):
        path=self.root / "bad.dll"
        for data in (b"MZ", b"not PE", synthetic_pe(machine=0x14c),synthetic_pe(magic=0x10b)):
            path.write_bytes(data)
            with self.assertRaises(ValueError):rc.pe_machine(path,len(data))
        path.write_bytes(synthetic_pe())
        self.assertEqual(rc.pe_machine(path,path.stat().st_size),"x64")


if __name__ == "__main__":
    unittest.main()
