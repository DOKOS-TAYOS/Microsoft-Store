"""Portable fixture tests; these do not verify the retained Windows TARs."""
from __future__ import annotations

import copy
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from typing import Any

from collect_shared_ilp64_notices import PREFIX, collect, project
from derive_tne import row, sha
from prepare_tt_exact_source_archives import git_blob


class TestSharedILP64Notices(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.hub = Path(self.tmp.name) / "hub"
        self.hub.mkdir()
        self.src = Path(self.tmp.name) / "sources"
        self.src.mkdir()
        self.plan: dict[str, Any] = {"notice_files": [], "private_source_inputs": []}
        self.data: dict[str, bytes] = {}
        for i in range(15):
            name = PREFIX + f"references/{i}.txt"
            data = f"Synthetic reference {i}\n".encode()
            destination = self.hub / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            rec = {"tne_destination": name, "bytes": len(data), "sha256": sha(data), "git_blob": git_blob(data)}
            if i < 7:
                rec.update(source_kind="tar_member", archive=f"source-{int(i >= 4)}.tar", member=f"license-{i}")
            else:
                rec.update(source_kind="hub_file", source=f"reference/{i}.txt")
                f = self.hub / rec["source"]
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
            self.plan["notice_files"].append(rec)
            self.data[name] = data
        for i in range(2):
            name = f"source-{i}.tar"
            with tarfile.open(self.src / name, "w") as archive:
                for rec in self.plan["notice_files"]:
                    if rec.get("archive") == name:
                        data = self.data[rec["tne_destination"]]
                        info = tarfile.TarInfo(rec["member"])
                        info.size = len(data)
                        archive.addfile(info, io.BytesIO(data))
            data = (self.src / name).read_bytes()
            self.plan["private_source_inputs"].append({"file": name, "bytes": len(data), "sha256": sha(data)})
        dll = row("_internal/numpy.libs/fixture.dll", b"not an executable")
        original = row(PREFIX + "LICENSE.txt", b"fixture original notice")
        self.base = {r["path"]: r for r in (dll, original)}
        self.plan["applies_to"] = {"dll_sha256": dll["sha256"], "retain_original_notice": original}

    def test_exact_additions_and_unchanged_base(self) -> None:
        original = copy.deepcopy(self.base)
        actual = collect(self.hub, self.src, self.plan)
        self.assertEqual(actual, self.data)
        expected = project(self.base, actual, self.plan)
        self.assertEqual(len(expected), 17)
        self.assertEqual(self.base, original)
        self.assertEqual({k: expected[k] for k in original}, original)

    def test_reject_modified_tar(self) -> None:
        with (self.src / "source-0.tar").open("ab") as stream:
            stream.write(b"corrupt")
        with self.assertRaisesRegex(ValueError, "archive differs"):
            collect(self.hub, self.src, self.plan)

    def test_reject_wrong_member_even_with_updated_fixture_tar_pin(self) -> None:
        path = self.src / "source-0.tar"
        with tarfile.open(path, "w") as archive:
            info = tarfile.TarInfo("license-0")
            data = b"wrong reference text!!\n"
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        self.plan["private_source_inputs"][0].update(bytes=path.stat().st_size, sha256=sha(path.read_bytes()))
        with self.assertRaises(ValueError):
            collect(self.hub, self.src, self.plan)

    def test_reject_changed_staged_blob(self) -> None:
        # Alter the independent Git identity while leaving the actual bytes untouched.
        self.plan["notice_files"][0]["git_blob"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "Git blob differs"):
            collect(self.hub, self.src, self.plan)

    def test_reject_missing_original_notice_or_dll(self) -> None:
        for path in self.base:
            incomplete = {p: r for p, r in self.base.items() if p != path}
            with self.assertRaisesRegex(ValueError, "original wheel notice required"):
                project(incomplete, self.data, self.plan)

    def test_reject_existing_destination(self) -> None:
        path = next(iter(self.data))
        self.base[path.upper()] = row(path.upper(), b"previous content")
        with self.assertRaisesRegex(ValueError, "collision"):
            project(self.base, self.data, self.plan)


if __name__ == "__main__":
    unittest.main()
