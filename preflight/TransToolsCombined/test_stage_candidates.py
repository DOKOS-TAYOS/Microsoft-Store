"""Portable controls for the combined diagnostic's path, identity and map gates."""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest

import stage_candidates as stage


def row(path: str, digest: str, size: int = 1) -> dict:
    return {"path": path, "sha256": digest * 64, "bytes": size, "machine": "x64"}


def inventory() -> dict:
    files = [row("TransTools.exe", "a")] + [
        row(path, "b") for path in stage.MODULE_PATHS.values()
    ]
    return {"entry": "TransTools.exe", "file_count": len(files), "pe_count": len(files),
            "pe_architectures": {"x64": len(files)}, "files": files}


def candidates() -> tuple[dict, dict, dict]:
    before = inventory()
    after = copy.deepcopy(before)
    expected = {}
    for key, path in stage.REPLACEMENTS.items():
        updated = row(path, "c", 2)
        idx = next(i for i, r in enumerate(after["files"]) if r["path"] == path)
        after["files"][idx] = updated
        expected[key] = stage.identity(updated)
    return before, after, expected


class CombinedStageTests(unittest.TestCase):
    def test_exact_delta(self) -> None:
        before, after, expect = candidates()
        result = stage.validate_delta(before, after, expect)
        self.assertEqual({x["after"]["path"] for x in result}, set(stage.REPLACEMENTS.values()))

    def test_reject_unchanged_payload_mutation(self) -> None:
        before, after, expect = candidates()
        after["files"][0]["sha256"] = "d" * 64
        with self.assertRaisesRegex(ValueError, "unexpected or missing"):
            stage.validate_delta(before, after, expect)

    def test_reject_wrong_candidate_hash(self) -> None:
        before, after, expect = candidates()
        expect["lp64"]["sha256"] = "e" * 64
        with self.assertRaisesRegex(ValueError, "staged identity"):
            stage.validate_delta(before, after, expect)

    def test_reject_missing_replacement(self) -> None:
        before, after, expect = candidates()
        path = stage.REPLACEMENTS["libsndfile"]
        idx = next(i for i, r in enumerate(after["files"]) if r["path"] == path)
        after["files"][idx] = before["files"][idx]
        with self.assertRaisesRegex(ValueError, "unexpected or missing"):
            stage.validate_delta(before, after, expect)

    def test_reject_path_rename(self) -> None:
        before, after, expect = candidates()
        after["files"][0]["path"] = "TRANSTOOLS.EXE"
        with self.assertRaisesRegex(ValueError, "path roster"):
            stage.validate_delta(before, after, expect)

    def test_reject_case_collision(self) -> None:
        before = inventory()
        before["files"][1]["path"] = "TRANSTOOLS.EXE"
        with self.assertRaisesRegex(ValueError, "Case-colliding"):
            stage.indexed(before)

    def test_root_providers_preserve_actual_r163_path_spelling(self) -> None:
        inv = inventory()
        roots = {"msvcp140.dll": "_internal/MSVCP140.dll",
                 "vcomp140.dll": "_internal/VCOMP140.DLL",
                 "vcruntime140.dll": "_internal/VCRUNTIME140.dll",
                 "vcruntime140_1.dll": "_internal/VCRUNTIME140_1.dll"}
        inv["files"].extend([row(path, "d") for path in roots.values()])
        # A same-name nested provider is NOT the root.
        inv["files"].append(row("_internal/sklearn/.libs/msvcp140.dll", "e"))
        inv["file_count"] = len(inv["files"])
        actual = stage.root_provider_rows(inv, set(roots))
        self.assertEqual({key: value["path"] for key, value in actual.items()}, roots)
        self.assertEqual({value["sha256"] for value in actual.values()}, {"d" * 64})

    def test_root_providers_reject_missing_nested_only_and_wrong_machine(self) -> None:
        inv = inventory()
        inv["files"].append(row("_internal/sklearn/.libs/msvcp140.dll", "e"))
        inv["file_count"] = len(inv["files"])
        with self.assertRaisesRegex(ValueError, "Missing or non-x64 root provider"):
            stage.root_provider_rows(inv, {"msvcp140.dll"})
        root = row("_internal/MSVCP140.dll", "d")
        root["machine"] = "x86"
        inv["files"].append(root)
        inv["file_count"] = len(inv["files"])
        with self.assertRaisesRegex(ValueError, "Missing or non-x64 root provider"):
            stage.root_provider_rows(inv, {"msvcp140.dll"})

    def test_root_providers_reject_case_collisions(self) -> None:
        inv = inventory()
        inv["files"].extend([row("_internal/MSVCP140.dll", "d"),
                             row("_internal/msvcp140.dll", "e")])
        inv["file_count"] = len(inv["files"])
        with self.assertRaisesRegex(ValueError, "Case-colliding"):
            stage.root_provider_rows(inv, {"msvcp140.dll"})

    def test_module_manifest_has_only_relative_paths(self) -> None:
        manifest = stage.module_manifest(inventory())
        self.assertEqual(set(manifest["modules"]), set(stage.MODULE_PATHS))
        for key, entry in manifest["modules"].items():
            self.assertEqual(entry["path"], stage.MODULE_PATHS[key])
            self.assertEqual(set(entry), {"path", "bytes", "sha256"})

    def test_unsafe_input_inside_staged_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            before = root / "before"
            before.mkdir()
            src = before / "candidate.dll"
            src.write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError, "outside frozen trees"):
                stage.safe_input_file(src, before, root / "after")
            stage.safe_input_file(src, root / "other", root / "after")
            with self.assertRaisesRegex(ValueError, "regular file"):
                stage.safe_input_file(before, root / "other", root / "after")

    def test_map_digest_ignores_path_but_not_member(self) -> None:
        rows = [{"basename": "Library.A", "members": ["b.o", "a.o"], "path": "one"}]
        equivalent = [{"basename": "library.a", "members": ["a.o", "b.o"], "path": "two"}]
        self.assertEqual(stage.map_digest(rows), stage.map_digest(equivalent))
        equivalent[0]["members"][0] = "c.o"
        self.assertNotEqual(stage.map_digest(rows), stage.map_digest(equivalent))

    def test_import_pairs_preserve_exact_symbols_and_exclude_delay(self) -> None:
        graph = [{"name": "KERNEL32.dll", "type": "normal", "symbols": ["Foo", "foo"]},
                 {"name": "KERNEL32.dll", "type": "delay", "symbols": ["Other"]}]
        self.assertEqual(stage.import_pairs(graph, graph=True),
                         {("kernel32.dll", "Foo"), ("kernel32.dll", "foo")})


if __name__ == "__main__":
    unittest.main()
