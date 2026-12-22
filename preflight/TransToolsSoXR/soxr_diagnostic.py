"""Isolated r171 SoXR diagnostic: synthetic floating-point audio only.

This never selects a production replacement. The comparison distinguishes the
controlled clean/marked build pair from the normalized published reference.
"""
from __future__ import annotations

import argparse
import base64
import ctypes
import contextlib
import io
import random
import hashlib
import importlib.machinery
import json
import math
import os
import re
import struct
import sys
from pathlib import Path


MARKER = "tt-r170-user-recombined-libsoxr"
MEMBER = "soxr/soxr_ext.pyd"
PACKAGE_VERSION = "1.2.0"
NUMPY_VERSION = "2.5.5"
SCHEMA = "tt-r171-soxr-probe-v1"
CASES = (
    dict(id="qq_down_mono", in_rate=48000, out_rate=16000, frames=4800, channels=1, dtype="float32", quality="QQ", order="C"),
    dict(id="lq_up_stereo", in_rate=44100, out_rate=48000, frames=4410, channels=2, dtype="float64", quality="LQ", order="C"),
    dict(id="mq_up_three", in_rate=32000, out_rate=44100, frames=3200, channels=3, dtype="float32", quality="MQ", order="F"),
    dict(id="hq_down_mono", in_rate=48000, out_rate=44100, frames=4800, channels=1, dtype="float32", quality="HQ", order="C"),
    dict(id="vhq_up_stereo", in_rate=16000, out_rate=32000, frames=4096, channels=2, dtype="float64", quality="VHQ", order="F"),
)
HEX = re.compile(r"[0-9a-f]{64}\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9_.+ -]{1,128}\Z")


class ProbeError(Exception):
    """Only fixed/sanitized diagnostic text is exposed by the CLI."""


def need(ok, message):
    if not ok:
        raise ProbeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    data = path.read_bytes()
    return {"sha256": sha(data), "bytes": len(data)}


def valid_digest(v):
    return isinstance(v, str) and HEX.fullmatch(v) is not None


def valid_int(v, minimum=0):
    return type(v) is int and v >= minimum


def valid_num(v):
    return type(v) in (float, int) and math.isfinite(v)


def valid_identity(v):
    return isinstance(v, dict) and set(v) == {"sha256", "bytes"} and valid_digest(v["sha256"]) and valid_int(v["bytes"], 1)


def case_shape(case, frames=None):
    frames = case["frames"] if frames is None else frames
    return [frames] if case["channels"] == 1 else [frames, case["channels"]]


def target_frames(case):
    n, rem = divmod(case["frames"] * case["out_rate"], case["in_rate"])
    need(rem == 0, "case length is not exactly divisible")
    return n


def boundaries(case):
    return [1, 17, 509, 1201, case["frames"] - 3, case["frames"]]


def float_format(case):
    return "f" if case["dtype"] == "float32" else "d"


def synthetic_input(case):
    # Binary-exact finite fractions; independent of trigonometry, PRNG, locale,
    # host libm and wall time. Every frame/channel has a deterministic value.
    count = math.prod(case_shape(case))
    fmt = float_format(case)
    return b"".join(struct.pack("<" + fmt, ((i * 73 + 19) % 1021 - 510) / 1024) for i in range(count))


def engine(stream, role):
    result = stream._csoxr.engine()
    need(isinstance(result, str) and IDENTIFIER.fullmatch(result), "unexpected engine identifier")
    need((result == MARKER) == (role == "marker"), "incorrect engine marker")
    return result


def array_record(np, output, case):
    shape = case_shape(case, target_frames(case))
    need(list(output.shape) == shape, "unexpected output shape")
    need(output.dtype == np.dtype(case["dtype"]), "unexpected output dtype")
    need(bool(np.isfinite(output).all()), "nonfinite output")
    payload = output.astype("<" + float_format(case), copy=False).tobytes(order="C")
    return {"shape": shape, "dtype": case["dtype"], "sha256": sha(payload), "base64": base64.b64encode(payload).decode("ascii")}


def run_stream(np, stream, x, case, role):
    ident = engine(stream, role)
    chunks, counts, delays, start = [], [], [], 0
    for end in boundaries(case):
        y = stream.resample_chunk(np.ascontiguousarray(x[start:end]), last=(end == case["frames"]))
        need(list(y.shape) == case_shape(case, len(y)), "unexpected chunk shape")
        need(y.dtype == np.dtype(case["dtype"]), "unexpected chunk dtype")
        need(bool(np.isfinite(y).all()), "nonfinite chunk")
        chunks.append(y.copy())
        counts.append(len(y))
        delay = stream.delay()
        need(valid_num(delay), "nonfinite stream delay")
        delays.append(delay)
        start = end
    need(stream.num_clips() == 0, "unexpected clipping in bounded floating case")
    need(engine(stream, role) == ident, "engine changed during stream")
    return array_record(np, np.concatenate(chunks, axis=0), case), counts, delays, ident


def run_case(np, soxr, case, role):
    raw_input = synthetic_input(case)
    x = np.frombuffer(raw_input, dtype="<" + float_format(case)).reshape(case_shape(case))
    x = np.array(x, order=case["order"], copy=True)
    y1 = array_record(np, soxr.resample(x, case["in_rate"], case["out_rate"], quality=case["quality"]), case)
    y2 = array_record(np, soxr.resample(x, case["in_rate"], case["out_rate"], quality=case["quality"]), case)
    need(y1 == y2, "one-shot repeat not bit-exact")
    s = soxr.ResampleStream(case["in_rate"], case["out_rate"], case["channels"], dtype=case["dtype"], quality=case["quality"])
    first = run_stream(np, s, x, case, role)
    s.clear()
    second = run_stream(np, s, x, case, role)
    need(first == second, "stream clear/repeat not bit-exact")
    output, counts, delays, ident = first
    return {"case": case, "input_sha256": sha(raw_input), "engine": ident,
            "oneshot": y1, "stream": output, "chunk_frames": counts,
            "chunk_delays": delays, "oneshot_repeat_exact": True,
            "clear_repeat_exact": True, "oneshot_stream_exact": y1 == output,
            "num_clips": 0}


def windows_module_handle(name):
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
    k.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    k.GetModuleHandleW.restype = wintypes.HMODULE
    return k, k.GetModuleHandleW(name)


def loaded_module_path(name, *, required=True):
    from ctypes import wintypes
    k, handle = windows_module_handle(name)
    if not handle:
        need(not required, "expected native module is not loaded")
        return None
    k.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    k.GetModuleFileNameW.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    size = k.GetModuleFileNameW(handle, buffer, len(buffer))
    need(0 < size < len(buffer), "native module filename unavailable")
    return Path(buffer.value).resolve(strict=True)


def exact_installed_path(origin, root, member):
    expected = root / member
    need(expected.is_file(), "expected installed module is missing")
    # Reject redirection out of the selected trusted tree, including symlinks.
    need(expected.resolve(strict=True) == expected, "installed module path redirected")
    need(Path(origin).resolve(strict=True) == expected, "module imported from unexpected path")
    return expected


def verify_extension(soxr, root, expected_sha, expected_bytes):
    ext = soxr.soxr_ext
    spec = ext.__spec__
    need(spec is not None and isinstance(spec.loader, importlib.machinery.ExtensionFileLoader), "SoXR extension is not a native import")
    physical = exact_installed_path(ext.__file__, root, MEMBER)
    need(exact_installed_path(spec.origin, root, MEMBER) == physical, "extension spec origin differs")
    need(loaded_module_path(str(physical)) == physical, "native SoXR module loaded from unexpected path")
    measured = identity(physical)
    need(measured == {"sha256": expected_sha, "bytes": expected_bytes}, "installed SoXR extension digest/size differs")
    return {"member": MEMBER, "identity": measured, "native_loaded_path_verified": True}


@contextlib.contextmanager
def verified_runtime(args):
    need(sys.platform == "win32" and struct.calcsize("P") == 8 and sys.flags.isolated == 1, "probe requires isolated Windows 64-bit Python")
    need(sys.version_info[:2] == (3, 12), "probe requires CPython 3.12")
    need(valid_digest(args.expected_extension_sha256) and valid_int(args.expected_extension_bytes, 1), "invalid extension expectation")
    root = Path(args.package_root).resolve(strict=True)
    crt_dir = Path(args.crt_dir).resolve(strict=True)
    need(root.is_dir() and crt_dir.is_dir(), "package or CRT root is not a directory")
    crt = crt_dir / "msvcp140.dll"
    expected_crt = exact_installed_path(crt, crt_dir, "msvcp140.dll")
    crt_identity = identity(expected_crt)
    if args.expected_crt_sha256:
        need(valid_digest(args.expected_crt_sha256) and crt_identity["sha256"] == args.expected_crt_sha256, "CRT digest differs")
    expected_extension = exact_installed_path(root / MEMBER, root, MEMBER)
    need(identity(expected_extension) == {"sha256": args.expected_extension_sha256, "bytes": args.expected_extension_bytes}, "pre-import extension digest/size differs")
    # Explicit trusted CRT first. A pre-existing alternative must not be hidden.
    previous_crt = loaded_module_path("msvcp140.dll", required=False)
    need(previous_crt is None or previous_crt == expected_crt, "different MSVCP140 previously loaded")
    with os.add_dll_directory(str(crt_dir)):
        preloaded = ctypes.WinDLL(str(expected_crt), winmode=0x1100)
        need(preloaded._handle and loaded_module_path("msvcp140.dll") == expected_crt, "CRT import resolved to unexpected path")
        sys.path.insert(0, str(root))
        import numpy as np
        import soxr
        need(str(np.__version__) == NUMPY_VERSION, "NumPy version differs")
        need(str(soxr.__version__) == PACKAGE_VERSION, "SoXR version differs")
        exact_installed_path(soxr.__file__, root, "soxr/__init__.py")
        ext = verify_extension(soxr, root, args.expected_extension_sha256, args.expected_extension_bytes)
        lib_version = soxr.__libsoxr_version__
        need(isinstance(lib_version, str) and IDENTIFIER.fullmatch(lib_version), "unexpected libsoxr version identifier")
        yield np, soxr, {"python": ".".join(map(str, sys.version_info[:3])), "numpy": NUMPY_VERSION,
                         "soxr": PACKAGE_VERSION, "libsoxr": lib_version, "extension": ext,
                         "crt": {"member": "msvcp140.dll", "identity": crt_identity, "native_loaded_path_verified": True}}
        need(verify_extension(soxr, root, args.expected_extension_sha256, args.expected_extension_bytes) == ext, "extension identity changed")
        need(loaded_module_path("msvcp140.dll") == expected_crt and identity(expected_crt) == crt_identity, "CRT identity changed")


def make_probe(args):
    with verified_runtime(args) as (np, soxr, metadata):
        rows = [run_case(np, soxr, case, args.role) for case in CASES]
    return {"schema": SCHEMA, "role": args.role, **metadata, "cases": rows}


def run_regression(args):
    tests = Path(args.tests_root).resolve(strict=True)
    need(tests.is_dir() and (tests / "test_resample.py").is_file() and (tests / "test_random.py").is_file(), "expected source tests missing")
    class Collector:
        def __init__(self):
            self.collected = 0
            self.unexpected_xfails = 0
            self.status = {"passed": 0, "failed": 0, "skipped": 0, "xfailed": 0, "xpassed": 0, "errors": 0}
        def pytest_collection_finish(self, session):
            self.collected = len(session.items)
        def pytest_runtest_logreport(self, report):
            if report.when == "call" or (report.when == "setup" and report.skipped):
                result = report.outcome
                if hasattr(report, "wasxfail"):
                    result = "xfailed" if report.skipped else "xpassed"
                    if result == "xfailed" and not (report.nodeid.split("::")[-1].startswith("test_mt_dither[") and "Random dithering seed used." in str(report.wasxfail)):
                        self.unexpected_xfails += 1
                self.status[result] += 1
            elif report.failed:
                self.status["errors"] += 1
        def pytest_collectreport(self, report):
            if report.failed:
                self.status["errors"] += 1
    with verified_runtime(args) as (np, soxr, metadata):
        identifiers = {quality: engine(soxr.ResampleStream(44100, 48000, 1, quality=quality), args.role) for quality in ("HQ", "VHQ")}
        # Seed the test suite's explicitly randomized fixtures before collection.
        random.seed(171)
        np.random.seed(171)
        for key in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
            os.environ.pop(key, None)
        os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        import pytest
        collector = Collector()
        # Suppress pytest's path-bearing console output. Store only counts/status.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = int(pytest.main([str(tests), "-q", "--import-mode=importlib", "-p", "no:cacheprovider"], plugins=[collector]))
    return {"schema": "tt-r171-soxr-regression-v1", "role": args.role, **metadata,
            "engines": identifiers, "random_seed": 171, "collected": collector.collected,
            "status_counts": collector.status, "unexpected_xfails": collector.unexpected_xfails,
            "pytest_exit_code": code,
            "pass": code == 0 and collector.collected > 0 and collector.unexpected_xfails == 0
                    and collector.status["passed"] + collector.status["xfailed"] == collector.collected
                    and all(collector.status[k] == 0 for k in ("failed", "skipped", "xpassed", "errors"))}


def read_json(path):
    def pairs(items):
        obj = dict(items)
        need(len(obj) == len(items), "duplicate JSON key")
        return obj
    def nonfinite(_value):
        raise ProbeError("nonfinite JSON value")
    need(Path(path).stat().st_size <= 16 * 1024 * 1024, "report too large")
    with open(path, encoding="utf-8") as file:
        return json.load(file, object_pairs_hook=pairs, parse_constant=nonfinite)


def write_json(path, data):
    with open(path, "x", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=True, indent=2, allow_nan=False)
        file.write("\n")


def validate_native(record, member):
    need(isinstance(record, dict) and set(record) == {"member", "identity", "native_loaded_path_verified"}, "invalid native identity fields")
    need(record["member"] == member and record["native_loaded_path_verified"] is True and valid_identity(record["identity"]), "invalid verified native identity")


def decode_output(record, case):
    need(isinstance(record, dict) and set(record) == {"shape", "dtype", "sha256", "base64"}, "invalid output record")
    shape = case_shape(case, target_frames(case))
    need(record["shape"] == shape and all(valid_int(v, 1) for v in record["shape"]) and record["dtype"] == case["dtype"], "invalid output shape/dtype")
    need(valid_digest(record["sha256"]) and isinstance(record["base64"], str), "invalid payload fields")
    try:
        payload = base64.b64decode(record["base64"], validate=True)
    except (ValueError, TypeError) as err:
        raise ProbeError("invalid Base64") from err
    need(base64.b64encode(payload).decode("ascii") == record["base64"], "noncanonical Base64")
    fmt = "<" + float_format(case)
    need(len(payload) == math.prod(shape) * struct.calcsize(fmt) and sha(payload) == record["sha256"], "invalid payload length/digest")
    need(all(math.isfinite(v[0]) for v in struct.iter_unpack(fmt, payload)), "nonfinite output payload")
    return payload


def validate_report(report, role):
    required = {"schema", "role", "python", "numpy", "soxr", "libsoxr", "extension", "crt", "cases"}
    need(isinstance(report, dict) and set(report) == required, "invalid report fields")
    need(report["schema"] == SCHEMA and report["role"] == role, "wrong report schema/role")
    need(isinstance(report["python"], str) and re.fullmatch(r"3\.12\.[0-9]+", report["python"]), "unexpected Python version")
    need(report["numpy"] == NUMPY_VERSION and report["soxr"] == PACKAGE_VERSION, "unexpected package versions")
    need(isinstance(report["libsoxr"], str) and IDENTIFIER.fullmatch(report["libsoxr"]), "invalid libsoxr version")
    validate_native(report["extension"], MEMBER)
    validate_native(report["crt"], "msvcp140.dll")
    need(isinstance(report["cases"], list) and len(report["cases"]) == len(CASES), "invalid case count")
    decoded = []
    fields = {"case", "input_sha256", "engine", "oneshot", "stream", "chunk_frames", "chunk_delays",
              "oneshot_repeat_exact", "clear_repeat_exact", "oneshot_stream_exact", "num_clips"}
    for row, case in zip(report["cases"], CASES):
        need(isinstance(row, dict) and set(row) == fields and row["case"] == case, "invalid case descriptor")
        need(row["input_sha256"] == sha(synthetic_input(case)), "synthetic input digest differs")
        e = row["engine"]
        need(isinstance(e, str) and IDENTIFIER.fullmatch(e) and ((e == MARKER) == (role == "marker")), "invalid engine marker")
        need(row["oneshot_repeat_exact"] is True and row["clear_repeat_exact"] is True and type(row["num_clips"]) is int and row["num_clips"] == 0, "repeat/clip checks failed")
        one = decode_output(row["oneshot"], case)
        stream = decode_output(row["stream"], case)
        need(type(row["oneshot_stream_exact"]) is bool and row["oneshot_stream_exact"] == (one == stream), "one-shot/stream observation differs")
        counts, delays = row["chunk_frames"], row["chunk_delays"]
        need(isinstance(counts, list) and len(counts) == len(boundaries(case)) and all(valid_int(v) for v in counts) and sum(counts) == target_frames(case), "invalid chunk counts")
        need(isinstance(delays, list) and len(delays) == len(counts) and all(valid_num(v) for v in delays), "invalid chunk delays")
        decoded.append((one, stream))
    return decoded


def difference(a, b, case):
    """Strict bitwise comparison, numerical metrics are descriptive only."""
    fmt = "<" + float_format(case)
    size = struct.calcsize(fmt)
    bitwise = numerical = 0
    max_abs = 0.0
    for idx, (x, y) in enumerate(zip(struct.iter_unpack(fmt, a), struct.iter_unpack(fmt, b))):
        if a[idx * size:(idx + 1) * size] != b[idx * size:(idx + 1) * size]:
            bitwise += 1
        if x[0] != y[0]:
            numerical += 1
            delta = abs(x[0] - y[0])
            # Even finite operands can exceed the representable float range.
            max_abs = max(max_abs, delta)
    return {"exact": a == b, "samples": len(a) // size, "bitwise_differing_samples": bitwise,
            "numerically_differing_samples": numerical, "max_abs_difference": max_abs if math.isfinite(max_abs) else None}


def compare_reports(reference, baseline, marker):
    refs, bases, marks = (validate_report(report, role) for report, role in ((reference, "reference"), (baseline, "baseline"), (marker, "marker")))
    runtime_same = all(baseline[k] == marker[k] == reference[k] for k in ("python", "numpy", "soxr", "crt"))
    paired_version = baseline["libsoxr"] == marker["libsoxr"]
    marker_binary_differs = baseline["extension"]["identity"]["sha256"] != marker["extension"]["identity"]["sha256"]
    rows = []
    for idx, case in enumerate(CASES):
        ref, base, mark = refs[idx], bases[idx], marks[idx]
        r, b, m = (report["cases"][idx] for report in (reference, baseline, marker))
        keys = ("chunk_frames", "chunk_delays", "oneshot_repeat_exact", "clear_repeat_exact", "oneshot_stream_exact", "num_clips")
        pair_behavior = all(b[k] == m[k] for k in keys)
        ref_behavior = all(r[k] == b[k] for k in keys)
        pair_one = difference(base[0], mark[0], case)
        pair_stream = difference(base[1], mark[1], case)
        ref_one = difference(ref[0], base[0], case)
        ref_stream = difference(ref[1], base[1], case)
        ref_marker_one = difference(ref[0], mark[0], case)
        ref_marker_stream = difference(ref[1], mark[1], case)
        rows.append({"case_id": case["id"], "engines": {"reference": r["engine"], "baseline": b["engine"], "marker": m["engine"]},
                     "baseline_marker": {"oneshot": pair_one, "stream": pair_stream, "stream_behavior_exact": pair_behavior},
                     "reference_baseline": {"oneshot": ref_one, "stream": ref_stream, "stream_behavior_exact": ref_behavior},
                     "reference_marker": {"oneshot": ref_marker_one, "stream": ref_marker_stream, "stream_behavior_exact": all(r[k] == m[k] for k in keys)}})
    pair_exact = all(row["baseline_marker"]["oneshot"]["exact"] and row["baseline_marker"]["stream"]["exact"] and row["baseline_marker"]["stream_behavior_exact"] for row in rows)
    controlled_pass = pair_exact and runtime_same and paired_version and marker_binary_differs
    reference_exact = all(row[comparison]["oneshot"]["exact"] and row[comparison]["stream"]["exact"] and row[comparison]["stream_behavior_exact"] for row in rows for comparison in ("reference_baseline", "reference_marker"))
    return {"schema": "tt-r171-soxr-comparison-v1", "runtime_identity_equal_all": runtime_same,
            "paired_libsoxr_version_equal": paired_version, "reference_libsoxr_version_equal": reference["libsoxr"] == baseline["libsoxr"],
            "marker_binary_differs": marker_binary_differs, "paired_outputs_and_behavior_exact": pair_exact,
            "controlled_recombination_pass": controlled_pass,
            "reference_outputs_and_behavior_exact": reference_exact, "reference_equivalence_pending": not (controlled_pass and reference_exact),
            "reference_comparison_uses_tolerance": False, "production_replacement_authorized": False,
            "identities": {role: {"extension": rep["extension"], "crt": rep["crt"], "libsoxr": rep["libsoxr"]} for role, rep in (("reference", reference), ("baseline", baseline), ("marker", marker))},
            "cases": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("probe", "regression"):
        sub = commands.add_parser(name)
        sub.add_argument("--role", choices=("reference", "baseline", "marker"), required=True)
        sub.add_argument("--package-root", required=True)
        sub.add_argument("--expected-extension-sha256", required=True)
        sub.add_argument("--expected-extension-bytes", required=True, type=int)
        sub.add_argument("--crt-dir", required=True)
        sub.add_argument("--expected-crt-sha256")
        sub.add_argument("--report", required=True)
        if name == "regression":
            sub.add_argument("--tests-root", required=True)
    compare = commands.add_parser("compare")
    for name in ("reference", "baseline", "marker", "report"):
        compare.add_argument("--" + name, required=True)
    compare.add_argument("--require-reference-exact", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "probe":
            result = make_probe(args)
            validate_report(result, args.role)
            write_json(args.report, result)
            return 0
        if args.command == "regression":
            result = run_regression(args)
            write_json(args.report, result)
            return 0 if result["pass"] else 1
        result = compare_reports(*(read_json(getattr(args, role)) for role in ("reference", "baseline", "marker")))
        write_json(args.report, result)
        return 0 if result["controlled_recombination_pass"] and (not args.require_reference_exact or result["reference_outputs_and_behavior_exact"]) else 1
    except ProbeError as exc:
        print(f"SoXR diagnostic failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        # Avoid absolute local paths or host-specific exception payloads.
        print(f"SoXR diagnostic failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
