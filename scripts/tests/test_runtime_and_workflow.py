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
