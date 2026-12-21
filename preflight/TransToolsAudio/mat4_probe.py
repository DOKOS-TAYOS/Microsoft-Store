"""Candidate-only small MAT4 validation controls, no user files or retained audio."""
from __future__ import annotations

import argparse
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
import struct

from wave_diagnostic import LOCKED_VERSIONS, packaged_dll, require, sha256, verify_loaded, write_json


SAMPLE_RATE = 22050
FRAMES = 3
CHANNELS = 2
ENDIANS = {"LITTLE": ("<", 0), "BIG": (">", 1000)}


def fixture_dimension_offsets(raw: bytes, endian: str) -> tuple[int, int]:
    """Verify the complete expected tiny writer output before editing one field.

    This is deliberately not a parser for arbitrary user files: only the two
    known generated matrices and their exact sizes are accepted.
    """
    prefix, marker = ENDIANS[endian]
    first_name = b"samplerate\0"
    second_name = b"wavedata\0"
    first = struct.pack(prefix + "5i", marker, 1, 1, 0, len(first_name)) + first_name
    first += struct.pack(prefix + "d", float(SAMPLE_RATE))
    second = struct.pack(prefix + "5i", marker, CHANNELS, FRAMES, 0, len(second_name)) + second_name
    header = first + second
    require(raw.startswith(header) and len(raw) == len(header) + 8 * FRAMES * CHANNELS,
            "Unexpected generated MAT4 control fixture layout")
    return len(first) + 4, len(first) + 8


def one_negative_dimension(raw: bytes, endian: str, dimension: str) -> bytes:
    rows, cols = fixture_dimension_offsets(raw, endian)
    require(dimension in {"rows", "cols"}, "Unexpected control dimension")
    changed = bytearray(raw)
    struct.pack_into(ENDIANS[endian][0] + "i", changed, rows if dimension == "rows" else cols, -1)
    return bytes(changed)


def probe(expected_sha: str) -> dict:
    site, expected = packaged_dll("candidate", expected_sha)
    import numpy as np
    import soundfile as sf

    require(Path(sf.__file__).resolve().parent == site, "Unexpected SoundFile wrapper origin")
    require({name: version(name) for name in LOCKED_VERSIONS} == LOCKED_VERSIONS,
            "Unexpected locked runtime version")
    dll = verify_loaded(sf, expected, expected_sha)
    controls = {}
    samples = np.array([[.125, -.125], [.25, -.25], [.5, -.5]], dtype=np.float64)
    for endian in ENDIANS:
        stream = BytesIO()
        require(sf.check_format("MAT4", "DOUBLE", endian), "Missing MAT4 DOUBLE control format")
        sf.write(stream, samples, SAMPLE_RATE, format="MAT4", subtype="DOUBLE", endian=endian)
        raw = stream.getvalue()
        fixture_dimension_offsets(raw, endian)
        with sf.SoundFile(BytesIO(raw), mode="r") as handle:
            require((handle.format, handle.subtype, handle.samplerate, handle.channels, handle.frames)
                    == ("MAT4", "DOUBLE", SAMPLE_RATE, CHANNELS, FRAMES),
                    "Valid MAT4 control metadata changed")
            value = handle.read(dtype="float64", always_2d=True)
            require(np.array_equal(value, samples), "Valid MAT4 control roundtrip changed")
        results = {}
        for dimension in ("rows", "cols"):
            modified = one_negative_dimension(raw, endian, dimension)
            try:
                with sf.SoundFile(BytesIO(modified), mode="r"):
                    raise RuntimeError(f"Negative MAT4 {dimension} accepted")
            except sf.LibsndfileError as error:
                code = error.code
                require(isinstance(code, int) and code > 0, "Missing native MAT4 error code")
                reason = sf._ffi.string(sf._snd.sf_error_number(code)).decode("ascii")
                require(reason == "Bad channel count.", "Unexpected native MAT4 rejection reason")
                results[dimension] = {"rejected_at_open": True, "native_error_code": code,
                                      "native_error": reason}
        require(results["rows"] == results["cols"], "MAT4 dimension rejection differs")
        controls[endian] = {"valid_roundtrip_exact": True, "frames": FRAMES, "channels": CHANNELS,
                            "sample_rate": SAMPLE_RATE, "fixture_sha256": sha256(raw),
                            "negative_dimension_controls": results}
    require(verify_loaded(sf, expected, expected_sha) == dll, "Native selection changed during MAT4 probe")
    return {"dll": dll, "controls": controls, "pass": True,
            "scope": "small candidate-only validation controls; no exploit reproduction or general security clearance"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha256")
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    require(len(args.sha256) == 64 and all(c in "0123456789abcdef" for c in args.sha256),
            "Require lowercase SHA-256")
    write_json(args.report.resolve(), probe(args.sha256))


if __name__ == "__main__":
    main()
