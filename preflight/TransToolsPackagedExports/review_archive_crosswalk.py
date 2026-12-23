"""Passive r168 archive-name/material crosswalk; never import a target wheel or PE.

Replay with byte-identical retained inputs (all listed archive hashes are pinned).
Source tree/Store/CPython directory/workflow metadata is separately retained; neither
wheel membership nor a same-name pyz candidate proves frozen code-object bytes.
"""
import argparse
import collections
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile


PINS = {
    "r168": "6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9",
    "r142": "61672ed9b889ec5d8fab2c8e655a9f1ed5fd1f3f3096492f6211970a5516172f",
    "corpus_index": "41d7fcd8aca87b495ce18e21db6f5b250c430ae5992c9284492316a4a25b7b9e",
    "corpus_zip": "fa319735292fef81ef08b2e1ae3dd003309891db551414a28ab81decf7e49546",
    "embed": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
}
APP_COMMIT = "bf741382ab2c4202d33339acede164f1371d7e9f"
APP_TREE = "3d07e532fb1b644efd50df9c8ee9725e61236b06"
STORE_HEAD = "4e811c6b672bc8890623a7fa6b24d992ee385b58"
WORKFLOW_BLOB = "be5ac50cfbaa0fc3a5eb2ff73e5e7ded8080611e"
STORE_BLOBS = {
    "preflight/TransToolsFrozen/store_portaudio.py": "315c1e4ef6093af3ee2455ba06a47e907caf0d06",
    "preflight/TransToolsFrozen/store_portaudio_hook.py": "2c6ee2afc86b7ec331a5b624303724d86c0cd4b1",
}
CPY_COMMIT = "0cc81280367df838c4b199f8f0378837165071c2"

RUNTIME_ROOT_OVERRIDES = {
    "charset-normalizer": ("charset_normalizer",),
    "et-xmlfile": ("et_xmlfile",),
    "fonttools": ("fontTools",),
    "lazy-loader": ("lazy_loader",),
    "matplotlib": ("matplotlib", "mpl_toolkits"),
    "pillow": ("PIL",),
    "python-dateutil": ("dateutil",),
    "python-dotenv": ("dotenv",),
    "scikit-learn": ("sklearn",),
    "sounddevice": ("sounddevice", "_sounddevice", "_sounddevice_data"),
    "soundfile": ("soundfile", "_soundfile", "_soundfile_data"),
    "typing-extensions": ("typing_extensions",),
}
APP_ROOTS = {"audio", "config", "core", "frontend", "i18n", "main", "utils", "store_portaudio"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def gitsha(kind, raw):
    return hashlib.sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()


def zopen(raw, label):
    z = zipfile.ZipFile(io.BytesIO(raw))
    ns = z.namelist()
    need(len(ns) == len(set(ns)), "duplicate ZIP members: " + label)
    need(z.testzip() is None, "ZIP CRC failed: " + label)
    return z


def read_pin(path, expected):
    b = path.read_bytes()
    need(sha(b) == expected, "mismatched hash: " + path.name)
    return b


def notices(refs, component, role=None):
    rows = [r for r in refs if r["component"] == component and (role is None or r["role"] == role)]
    return [{"member": r["source_member"], "sha256": r["sha256"], "bytes": r["bytes"]} for r in rows]


def module_member(m, names, base="", extension=".py"):
    d = base + m.replace(".", "/")
    hits = [n for n in (d + extension, d + "/__init__" + extension) if n in names]
    need(len(hits) <= 1, "ambiguous source names: " + m)
    if hits:
        return ["member", hits[0]]
    if any(n.startswith(d + "/") for n in names):
        return ["directory-candidate", d + "/"]
    return ["no-matching-member", None]


def wheel_src_row(z, m, base=""):
    kind, p = module_member(m, set(z.namelist()), base)
    if kind == "member":
        b = z.read(p)
        return [m, kind, p, len(b), sha(b)]
    return [m, kind, p]


def app_tree_rows(raw):
    x = json.loads(raw)
    need(x["sha"] == APP_TREE and not x["truncated"], "wrong/truncated app tree")
    rows = {r["path"]: r for r in x["tree"]}
    need(len(rows) == len(x["tree"]) == 160, "duplicate/missing app path")
    dirs = [""] + [p for p, r in rows.items() if r["type"] == "tree"]
    # Reconstruct each canonical Git tree from reported immediate child identities.
    for d in dirs:
        pref = d + "/" if d else ""
        children = [r for p, r in rows.items() if p.startswith(pref) and "/" not in p[len(pref):]]
        ordered = sorted(children, key=lambda r: r["path"][len(pref):].encode() + (b"/" if r["type"] == "tree" else b""))
        rawtree = b"".join((str(int(r["mode"])) + " " + r["path"][len(pref):]).encode() + b"\x00" + bytes.fromhex(r["sha"]) for r in ordered)
        need(gitsha("tree", rawtree) == (APP_TREE if not d else rows[d]["sha"]), "app Git tree reconstruction failed: " + d)
    return rows, len(dirs)


def import_pairs(item):
    return {(r["type"], r["name"], s) for r in item["imports"] for s in r["symbols"]}


def PE_pairs(raw, pefile):
    p = pefile.PE(data=raw, fast_load=True)
    p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"], pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
    need(p.FILE_HEADER.Machine == 0x8664 and not p.get_warnings(), "bootloader PE parse/machine")
    rows = [(typ, e.dll.decode("ascii").lower(), i.name.decode("ascii") if i.name else "#" + str(i.ordinal)) for typ, attr in (("normal", "DIRECTORY_ENTRY_IMPORT"), ("delay", "DIRECTORY_ENTRY_DELAY_IMPORT")) for e in getattr(p, attr, []) for i in e.imports]
    need(len(rows) == len(set(rows)), "duplicate bootloader direct imports")
    return set(rows), p.OPTIONAL_HEADER.Subsystem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in (*PINS, "app_tree", "store_sources", "workflow", "tkinter_tree", "runtime_wheel_dir", "extra_wheel_dir", "tool_wheel_dir", "packaging_wheel", "output"):
        parser.add_argument("--" + key.replace("_", "-"), required=True, type=Path)
    parser.add_argument("--more-wheel-dir", type=Path, action="append", required=True, help="Additional exact retained runtime wheel directories; combined input must cover all 43 locks.")
    a = parser.parse_args()
    pinned = {k: read_pin(getattr(a, k), h) for k, h in PINS.items()}
    az = zopen(pinned["r168"], "r168")
    audit = json.loads(zopen(pinned["r142"], "r142").read("locked-wheel-audit.json"))
    idx = json.loads(pinned["corpus_index"])
    refs = idx["refs"]
    corpus = zopen(pinned["corpus_zip"], "r167 reference corpus")
    for r in refs:
        b = corpus.read(r["content_path"])
        need(len(b) == r["bytes"] and sha(b) == r["sha256"], "corpus text mismatch")
    tool_e = json.loads(az.read("tt-tool-evidence/wheel-inventory.json"))
    runtime_pins = {w["name"]: w for w in audit["wheels"]}
    tool_pins = {w["name"]: w for w in tool_e["wheels"]}
    need(len(runtime_pins) == 43 and len(tool_pins) == 7, "expected lock roster")
    need(runtime_pins["packaging"]["wheel_sha256"] == tool_pins["packaging"]["sha256"], "standalone packaging pins differ")
    pins_by_hash = {w["wheel_sha256"]: w["name"] for w in audit["wheels"]}
    pins_by_hash.update({w["sha256"]: w["name"] for w in tool_e["wheels"]})
    paths = sorted(a.runtime_wheel_dir.glob("*.whl")) + sorted(a.extra_wheel_dir.glob("*.whl")) + sorted(a.tool_wheel_dir.glob("*.whl")) + [a.packaging_wheel]
    for directory in a.more_wheel_dir:
        paths += sorted(directory.glob("*.whl"))
    wheels = {}
    wheel_ids = {}
    paths_by_name = {}
    for p in paths:
        raw = p.read_bytes()
        digest = sha(raw)
        need(digest in pins_by_hash, "wheel not in exact lock audit: " + p.name)
        name = pins_by_hash[digest]
        need(name not in wheels, "duplicate wheel pin: " + name)
        expected = tool_pins.get(name)
        if expected:
            need(expected["filename"] == p.name and expected["bytes"] == len(raw), "tool wheel identity metadata")
        wheels[name] = zopen(raw, p.name)
        wheel_ids[name] = {"filename": p.name, "bytes": len(raw), "sha256": digest}
        paths_by_name[name] = p
    need(set(("pyinstaller", "pyinstaller-hooks-contrib", "setuptools", "packaging", "pefile", "certifi", "librosa", "reportlab", "typing-extensions", "tzdata")) <= wheels.keys(), "required retained wheel absent")
    need(set(runtime_pins) <= wheels.keys(), "not all 43 exact runtime wheels supplied")
    sys.path.insert(0, str(paths_by_name["pefile"]))
    import pefile
    need(str(paths_by_name["pefile"]) in pefile.__file__, "pefile did not load from exact reference wheel")

    archive_raw = az.read("tt-evidence/TransTools-archive.txt")
    lines = archive_raw.decode("utf-8").splitlines()
    need(lines[:3] == ["Options in 'TransTools.exe' (PKG/CArchive):", " pyi-contents-directory _internal", "Contents of 'TransTools.exe' (PKG/CArchive):"], "unexpected CArchive header")
    i = lines.index("Contents of 'PYZ.pyz' (PYZ):")
    outer = [s[1:] for s in lines[3:i] if s]
    names = [s[1:] for s in lines[i+1:] if s]
    need(len(outer) == len(set(outer)) == 16 and outer[-1] == "PYZ.pyz", "outer entry roster")
    need(len(names) == len(set(names)) == 3042 and all(s and s.strip() == s for s in names), "PYZ entry roster")
    needs_runtimes = {}
    for name in runtime_pins:
        for root in RUNTIME_ROOT_OVERRIDES.get(name, (name.replace("-", "_"),)):
            need(root not in needs_runtimes, "duplicate import root")
            needs_runtimes[root] = name
    runtime_groups = {n: [] for n in runtime_pins}
    other = []
    for m in names:
        root = m.split(".")[0]
        if root in needs_runtimes:
            runtime_groups[needs_runtimes[root]].append(m)
        else:
            other.append(m)
    result_runtime = {}
    for n, mods in sorted(runtime_groups.items()):
        pin = runtime_pins[n]
        r = notices(refs, "python:" + n + "@" + pin["version"], "original-runtime-wheel")
        need({(a["member"], a["bytes"], a["sha256"]) for a in r} == {(a["member"], a["bytes"], a["sha256"]) for a in pin["notices"]}, "wheel notice attribution refs mismatch " + n)
        record = {"version": pin["version"], "wheel_sha256": pin["wheel_sha256"], "notice_refs_unreviewed": r, "module_count": len(mods)}
        if n in wheels:
            ws = wheels[n]
            nset = set(ws.namelist())
            rows = [[m, *module_member(m, nset)] for m in mods]
            for arow in r:
                rb = ws.read(arow["member"])
                need(len(rb) == arow["bytes"] and sha(rb) == arow["sha256"], "runtime wheel notice member mismatch " + n)
            record.update({"reference_kind": "exact-retained-wheel-member-name-candidates", "wheel": wheel_ids[n], "module_source_candidates": rows})
        else:
            record.update({"reference_kind": "r142-exact-wheel-pin-and-notice-metadata-only; module-root attribution", "observed_module_names": mods})
        need(all(row[1] != "no-matching-member" for row in record["module_source_candidates"]), "unmatched PYZ reference member name: " + n)
        result_runtime[n] = record

    build_only_root_leads = {"altgraph": "altgraph", "pefile": "pefile", "pywin32-ctypes": "win32ctypes"}
    need(not any(m.split(".")[0] in build_only_root_leads.values() for m in names), "unexpected known build-tool root in PYZ")
    pyi = wheels["pyinstaller"]
    hooks = wheels["pyinstaller-hooks-contrib"]
    setuptools = wheels["setuptools"]
    st_rows = [wheel_src_row(setuptools, m) for m in other if m.split(".")[0] in ("setuptools", "_distutils_hack")]
    helpers = [wheel_src_row(pyi, m, "PyInstaller/fake-modules/") for m in other if m.split(".")[0] == "_pyi_rth_utils"]
    need(len(st_rows) == 134 and len(helpers) == 3, "unexpected tool runtime module roster")
    need(all(r[1] != "no-matching-member" for r in st_rows + helpers), "missing exact tool wheel source path candidate")
    tool_refs = {}
    for n in ("pyinstaller", "pyinstaller-hooks-contrib", "setuptools"):
        w = tool_pins[n]
        rr = notices(refs, "python:" + n + "@" + w["version"], "observed-tool-derived-candidate")
        for r in rr:
            b = wheels[n].read(r["member"])
            need(len(b) == r["bytes"] and sha(b) == r["sha256"], "tool reference mismatch " + n)
        tool_refs[n] = rr
    vendor_roots = {
        "backports.tarfile": "backports.tarfile-1.2.0.dist-info/",
        "jaraco.context": "jaraco_context-6.1.0.dist-info/",
        "jaraco.functools": "jaraco_functools-4.4.0.dist-info/",
        "jaraco.text": "jaraco.text-4.0.0.dist-info/",
        "more_itertools": "more_itertools-10.8.0.dist-info/",
        "packaging": "packaging-26.3.dist-info/",
        "tomli": "tomli-2.4.0.dist-info/",
        "wheel": "wheel-0.46.3.dist-info/",
    }
    observed_vendor = {}
    for root, d in vendor_roots.items():
        pref = "setuptools._vendor." + root
        mods = [r[0] for r in st_rows if r[0] == pref or r[0].startswith(pref + ".")]
        wheel_metadata = "setuptools/_vendor/" + d + "METADATA"
        raw = setuptools.read(wheel_metadata)
        need(mods and b"Version:" in raw, "missing vendor presence/metadata")
        rr = [r for r in tool_refs["setuptools"] if r["member"].startswith("setuptools/_vendor/" + d)]
        need(rr, "missing vendor notice reference")
        observed_vendor[root] = {"observed_module_names": mods, "metadata_member": wheel_metadata, "metadata_sha256": sha(raw), "notice_refs_unreviewed": rr}
    vendor_unobserved = ["autocommand", "importlib_metadata", "platformdirs", "zipp"]
    for root in vendor_unobserved:
        pre = "setuptools._vendor." + root
        need(not any(m[0] == pre or m[0].startswith(pre + ".") for m in st_rows), "unexpected vendor namespace presence")
    separate_config_notices = [r for r in tool_refs["setuptools"] if r["member"].startswith("setuptools/config/")]
    need(len(separate_config_notices) == 2, "config-specific notice refs")

    app_tree_raw = a.app_tree.read_bytes()
    app_rows, tree_count = app_tree_rows(app_tree_raw)
    store_raw = a.store_sources.read_bytes()
    store_rows = {}
    for r in json.loads(store_raw):
        b = r["content"].encode("utf-8")
        need(STORE_BLOBS[r["path"]] == r["sha"] == gitsha("blob", b), "Store source blob mismatch")
        store_rows[Path(r["path"]).stem] = [r["path"], len(b), r["sha"], sha(b)]
    need(len(store_rows) == 2, "Store source roster")
    workflow = a.workflow.read_bytes()
    need(gitsha("blob", workflow) == WORKFLOW_BLOB, "workflow bytes mismatch")
    need(b"name='TransTools'; entry='.work/tt-source/src/store_main.py'; mode='--windowed'" in workflow and b"name='TransToolsProbe'; entry='preflight/TransToolsCombined/combined_probe.py'; mode='--console'" in workflow, "historical recipe bootloader flags absent")

    app = []
    stlib = []
    tk = []
    rem = set(other) - {r[0] for r in st_rows + helpers}
    embed = zopen(pinned["embed"], "CPython embed")
    std = zopen(embed.read("python312.zip"), "CPython embed inner")
    stdns = set(std.namelist())
    tkinter_raw = a.tkinter_tree.read_bytes()
    tkrows = {r["path"]: r for r in json.loads(tkinter_raw) if r["type"] == "file"}
    for m in sorted(rem):
        root = m.split(".")[0]
        if root in APP_ROOTS:
            if m == "store_portaudio":
                app.append([m, "Store historical blob", *store_rows[m]])
            else:
                kind, path = module_member(m, app_rows, "src/")
                need(kind == "member", "app module not identified: " + m)
                r = app_rows[path]
                app.append([m, "app exact tree path", path, r["size"], r["sha"]])
        elif root == "tkinter":
            path = "Lib/" + m.replace(".", "/") + ("/__init__.py" if m == "tkinter" else ".py")
            r = tkrows[path]
            need(CPY_COMMIT in r.get("url", ""), "tkinter source metadata not from pinned CPython commit")
            tk.append([m, path, r["size"], r["sha"]])
        else:
            kind, offset = module_member(m, stdns, extension=".pyc")
            need(kind == "member", "stdlib unknown source candidate " + m)
            stlib.append([m, offset])
    need(len(app) == 62 and len(stlib) == 280 and len(tk) == 9, "unclassified name roster")
    outer_rows = []
    for name in outer[:-1]:
        if name == "struct":
            need("struct.pyc" in stdns, "CPython struct reference absent")
            outer_rows.append([name, "CPython embed python312.zip/struct.pyc"])
        elif name.startswith(("pyimod", "pyiboot")):
            path = "PyInstaller/loader/" + name + ".py"
            b = pyi.read(path)
            outer_rows.append([name, "PyInstaller loader reference", path, len(b), sha(b)])
        elif name.startswith("pyi_rth_"):
            p = "PyInstaller/hooks/rthooks/" + name + ".py"
            c = "_pyinstaller_hooks_contrib/rthooks/" + name + ".py"
            need((p in pyi.namelist()) != (c in hooks.namelist()), "ambiguous runtime hook " + name)
            kind, raw, path = ("PyInstaller runtime hook", pyi.read(p), p) if p in pyi.namelist() else ("hooks-contrib runtime hook", hooks.read(c), c)
            outer_rows.append([name, kind, path, len(raw), sha(raw)])
        elif name == "store_main":
            r = app_rows["src/store_main.py"]
            outer_rows.append([name, "app exact tree path", r["path"], r["size"], r["sha"]])
        else:
            outer_rows.append([name, "Store historical blob", *store_rows[name]])
    need(len(outer_rows) == 15, "outer code entries missing")

    histories = {}
    for role, exe in (("app", "TransTools.exe"), ("probe", "TransToolsProbe.exe")):
        graph_raw = az.read("combined-evidence/" + role + "-combined-graph.json")
        graph = json.loads(graph_raw)
        inv_raw = az.read("combined-evidence/" + role + "-combined-inventory.json")
        inv = json.loads(inv_raw)
        hist = next(row for row in graph if row["path"] == exe)
        inv_row = next(row for row in inv["files"] if row["path"] == exe)
        need({k: hist[k] for k in ("path", "bytes", "sha256", "machine")} == inv_row, "historical entry identity mismatch")
        histories[role] = {"entry": inv_row, "graph_sha256": sha(graph_raw), "inventory_sha256": sha(inv_raw), "pairs": import_pairs(hist)}
    bootloaders = {}
    for b in sorted(n for n in pyi.namelist() if n.startswith("PyInstaller/bootloader/Windows-64bit-intel/") and n.endswith(".exe")):
        rb = pyi.read(b)
        pairs, subsystem = PE_pairs(rb, pefile)
        bootloaders[Path(b).name] = {"member": b, "bytes": len(rb), "sha256": sha(rb), "machine": "AMD64", "pe_subsystem": subsystem, "normal_delay_distinct_pairs": len(pairs), "comparisons": {role: {"missing_from_reference": sorted(h["pairs"] - pairs), "additional_in_reference": sorted(pairs - h["pairs"])} for role, h in histories.items()}}
    for role, expected in (("app", "runw.exe"), ("probe", "run.exe")):
        exact = [b for b, r in bootloaders.items() if not any(r["comparisons"][role].values())]
        need(exact == [expected], "bootloader comparison drift")
    history = {role: {k: v for k, v in h.items() if k != "pairs"} | {"import_pairs": len(h["pairs"])} for role, h in histories.items()}
    app_inv = json.loads(az.read("combined-evidence/app-combined-inventory.json"))["files"]
    direct_data = next(r for r in app_inv if r["path"] == "_internal/setuptools/_vendor/jaraco/text/Lorem ipsum.txt")
    db = setuptools.read(direct_data["path"].removeprefix("_internal/"))
    need(len(db) == direct_data["bytes"] and sha(db) == direct_data["sha256"], "setuptools data identity mismatch")
    base_library = next(r for r in app_inv if r["path"] == "_internal/base_library.zip")

    counts = collections.Counter()
    for r in result_runtime.values():
        for row in r.get("module_source_candidates", []):
            counts[row[1]] += 1
        counts["metadata-only"] += len(r.get("observed_module_names", []))
    result = {
        "scope": "r168 text-only pyz/CArchive names, pinned source-reference candidates and import-table corroboration; not actual marshalled payload byte membership or license/source sufficiency",
        "inputs_sha256": PINS | {"app_tree_metadata": sha(app_tree_raw), "store_sources_metadata": sha(store_raw), "workflow_bytes": sha(workflow), "tkinter_directory_metadata": sha(tkinter_raw), "archive_listing": sha(archive_raw)},
        "archive": {"outer_code_count": len(outer_rows), "inner_container": "PYZ.pyz", "pyz_name_count": len(names), "outer_entries": outer_rows},
        "summary": {"runtime_pyz_names": sum(len(v) for v in runtime_groups.values()), "runtime_distributions": len(runtime_groups), "runtime_exact_retained_wheel_count": len(set(runtime_groups) & wheels.keys()), "runtime_member_classification_counts": dict(counts), "tool_pyz_names": len(st_rows) + len(helpers), "setuptools_source_file_candidates": sum(r[1] == "member" for r in st_rows), "setuptools_namespace_directory_candidates": sum(r[1] == "directory-candidate" for r in st_rows), "app_store_pyz_names": len(app), "cpython_embed_pyz_names": len(stlib), "cpython_tkinter_source_path_candidates": len(tk)},
        "code_references": {"bootloaders": bootloaders, "historical_entry_evidence": history, "workflow": {"Store_head": STORE_HEAD, "path": ".github/workflows/tt-combined-native-preflight.yml", "blob": WORKFLOW_BLOB, "recipe_flags": {"app": "--windowed", "probe": "--console"}}, "pyinstaller_helpers": helpers, "tool_notice_refs_unreviewed": tool_refs, "setuptools_pyz_sources": st_rows, "setuptools_vendor_observed_groups": observed_vendor, "setuptools_vendor_unobserved_named_groups_only": vendor_unobserved, "setuptools_config_notice_refs_unreviewed": separate_config_notices, "standalone_and_vendor_packaging": {"standalone_runtime_tool_pin": "26.4", "setuptools_vendor_metadata": "26.3", "no_merged_notice_disposition": True}, "tool_wheel_identities": {n: wheel_ids[n] for n in ("pyinstaller", "pyinstaller-hooks-contrib", "setuptools", "packaging", "pefile")}, "build_tool_roots_not_observed_by_name_in_pyz": build_only_root_leads},
        "runtime_roots_and_refs": result_runtime,
        "app_store_sources": {"app_commit": APP_COMMIT, "app_tree": APP_TREE, "app_git_trees_reconstructed_from_metadata": tree_count, "Store_head": STORE_HEAD, "modules": app, "app_notice_refs_unreviewed": notices(refs, "app:TransTools@0.2.2")},
        "cpython": {"embed_inner_zip_sha256": sha(embed.read("python312.zip")), "exact_embed_pyc_member_name_candidates": stlib, "source_commit": CPY_COMMIT, "tkinter_source_metadata_candidates": tk, "CPython_notice_refs_unreviewed": notices(refs, "native:CPython@3.12.10"), "base_library_inventory_only": base_library},
        "exact_separate_setuptools_data": {"inventory": direct_data, "wheel_member": direct_data["path"].removeprefix("_internal/"), "notice_group": "setuptools._vendor.jaraco.text"},
        "limits": ["The r168 combined artifact contains text only; no actual PYZ/CArchive member bytes or base_library.zip bytes.", "The exact bootloader reference import roster match corroborates recipe and import metadata only; does not prove full embedded bootloader bytes, manifest, actual loading or app compatibility.", "Runtime wheel candidates are module names mapped to exact reference source member names (or explicit namespace-directory candidates). Names do not identify transformed/frozen code object digests.", "Unreviewed source/notice references do not establish applicability, license selection, generated/static-linked material, copyright sufficiency, corresponding-source method or redistribution eligibility."],
    }
    with a.output.open("x", encoding="utf-8", newline="\n") as f:
        # Compact deterministic review evidence; all per-module rows retained.
        f.write(json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
