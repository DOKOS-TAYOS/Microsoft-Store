"""Portable fixture-integrity tests; actual roundtrip and native rejection run in CI."""
import struct
import unittest

from mat4_probe import CHANNELS, FRAMES, SAMPLE_RATE, ENDIANS, fixture_dimension_offsets, one_negative_dimension


def fixture(endian):
    prefix, marker = ENDIANS[endian]
    # Independent minimal synthetic matrix layout; no arbitrary malformed inputs.
    return (struct.pack(prefix + "5i11sd", marker, 1, 1, 0, 11, b"samplerate\0", SAMPLE_RATE)
            + struct.pack(prefix + "5i9s6d", marker, CHANNELS, FRAMES, 0, 9, b"wavedata\0",
                          .125, -.125, .25, -.25, .5, -.5))


class Mat4ProbeTests(unittest.TestCase):
    def test_exact_tiny_fixture_and_single_dimension_mutation(self):
        for endian, (prefix, _) in ENDIANS.items():
            with self.subTest(endian=endian):
                raw = fixture(endian)
                rows, cols = fixture_dimension_offsets(raw, endian)
                self.assertEqual(struct.unpack_from(prefix + "ii", raw, rows), (CHANNELS, FRAMES))
                for name, pos in (("rows", rows), ("cols", cols)):
                    changed = one_negative_dimension(raw, endian, name)
                    self.assertEqual(changed[:pos], raw[:pos])
                    self.assertEqual(changed[pos + 4:], raw[pos + 4:])
                    self.assertEqual(struct.unpack_from(prefix + "i", changed, pos)[0], -1)

    def test_fixture_layout_must_match(self):
        raw = fixture("LITTLE")
        for invalid in (raw[:-1], raw + b"\x00", b"\xff" + raw[1:]):
            with self.assertRaises(RuntimeError):
                fixture_dimension_offsets(invalid, "LITTLE")
        with self.assertRaises(RuntimeError):
            fixture_dimension_offsets(raw, "BIG")
        with self.assertRaises(RuntimeError):
            one_negative_dimension(raw, "LITTLE", "unknown")
