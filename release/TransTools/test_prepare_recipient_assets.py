"""Synthetic material selection only; no real source asset or release is created."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from prepare_recipient_assets import SCHEMA, VERSION, prepare, project
from source_materials import SCHEMA as PRIVATE_SCHEMA, encode_manifest, read_manifest


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class RecipientAssetsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[3])
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.private, self.payload, self.output = root / "private", root / "payload", root / "out"
        self.private.mkdir()
        self.payload.mkdir()
        self.source = "internal-retention/source.c"
        self.record = "private-review.txt"
        self.content = b"/* synthetic */\n"
        (self.private / self.source).parent.mkdir()
        (self.private / self.source).write_bytes(self.content)
        (self.private / self.record).write_bytes(b"not for recipients")
        rows = []
        for path, kind in ((self.source, "source_file"), (self.record, "review_record")):
            data = (self.private / path).read_bytes()
            rows.append({"path": path, "bytes": len(data), "sha256": digest(data),
                         "kind": kind, "decision_ids": ["sndfile.review"]})
        self.candidate, self.package = "a" * 64, "b" * 64
        manifest = {"schema": PRIVATE_SCHEMA, "candidate_ledger_sha256": self.candidate,
                    "decisions": [{"decision_id": "sndfile.review", "disposition": "reviewed",
                                   "review_ref": "synthetic", "record_path": self.record}], "materials": rows}
        raw = encode_manifest(manifest)
        self.manifest_sha = digest(raw)
        self.manifest = read_manifest(raw, self.manifest_sha)
        self.name = f"transtools-{VERSION}-sndfile.zip"
        self.plan = {"schema": SCHEMA, "version": VERSION, "private_manifest_sha256": self.manifest_sha,
                     "candidate_ledger_sha256": self.candidate, "unsigned_msix_sha256": self.package,
                     "assets": [{"name": self.name, "members": [{"source": self.source, "path": "source.c"}]}]}

    def select(self) -> list:
        return project(self.plan, self.manifest, self.manifest_sha, self.candidate, self.package)

    def test_exact_selected_members_and_index(self) -> None:
        index = prepare(self.private, self.payload, self.output, self.select(), self.candidate, self.package)
        with ZipFile(self.output / self.name) as archive:
            self.assertEqual(archive.namelist(), ["source.c"])
            self.assertEqual(archive.read("source.c"), self.content)
        self.assertEqual(index, json.loads((self.output / "recipient-index.json").read_text()))
        self.assertNotIn(self.source, json.dumps(index))
        self.assertNotIn(self.record, json.dumps(index))
        self.assertEqual(index["assets"][0]["sha256"], digest((self.output / self.name).read_bytes()))

    def test_wrong_package_hash_or_unreviewed_decision(self) -> None:
        bad = copy.deepcopy(self.manifest)
        bad["decisions"][0]["disposition"] = "unresolved"
        with self.assertRaises(ValueError):
            project(self.plan, bad, self.manifest_sha, self.candidate, self.package)
        self.plan["unsigned_msix_sha256"] = "c" * 64
        with self.assertRaises(ValueError):
            self.select()

    def test_private_record_and_private_binary_rejected(self) -> None:
        self.plan["assets"][0]["members"][0]["source"] = self.record
        with self.assertRaises(ValueError):
            self.select()
        self.plan["assets"][0]["members"][0] = {"source": self.source, "path": "signing.pfx"}
        with self.assertRaises(ValueError):
            self.select()

    def test_traversal_and_case_collision(self) -> None:
        members = self.plan["assets"][0]["members"]
        members.append({"source": self.source, "path": "SOURCE.C"})
        with self.assertRaises(ValueError):
            self.select()
        members[1]["path"] = "../source.c"
        with self.assertRaises(ValueError):
            self.select()

    def test_mutated_selected_input_and_output_overlap(self) -> None:
        selected = self.select()
        with self.assertRaises(ValueError):
            prepare(self.private, self.payload, self.private / "output", selected, self.candidate, self.package)
        (self.private / self.source).write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            prepare(self.private, self.payload, self.output, selected, self.candidate, self.package)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
