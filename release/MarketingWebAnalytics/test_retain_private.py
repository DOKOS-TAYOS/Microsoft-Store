import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import retain_private as target


class RetentionContractTests(unittest.TestCase):
    def test_exact_inputs(self):
        target.verify_pins()

    def test_refuse_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "changed"
            p.write_bytes(b"changed")
            with patch.object(target, "PINS", {p: "0" * 64}):
                with self.assertRaises(ValueError):
                    target.verify_pins()

    def test_verify_exact_wheelhouse_and_reject_extra_missing_changed(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            records = []
            for n in range(34):
                p = folder / f"{n}.whl"
                p.write_bytes(str(n).encode())
                records.append({"filename": p.name, "bytes": p.stat().st_size,
                                "sha256": target.digest(p)})
            target.verify_wheels(folder, records)
            p = folder / "extra.whl"
            p.write_bytes(b"extra")
            with self.assertRaises(ValueError):
                target.verify_wheels(folder, records)
            p.unlink()
            p = folder / "0.whl"
            p.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                target.verify_wheels(folder, records)
            p.unlink()
            with self.assertRaises(ValueError):
                target.verify_wheels(folder, records)

    def test_no_inherited_pip_index_or_credentials(self):
        with patch.dict(os.environ, {"PIP_INDEX_URL": "not-a-real-index",
                                     "PIP_TRUSTED_HOST": "not-a-real-host",
                                     "PIP_FIND_LINKS": "not-a-real-path",
                                     "PYTHONPATH": "not-a-real-path"}):
            result = target.clean_pip_env()
            for key in ("PIP_INDEX_URL", "PIP_TRUSTED_HOST", "PIP_FIND_LINKS", "PYTHONPATH"):
                self.assertNotIn(key, result)
            self.assertEqual(result["PIP_CONFIG_FILE"], os.devnull)


if __name__ == "__main__":
    unittest.main()
