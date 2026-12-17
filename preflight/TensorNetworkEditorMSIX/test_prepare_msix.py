"""Recipe-only tests; synthetic identities never produce an MSIX."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

from pack_private import inspect_unsigned_msix
from prepare_msix import (
    ASSETS, EXECUTABLE, FOUNDATION, ICON, MIN_WINDOWS, RESCAP, REVIEWED, UAP, UAP10,
    create_assets, load_confirmed_identity, make_manifest, read_reviewed_inventory, stage,
    validate_identity, verify_tree,
)


def synthetic_identity() -> dict[str, str]:
    # In-memory schema fixture only, not a reserved Store identity.
    return {
        "name": "Synthetic.RecipeTest",
        "publisher": "CN=SYNTHETIC SCHEMA TEST ONLY",
        "publisher_display_name": "Synthetic fixture",
        "store_id": "000000000000",
        "display_name": "Synthetic fixture",
        "version": "1.1.1.0",
    }


class IdentityTests(unittest.TestCase):
    def test_explicit_desktop_schema(self) -> None:
        identity = synthetic_identity()
        root = ET.fromstring(make_manifest(identity))
        ns = {"f": FOUNDATION, "uap": UAP, "rescap": RESCAP}
        self.assertEqual(root.find("f:Identity", ns).attrib, {
            "Name": identity["name"], "Publisher": identity["publisher"],
            "Version": identity["version"], "ProcessorArchitecture": "x64",
        })
        app = root.find("f:Applications/f:Application", ns)
        self.assertEqual(app.attrib, {
            "Id": "App", "Executable": EXECUTABLE,
            f"{{{UAP10}}}RuntimeBehavior": "win32App", f"{{{UAP10}}}TrustLevel": "mediumIL",
        })
        self.assertEqual(root.find("f:Dependencies/f:TargetDeviceFamily", ns).attrib, {
            "Name": "Windows.Desktop", "MinVersion": MIN_WINDOWS,
            "MaxVersionTested": MIN_WINDOWS,
        })
        self.assertEqual(
            [child.attrib for child in root.find("f:Capabilities", ns)],
            [{"Name": "runFullTrust"}],
        )
        self.assertEqual(
            app.find("uap:VisualElements", ns).get("Square44x44Logo"),
            r"Assets\Square44x44Logo.png",
        )
        self.assertNotIn("AppxSignature", ET.tostring(root).decode())

    def test_unknown_missing_or_reused_identity_fails(self) -> None:
        for key, value in (
            ("name", "Alejandro-Mata-Ali.RegressionLab"),
            ("store_id", "9NMFN3JQW7N9"),
            ("display_name", "DifferentialLab"),
            ("name", "Alejandro-Mata-Ali.TransTools"),
            ("store_id", "9NZBTTF6K2WZ"),
            ("display_name", "TransTools"),
            ("version", "1.2.3.4"),
            ("version", "0.1.0.0"),
            ("version", "1.65536.0.0"),
            ("version", "1.01.0.0"),
            ("publisher", ""),
        ):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    validate_identity({**synthetic_identity(), key: value})
        with self.assertRaises(ValueError):
            validate_identity({"name": "Synthetic.RecipeTest"})

    def test_owner_confirmed_distinct_identity(self) -> None:
        directory = Path(__file__).resolve().parent
        actual = load_confirmed_identity(directory / "store_identity.json")
        self.assertEqual(actual["name"], "Alejandro-Mata-Ali.TensorNetworkEditor")
        self.assertEqual(actual["publisher"], "CN=C9F72B23-F122-4038-8C0F-6C4448ADE087")
        self.assertEqual(actual["publisher_display_name"], "Alejandro-Mata-Ali")
        self.assertEqual(actual["store_id"], "9NT9T20F509K")
        self.assertEqual(actual["display_name"], "Tensor Network Editor")
        self.assertEqual(actual["version"], "1.1.1.0")
        root = ET.fromstring(make_manifest(actual))
        ns = {"f": FOUNDATION}
        self.assertEqual(root.find("f:Identity", ns).attrib, {
            "Name": actual["name"], "Publisher": actual["publisher"],
            "Version": actual["version"], "ProcessorArchitecture": "x64",
        })
        other = directory.parent / "TransToolsMSIX" / "store_identity.json"
        with self.assertRaises(ValueError):
            load_confirmed_identity(other)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "identity.json"
            path.write_text(json.dumps({**actual, "store_id": "000000000000"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_confirmed_identity(path)
            path.write_text(json.dumps({**actual, "version": "1.1.2.0"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_confirmed_identity(path)

    def test_no_confirmation_no_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            with self.assertRaises(ValueError):
                stage(path / "frozen", path / "inv", "0"*64, path / "identity",
                      path / "stage", confirmed_identity=False)
            self.assertFalse((path / "stage").exists())


class InventoryTests(unittest.TestCase):
    def test_exact_native_and_inventory_pins(self) -> None:
        rows = [{"path": name, "bytes": 1, "sha256": digest}
                for name, digest in REVIEWED.items()]
        rows.append({"path": EXECUTABLE, "bytes": 1, "sha256": "0"*64})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "inventory.json"

            def write(data: list[dict]) -> str:
                payload = json.dumps(data).encode()
                path.write_bytes(payload)
                return hashlib.sha256(payload).hexdigest()

            digest = write(rows)
            self.assertEqual(len(read_reviewed_inventory(path, digest)), len(rows))
            with self.assertRaises(ValueError):
                read_reviewed_inventory(path, "1"*64)
            for name in ("../outside", "_internal/torch/x.dll", "Assets/foo.png",
                         "_internal/Unrelated:stream", "_internal/msvcp140-old.dll"):
                with self.subTest(name=name):
                    updated = rows + [{"path": name, "bytes": 1, "sha256": "1"*64}]
                    with self.assertRaises(ValueError):
                        read_reviewed_inventory(path, write(updated))
            with self.assertRaises(ValueError):
                read_reviewed_inventory(path, write(rows[1:]))

    def test_changed_extra_and_missing_file_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / "content.txt"
            file.write_bytes(b"synthetic")
            rows = {file.name: {"path": file.name, "bytes": 9,
                                "sha256": hashlib.sha256(b"synthetic").hexdigest()}}
            verify_tree(root, rows)
            file.write_bytes(b"incorrect")
            with self.assertRaises(ValueError):
                verify_tree(root, rows)
            file.write_bytes(b"synthetic")
            extra = root / "extra"
            extra.write_bytes(b"x")
            with self.assertRaises(ValueError):
                verify_tree(root, rows)
            extra.unlink()
            file.unlink()
            with self.assertRaises(ValueError):
                verify_tree(root, rows)


class ArtworkTests(unittest.TestCase):
    def test_derived_assets_dimensions_and_transparency(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            icon = root / "fixture.ico"
            image = Image.new("RGBA", (256, 256))
            ImageDraw.Draw(image).rectangle((16, 54, 239, 201), fill=(24, 55, 120, 255))
            image.save(icon, format="ICO", sizes=[(256, 256)])
            create_assets(icon, root / "Assets")
            self.assertEqual(len(list((root / "Assets").iterdir())), 6)
            for name, base in ASSETS.items():
                for scale, suffix in ((1, ""), (2, ".scale-200")):
                    with Image.open(root / "Assets" / (name + suffix + ".png")) as actual:
                        self.assertEqual(actual.size, (base*scale, base*scale))
                        self.assertEqual(actual.mode, "RGBA")
                        self.assertEqual(actual.getpixel((0, 0))[3], 0)


    @unittest.skipUnless(os.environ.get("TNE_CANONICAL_ICON"), "Exact upstream artwork in CI")
    def test_exact_upstream_artwork(self) -> None:
        icon = Path(os.environ["TNE_CANONICAL_ICON"])
        self.assertEqual(hashlib.sha256(icon.read_bytes()).hexdigest(), REVIEWED[ICON])
        with tempfile.TemporaryDirectory() as temp:
            assets = Path(temp) / "Assets"
            create_assets(icon, assets)
            for name, base in ASSETS.items():
                for scale, suffix in ((1, ""), (2, ".scale-200")):
                    with Image.open(assets / (name + suffix + ".png")) as actual:
                        self.assertEqual(actual.size, (base*scale, base*scale))
                        self.assertEqual(actual.mode, "RGBA")
                        self.assertIsNotNone(actual.getbbox())
                        alpha = actual.getchannel("A")
                        self.assertLess(alpha.getbbox()[3]-alpha.getbbox()[1], base*scale)


class UnsignedPackageInspectionTests(unittest.TestCase):
    def test_exact_payload_and_metadata(self) -> None:
        # A ZIP fixture exercises only inspection, never MakeAppx or a real MSIX.
        staged = {"AppxManifest.xml": b"synthetic manifest", "Assets/test.png": b"fixture"}
        expected = {
            name: {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            for name, data in staged.items()
        }
        metadata = {"AppxBlockMap.xml": b"fixture", "[Content_Types].xml": b"fixture"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.zip"

            def write(contents: dict[str, bytes]) -> None:
                with zipfile.ZipFile(path, "w") as archive:
                    for name, data in contents.items():
                        archive.writestr(name, data)

            write({**staged, **metadata})
            report = inspect_unsigned_msix(path, expected)
            self.assertEqual(report["payload_files"], 2)
            self.assertEqual(report["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            for content in (
                {**staged, **metadata, "AppxSignature.p7x": b"unexpected"},
                {**staged, **metadata, "unexpected.txt": b"extra"},
                {**staged, **metadata, "assets/Test.png": b"duplicate"},
                {**staged, **metadata, "AppxManifest.xml": b"altered"},
                {"AppxManifest.xml": staged["AppxManifest.xml"], **metadata},
                {**staged, "AppxBlockMap.xml": b"fixture"},
            ):
                with self.subTest(entries=list(content)):
                    write(content)
                    with self.assertRaises(ValueError):
                        inspect_unsigned_msix(path, expected)


if __name__ == "__main__":
    unittest.main()
