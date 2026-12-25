from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import Mock

import verify_runtime_install as gate


class RuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.lock = {
            name: ("0.1.0" if name == "proxy-tools" else "1.0", "a" * 64)
            for name in gate.REQUIRED
        }
        self.report = {
            "install": [
                {
                    "metadata": {"name": name, "version": release},
                    "download_info": {
                        "url": f"file:///private/{name}.whl",
                        "archive_info": {"hashes": {"sha256": digest}},
                    },
                }
                for name, (release, digest) in self.lock.items()
            ]
        }
        self.installed = {name: release for name, (release, _) in self.lock.items()}
        self.installed["pip"] = "1.0"
        self.report_digest = "b" * 64
        self.binding = {
            "schema": "proxy-tools-0.1.0-derived-wheel-binding-v1",
            "name": "proxy-tools",
            "version": "0.1.0",
            "source_sdist_sha256": gate.SDIST_SHA256,
            "derived_wheel_sha256": "a" * 64,
            "install_report_sha256": self.report_digest,
            "wheel_and_installed_module_git_blob": gate.MODULE_BLOB,
            "reviewed_source_notice_git_blob": gate.NOTICE_BLOB,
        }

    def check(self) -> None:
        gate.check_install(
            self.lock, self.report, self.installed, self.binding, self.report_digest
        )

    def test_exact_runtime(self) -> None:
        self.check()

    def test_lock_parse(self) -> None:
        raw = "\n".join(
            f"{n}=={v} --hash=sha256:{h}" for n, (v, h) in self.lock.items()
        )
        self.assertEqual(gate.read_lock(raw.encode()), self.lock)
        with self.assertRaises(ValueError):
            gate.read_lock((raw + "\n" + raw).encode())
        with self.assertRaises(ValueError):
            gate.read_lock((raw + "\n" + f"torch==1 --hash=sha256:{'a' * 64}").encode())

    def test_freeze_lock_union_and_runtime_remains_strict(self) -> None:
        runtime = {**self.lock, "packaging": ("26.4", "d" * 64)}
        tools = {
            name: ("26.4", "d" * 64) if name == "packaging" else ("1.0", "b" * 64)
            for name in gate.FREEZE_TOOLS
        }

        def data(entries: dict) -> bytes:
            return (
                "\n".join(
                    f"{n}=={v} --hash=sha256:{h}" for n, (v, h) in entries.items()
                )
            ).encode()

        union, observed = gate.read_freeze_locks(runtime, data(tools))
        self.assertEqual(observed, tools)
        self.assertEqual(union, {**runtime, **tools})
        with self.assertRaises(ValueError):
            gate.read_lock(data(union))
        with self.assertRaises(ValueError):
            gate.read_freeze_locks(runtime, data({**tools, "torch": ("1", "f" * 64)}))
        with self.assertRaises(ValueError):
            gate.read_freeze_locks(
                runtime, data({**tools, "packaging": ("26.4", "f" * 64)})
            )
        with self.assertRaises(ValueError):
            gate.read_freeze_locks(
                runtime, data({n: v for n, v in tools.items() if n != "pefile"})
            )
        with self.assertRaises(ValueError):
            gate.read_lock(data({**runtime, "setuptools": ("1", "f" * 64)}))

    def test_full_freeze_report_and_roster(self) -> None:
        self.lock.update({name: ("1.0", "b" * 64) for name in gate.FREEZE_TOOLS})
        self.report["install"].extend(
            {
                "metadata": {"name": name, "version": release},
                "download_info": {
                    "url": f"file:///private/{name}.whl",
                    "archive_info": {"hashes": {"sha256": digest}},
                },
            }
            for name, (release, digest) in self.lock.items()
            if name in gate.FREEZE_TOOLS
        )
        self.installed.update(
            {name: release for name, (release, _) in self.lock.items()}
        )
        self.check()
        self.installed["torch"] = "1.0"
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_hash(self) -> None:
        self.report["install"][0]["download_info"]["archive_info"]["hashes"][
            "sha256"
        ] = "c" * 64
        with self.assertRaises(ValueError):
            self.check()

    def test_unexpected_report_entry(self) -> None:
        self.report["install"].append(copy.deepcopy(self.report["install"][0]))
        with self.assertRaises(ValueError):
            self.check()

    def test_report_online_or_source_input(self) -> None:
        for url in (
            "https://example.test/a.whl",
            "file:///private/a.tar.gz",
            "file://server/shared/a.whl",
        ):
            self.report["install"][0]["download_info"]["url"] = url
            with self.assertRaises(ValueError):
                self.check()

    def test_extra_installed_tool(self) -> None:
        self.installed["pyinstaller"] = "6.22.3"
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_installed_version(self) -> None:
        self.installed["matplotlib"] = "other"
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_proxy_report(self) -> None:
        self.binding["install_report_sha256"] = "c" * 64
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_proxy_source(self) -> None:
        self.binding["source_sdist_sha256"] = "c" * 64
        with self.assertRaises(ValueError):
            self.check()

    def test_notice_identity_and_no_unrelated_member(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            prefix = Path(directory)
            notice = prefix / "sample.dist-info/licenses/LICENSE"
            notice.parent.mkdir(parents=True)
            data = b"synthetic notice"
            notice.write_bytes(data)
            dist = Mock()
            dist.files = [
                PurePosixPath("sample.dist-info/licenses/LICENSE"),
                PurePosixPath("sample.py"),
            ]
            dist.locate_file.side_effect = lambda record: prefix / record
            self.assertEqual(
                gate.notices(dist, prefix),
                [
                    {
                        "member": "sample.dist-info/licenses/LICENSE",
                        "bytes": len(data),
                        "sha256": gate.sha(data),
                    }
                ],
            )

    def test_notice_alternate_text_suffixes_not_source_code(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            prefix = Path(directory)
            members = [
                "fonttools.dist-info/licenses/LICENSE.external",
                "packaging.dist-info/licenses/LICENSE.APACHE",
                "packaging.dist-info/licenses/LICENSE.BSD",
                "packaging/licenses/_spdx.py",
                "packaging/licenses/__init__.py",
                "packaging/dist/LIBRARY.dll",
            ]
            dist = Mock()
            dist.files = [PurePosixPath(member) for member in members]
            dist.locate_file.side_effect = lambda record: prefix / record
            data = b"synthetic notice"
            for member in members:
                path = prefix / member
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            self.assertEqual(
                gate.notices(dist, prefix),
                [
                    {"member": member, "bytes": len(data), "sha256": gate.sha(data)}
                    for member in sorted(members[:3])
                ],
            )

    def test_notice_path_outside_environment_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            prefix = parent / "venv"
            prefix.mkdir()
            outside = parent / "LICENSE"
            outside.write_text("synthetic", encoding="utf-8")
            dist = Mock()
            dist.files = [PurePosixPath("LICENSE")]
            dist.locate_file.return_value = outside
            with self.assertRaises(ValueError):
                gate.notices(dist, prefix)


if __name__ == "__main__":
    unittest.main()
