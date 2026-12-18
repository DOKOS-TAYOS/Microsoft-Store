import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from inspect_locked_wheels import inspect
from record_wheelhouse import record


class InspectLockedWheelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.wheels = self.root / "wheels"
        self.wheels.mkdir()
        self.req = self.root / "requirements.txt"
        self.req.write_text("example>=1\n")
        header = bytearray(80)
        header[:2] = b"MZ"
        header[60:64] = (64).to_bytes(4, "little")
        header[64:68] = b"PE\0\0"
        header[68:70] = (0x8664).to_bytes(2, "little")
        self.pe = bytes(header)
        self.wheel = self.wheels / "example-1-py3-none-any.whl"
        with ZipFile(self.wheel, "w") as z:
            z.writestr("example-1.dist-info/METADATA", "Metadata-Version: 2.4\nName: example\nVersion: 1\n")
            z.writestr("example-1.dist-info/licenses/LICENSE", "Synthetic UTF-8 notice\n")
            z.writestr("example/NOTICE.bin", b"\x00\xff")
            z.writestr("example/example.dll", self.pe)
        self.lock = self.root / "lock.txt"
        self.lock.write_bytes(record(self.wheels, self.req)[0].encode("utf-8"))

    def test_exact_native_hash_and_notice_text(self):
        item = inspect(self.wheels, self.req, self.lock)["wheels"][0]
        native = item["native"][0]
        self.assertEqual(native["format"], "PE-0x8664")
        self.assertEqual(native["sha256"], hashlib.sha256(self.pe).hexdigest())
        self.assertIn("Synthetic UTF-8 notice", item["notices"][0]["utf8_text"])
        self.assertNotIn("utf8_text", item["notices"][1])

    def test_refuse_changed_wheel(self):
        with ZipFile(self.wheel, "a") as z:
            z.writestr("extra.txt", "change")
        with self.assertRaisesRegex(ValueError, "exactly match"):
            inspect(self.wheels, self.req, self.lock)


if __name__ == "__main__":
    unittest.main()
