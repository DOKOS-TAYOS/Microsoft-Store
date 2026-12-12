import csv
import hashlib
import math
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from installed_workflow import verify_linear, verify_oscillator, NumericalMismatch, Unverified
from system_runtime import desktop_minimum, remove_system_copies, SYSTEM_NAMES

MANIFEST = b'<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"><Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0"/></Dependencies></Package>'


def fixture(tmp_path):
    p = tmp_path / '_internal'
    p.mkdir()
    u = p / 'ucrtbase.dll'
    u.write_bytes(b'old')
    a = p / 'api-ms-win-crt-runtime-l1-1-0.dll'
    a.write_bytes(b'forwarder')
    (p / 'vcruntime140.dll').write_bytes(b'redist')
    (tmp_path / 'App.exe').write_bytes(b'consumer')
    return u, a


def test_removal(tmp_path):
    u, a = fixture(tmp_path)
    observed = {}
    def imports(path, names):
        return {'ucrtbase.dll': {'foo'}} if path.name == 'App.exe' else {'api-ms-win-crt-runtime-l1-1-0.dll': {'bar'}}
    def resolve(name, symbols):
        observed[name] = symbols
        return 'ucrtbase.dll'
    r = remove_system_copies(tmp_path, MANIFEST, read_imports=imports, resolve=resolve)
    assert observed == {'ucrtbase.dll': {'foo'}, 'api-ms-win-crt-runtime-l1-1-0.dll': {'bar'}}
    assert not u.exists() and not a.exists()
    assert (tmp_path/'_internal'/'vcruntime140.dll').read_bytes() == b'redist'
    assert r['minimum_windows'] == '10.0.19041.0'
    assert {x['sha256'] for x in r['removed']} == {hashlib.sha256(b'old').hexdigest(), hashlib.sha256(b'forwarder').hexdigest()}

@pytest.mark.parametrize('bad', [b'10.0.18362.0', b'6.3.9600.0', b'10.0.19041'])
def test_baseline(bad):
    with pytest.raises(ValueError):
        desktop_minimum(MANIFEST.replace(b'10.0.19041.0', bad))

@pytest.mark.parametrize('name', ['api-ms-win-unknown.dll', 'ucrtbase.dll'])
def test_unexpected_path(tmp_path,name):
    u, a = fixture(tmp_path)
    (tmp_path/name).write_bytes(b'unknown')
    with pytest.raises(ValueError):
        remove_system_copies(tmp_path,MANIFEST,read_imports=lambda p,n:{},resolve=lambda n,s:n)
    assert u.exists() and a.exists()


def test_unresolved_preserves_files(tmp_path):
    u, a = fixture(tmp_path)
    def resolve(n,s): raise OSError('symbol absent')
    with pytest.raises(OSError):
        remove_system_copies(tmp_path,MANIFEST,read_imports=lambda p,n:{'ucrtbase.dll':{'absent'}},resolve=resolve)
    assert u.exists() and a.exists()


def test_loader_reference_preserves_files(tmp_path):
    u, a = fixture(tmp_path)
    with pytest.raises(ValueError):
        remove_system_copies(tmp_path,MANIFEST,read_imports=lambda p,n:{},resolve=lambda n,s:n,check_loader=lambda n:[{'aliases':['ucrtbase.dll']}])
    assert u.exists() and a.exists()


def test_linear():
    assert verify_linear('finished: y=2.0x+3.0') == {'slope':2.,'intercept':3.}
    with pytest.raises(NumericalMismatch): verify_linear('finished y=1.5x+3.0')
    with pytest.raises(Unverified): verify_linear('No results')

@pytest.mark.parametrize('kind', ['pass','wrong','short','nan','domain'])
def test_oscillator(tmp_path,kind):
    path=tmp_path/'oscillator.csv'
    with path.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['x','f0','f1'])
        for i in range(999 if kind=='short' else 1000):
            x=i*(19 if kind=='domain' else 20)/999
            y=math.cos(x)+(0.1 if kind=='wrong' else 0)
            if kind=='nan' and i==5: y=math.nan
            w.writerow([x,y,-math.sin(x)])
    if kind=='pass': assert verify_oscillator(path)['max_abs_error']==0
    else:
        with pytest.raises(NumericalMismatch): verify_oscillator(path)


@pytest.mark.parametrize("mode", ["ok", "unreviewed", "wrong_path", "wrong_alias", "missing_symbol"])
def test_reviewed_dynamic_reference(tmp_path, mode):
    from system_runtime import SCIPY_TEST_DLL, SCIPY_TEST_PATH, SCIPY_TEST_SYMBOLS
    internal = tmp_path / "_internal"
    internal.mkdir()
    dll = internal / SCIPY_TEST_DLL
    dll.write_bytes(b"old")
    item = {"distribution": "scipy", "path": SCIPY_TEST_PATH, "aliases": [SCIPY_TEST_DLL]}
    if mode == "wrong_path":
        item["path"] = "scipy/something_else.py"
    if mode == "wrong_alias":
        item["aliases"] = [SCIPY_TEST_DLL, "ucrtbase.dll"]
    def resolve(name, symbols):
        assert name == SCIPY_TEST_DLL
        assert symbols == SCIPY_TEST_SYMBOLS
        if mode == "missing_symbol":
            raise OSError("missing dynamic symbol")
        return "ucrtbase.dll"
    def run():
        return remove_system_copies(tmp_path, MANIFEST, read_imports=lambda p,n: {},
                                    resolve=resolve, check_loader=lambda n: [item],
                                    review_reference=lambda item: mode != "unreviewed")
    if mode == "ok":
        result = run()
        assert not dll.exists()
        assert result["reviewed_dynamic_references"][0]["symbols"] == ["cos", "sin", "tan"]
        assert result["resolved_on_build_host"][0]["host"] == "ucrtbase.dll"
    else:
        with pytest.raises((ValueError, OSError)):
            run()
        assert dll.exists()


def test_exact_reference_provenance(tmp_path, monkeypatch):
    import system_runtime as sr
    from types import SimpleNamespace
    source = tmp_path / "test.py"
    source.write_bytes(b"synthetic reviewed source\n")
    raw = source.read_bytes()
    git_blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    monkeypatch.setattr(sr, "SCIPY_TEST_BLOB", git_blob)
    dist = SimpleNamespace(version="1.18.1", locate_file=lambda path: source)
    monkeypatch.setattr(sr.metadata, "distribution", lambda name: dist)
    item = {"distribution": "scipy", "path": sr.SCIPY_TEST_PATH, "aliases": [sr.SCIPY_TEST_DLL]}
    assert sr.reviewed_test_reference(item)
    dist.version = "1.18.2"
    assert not sr.reviewed_test_reference(item)
    dist.version = "1.18.1"
    source.write_bytes(b"changed\n")
    assert not sr.reviewed_test_reference(item)


@pytest.mark.parametrize(
    ("matches", "foreground", "expected"),
    [
        ([], 2, None),
        ([(1, "App")], None, (1, "App")),
        ([(1, "App"), (2, "App")], 2, (2, "App")),
        ([(2, "App"), (1, "App")], 2, (2, "App")),
        ([(1, "App"), (2, "App")], 3, None),
        ([(1, "App"), (2, "App")], None, None),
    ],
)
def test_select_window(
    matches: list[tuple[int, str]], foreground: int | None,
    expected: tuple[int, str] | None,
) -> None:
    from installed_workflow import select_window

    assert select_window(matches, foreground) == expected


@pytest.mark.parametrize("app, filename", [("RegressionLab", "regressionlab.log"),
                                            ("DifferentialLab", "differential_lab.log")])
def test_log_tails(tmp_path: Path, app: str, filename: str) -> None:
    from installed_workflow import log_tails

    (tmp_path / filename).write_bytes(b"old-" + b"new-error")
    (tmp_path / "unrelated.log").write_bytes(b"not part of the test")
    assert log_tails([tmp_path / "missing", tmp_path], app, limit=9) == [
        {"root_index": 1, "file": filename, "bytes": 13, "tail": "new-error"}
    ]


@pytest.mark.parametrize("kind", ["pass", "wrong", "short", "nan", "domain", "wrong_derivative", "nan_derivative", "short_row", "nonnumeric"])
def test_riccati(tmp_path: Path, kind: str) -> None:
    from installed_workflow import riccati_exact, verify_riccati

    path = tmp_path / "riccati.csv"
    # A second algebraic form derived by separation of variables.
    d = math.sqrt(65)
    high, low = (5 + d) / 2, (5 - d) / 2
    assert abs(riccati_exact(0.0)) < 1e-12
    assert abs(riccati_exact(5.0) - 5.963542360537478) < 1e-12
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["x", "f0", "f1"])
        for i in range(999 if kind == "short" else 1000):
            x = i * (4 if kind == "domain" else 5) / 999
            y = high * (1 - math.exp(-d * x / 10)) / (1 - high / low * math.exp(-d * x / 10))
            dy = 1 + 0.5 * y - 0.1 * y**2
            if kind == "wrong":
                y += 0.01
            if kind == "nan" and i == 5:
                y = math.nan
            if kind == "wrong_derivative":
                dy += 0.01
            if kind == "nan_derivative" and i == 5:
                dy = math.nan
            if kind == "short_row" and i == 5:
                writer.writerow([x, y])
                continue
            if kind == "nonnumeric" and i == 5:
                writer.writerow([x, y, "bad"])
                continue
            writer.writerow([x, y, dy])
    if kind == "pass":
        result = verify_riccati(path)
        assert result["max_abs_error"] < 1e-12
        assert result["max_derivative_abs_error"] < 1e-12
    else:
        with pytest.raises(NumericalMismatch):
            verify_riccati(path)


def test_riccati_retains_unrecognized_export(tmp_path: Path) -> None:
    import base64
    import json
    from installed_workflow import retain_riccati_export, verify_riccati

    path = tmp_path / "riccati.csv"
    raw = b"\xef\xbb\xbfx,f\r\n0,0\r\n"
    path.write_bytes(raw)
    evidence = retain_riccati_export(path, tmp_path)
    with pytest.raises(Unverified):
        verify_riccati(path)
    assert json.loads((tmp_path / "riccati-export.json").read_text()) == evidence
    assert base64.b64decode(evidence["csv_base64"], validate=True) == raw
    assert evidence["csv_sha256"] == hashlib.sha256(raw).hexdigest()


def test_footer_geometry() -> None:
    from installed_workflow import footer_target

    # Configuration screenshot: the right sibling group is Cancel then Solve.
    controls = [{"handle": 1, "parent": 10, "rect": [16, 678, 114, 707]},
                {"handle": 2, "parent": 11, "rect": [678, 678, 775, 707]},
                {"handle": 3, "parent": 11, "rect": [785, 671, 920, 714]}]
    client = [8, 31, 929, 720]
    assert footer_target(controls, client, 2, 1, True)["handle"] == 3
    with pytest.raises(Unverified):
        footer_target(controls, client, 3, 3, True)
    with pytest.raises(Unverified):
        footer_target(controls + [{**controls[2], "handle": 4}], client, 2, 1, True)
    results = [{"handle": n, "parent": 11, "rect": [x, 678, x + 96, 707]}
               for n, x in [(1, 600), (2, 708), (3, 816)]]
    assert footer_target(results, client, 3, 3, True)["handle"] == 1
    equation = [controls[0], {**controls[2], "parent": 10}]
    assert footer_target(equation, client, 2, 1, False)["handle"] == 3


def test_equation_text_geometry() -> None:
    from installed_workflow import equation_text_target

    controls = [{"handle": 1, "parent": 10, "rect": [400, 40, 600, 92]},
                {"handle": 2, "parent": 11, "rect": [40, 110, 500, 530]}]
    client = [10, 30, 990, 700]
    assert equation_text_target(controls, client, 1.0)["handle"] == 1
    with pytest.raises(Unverified):
        equation_text_target(controls + [{**controls[0], "handle": 3}], client, 1.0)


@pytest.mark.parametrize("mode", ["background", "wrong-title", "disabled", "ambiguous", "ready"])
def test_foreground_signature(mode: str) -> None:
    from installed_workflow import foreground_signature

    window = {"handle": 11, "title": "Results", "owner": 1, "root_owner": 1,
              "rect": [10, 20, 900, 700], "eligible": True, "foreground": True}
    if mode == "background":
        window["foreground"] = False
    if mode == "wrong-title":
        window["title"] = "Other"
    if mode == "disabled":
        window["eligible"] = False
    windows = [window]
    if mode == "ambiguous":
        windows.append({**window, "handle": 12})
    expected = (11, "Results", 1, 1, (10, 20, 900, 700)) if mode == "ready" else None
    assert foreground_signature(windows, {"Results"}) == expected


def test_foreground_stability_reacquires_replaced_handle() -> None:
    from installed_workflow import ForegroundStability

    tracker = ForegroundStability()
    early = (328372, "Results", None, 328372, (51, 18, 988, 709))
    ready = (66444, "Results", 66066, 66066, (51, 18, 988, 709))
    for _ in range(4):
        assert tracker.observe(early) is None
    assert tracker.observe(None) is None
    for _ in range(4):
        assert tracker.observe(ready) is None
    assert tracker.observe(ready) == 66444


@pytest.mark.parametrize("change", ["handle", "owner", "layout", "foreground"])
def test_foreground_stability_resets_on_transition(change: str) -> None:
    from installed_workflow import ForegroundStability

    tracker = ForegroundStability(required=2)
    before = (11, "Results", 1, 1, (10, 20, 900, 700))
    after = {"handle": (12, *before[1:]),
             "owner": (11, "Results", 2, 2, before[-1]),
             "layout": (*before[:-1], (20, 30, 900, 700)),
             "foreground": None}[change]
    assert tracker.observe(before) is None
    assert tracker.observe(after) is None
    if after is not None:
        assert tracker.observe(after) == after[0]
    else:
        assert tracker.observe(before) is None
        assert tracker.observe(before) == 11


@pytest.mark.parametrize("app", ["RegressionLab", "DifferentialLab"])
def test_startup_outputs_allow_absent_data_root(tmp_path: Path, app: str) -> None:
    from release_evidence import inspect_outputs

    (tmp_path / "LocalAppData").mkdir()
    result = inspect_outputs(app, tmp_path)
    assert result["writable_data_root_exists"] is False
    assert result["writable_data_root_write_check"] is None
    assert result["log"]["expected_absent"] is True
    assert not (tmp_path / "LocalAppData" / app).exists()


def test_startup_outputs_allow_preferences(tmp_path: Path) -> None:
    from release_evidence import inspect_outputs

    root = tmp_path / "LocalAppData" / "RegressionLab"
    root.mkdir(parents=True)
    (root / ".env").write_text("LANGUAGE=en", encoding="utf-8")
    result = inspect_outputs("RegressionLab", tmp_path)
    assert result["writable_data_root_write_check"] is True
    assert result["writable_data_files"] == [".env"]
    assert sorted(p.name for p in root.iterdir()) == [".env"]


@pytest.mark.parametrize(
    "app, relative",
    [
        ("RegressionLab", "RegressionLab.log"),
        ("DifferentialLab", "differential_lab.log.1"),
        ("DifferentialLab", "logs/diagnostics.log"),
        ("RegressionLab", "output/fit.png"),
    ],
)
def test_startup_outputs_reject_automatic_persistence(
    tmp_path: Path, app: str, relative: str
) -> None:
    from release_evidence import inspect_outputs

    path = tmp_path / "LocalAppData" / app / relative
    path.parent.mkdir(parents=True)
    path.write_text("synthetic data", encoding="utf-8")
    with pytest.raises(RuntimeError, match="persistent logs|automatic plot files"):
        inspect_outputs(app, tmp_path)
