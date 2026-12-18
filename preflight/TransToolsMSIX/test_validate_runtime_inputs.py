import tempfile
import unittest
from pathlib import Path

from validate_runtime_inputs import floors, validate


class ValidateRuntimeInputsTests(unittest.TestCase):
    def test_exact_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            (source / "pyproject.toml").write_text(
                '[project]\ndependencies=["numpy>=2.0", "example_pkg>=1.2"]\n'
                '[project.optional-dependencies]\ndev=["ruff>=0.1"]\n', encoding="utf-8")
            (source / "requirements.txt").write_text("# runtime\nexample-pkg>=1.2\nnumpy>=2.0\n", encoding="utf-8")
            self.assertEqual(validate(source), {"example-pkg": "1.2", "numpy": "2.0"})
            (source / "requirements.txt").write_text("numpy>=2.1\nexample-pkg>=1.2\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differ"):
                validate(source)

    def test_reject_flag_url_marker_or_extra(self):
        for entry in ["--extra-index-url https://example.invalid", "pkg @ https://example.invalid/foo.whl",
                      'pkg>=1; os_name=="nt"', "pkg[extra]>=1"]:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                floors([entry])

    def test_reject_duplicate_and_empty(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            floors(["example_pkg>=1", "example-pkg>=1"])
        with self.assertRaisesRegex(ValueError, "Empty"):
            floors([])


if __name__ == "__main__":
    unittest.main()
