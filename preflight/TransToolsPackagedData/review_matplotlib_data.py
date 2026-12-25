"""Replay a read-only r168 Matplotlib wheel/data identity and notice-lead crosswalk.

No imports of Matplotlib, no package install or native execution, no extraction
of wheel payloads. Required inputs are exact privately retained archives.
"""
import argparse
import base64
import collections
import csv
import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

PINS = {
    "r168": "6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9",
    "wheel": "c5c1c68ee401fc98271263410f0e5ce88285abacf7627132914e8adf3d70ff43",
    "wheel_inputs": "e606be31db2fbfd2f37f2d6c6eade7677db105d8abfd65a49893af8f3dc6cb9d",
    "corpus_index": "41d7fcd8aca87b495ce18e21db6f5b250c430ae5992c9284492316a4a25b7b9e",
    "corpus": "fa319735292fef81ef08b2e1ae3dd003309891db551414a28ab81decf7e49546",
}
INVENTORY = "combined-evidence/app-combined-inventory.json"
INVENTORY_SHA = "25f09b1b7db833359eba46f42b59a16dff67dd591599463763d3b67669e10ce1"
DIST = "matplotlib-3.11.2.dist-info/"
DATA = "matplotlib/mpl-data/"
LICENSE = DIST + "LICENSE"
DEJAVU = DATA + "fonts/ttf/LICENSE_DEJAVU"
STIX = DATA + "fonts/ttf/LICENSE_STIX"
PDF_README = DATA + "fonts/pdfcorefonts/readme.txt"
SAMPLE_README = DATA + "sample_data/README.txt"
NOTICE_MEMBERS = {LICENSE, DEJAVU, STIX}
TRUE_TYPE_METADATA = {0, 1, 2, 5, 13, 14, 16, 17}
# These are bounded first-comment provenance leads observed in exact bytes;
# not license conclusions and not fetched third-party content.
STYLE_SOURCE_LEADS = {
    "Solarize_Light2.mplstyle": ("Solarized palette; ggthemes", (1, 2)),
    "bmh.mplstyle": ("Cameron Davidson-Pilon / Bayesian Methods for Hackers", (1, 2)),
    "fivethirtyeight.mplstyle": ("Cameron Davidson-Pilon / FiveThirtyEight", (1, 2)),
    "ggplot.mplstyle": ("everyhue.me color scheme", (1,)),
    "petroff6.mplstyle": ("Petroff color-cycle study and accessible-color-cycles", (1, 2, 3)),
    "petroff8.mplstyle": ("Petroff color-cycle study and accessible-color-cycles", (1, 2, 3)),
    "petroff10.mplstyle": ("Petroff color-cycle study and accessible-color-cycles", (1, 2, 3)),
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def checked_zip(path, expected):
    need(sha(path.read_bytes()) == expected, "Pinned archive mismatch")
    z = zipfile.ZipFile(path)
    try:
        names = z.namelist()
        need(len(set(names)) == len(names), "Duplicate ZIP entries")
        need(z.testzip() is None, "ZIP CRC mismatch")
        return z
    except Exception:
        z.close()
        raise


def font_names(raw):
    """Bounded SFNT name table extraction; record only names and raw metadata hashes."""
    need(len(raw) >= 12 and raw[:4] == b"\x00\x01\x00\x00", "Unexpected TTF header")
    tables = struct.unpack_from(">H", raw, 4)[0]
    need(0 < tables <= 128 and 12 + tables * 16 <= len(raw), "Bad SFNT table directory")
    name_ranges = []
    for i in range(tables):
        tag, _, offset, size = struct.unpack_from(">4sIII", raw, 12 + i * 16)
        need(offset <= len(raw) and size <= len(raw) - offset, "SFNT table out of bounds")
        if tag == b"name":
            name_ranges.append((offset, size))
    need(len(name_ranges) == 1, "Missing or duplicate SFNT name table")
    offset, size = name_ranges[0]
    table = raw[offset:offset + size]
    need(len(table) >= 6, "Short SFNT name table")
    version, n, strings = struct.unpack_from(">HHH", table)
    need(version in (0, 1) and 0 < n <= 2048 and 6 + n * 12 <= strings <= size,
         "Bad SFNT name directory")
    names = collections.defaultdict(list)
    metadata = collections.defaultdict(list)
    for j in range(n):
        platform, encoding, lang, name_id, length, start = struct.unpack_from(">HHHHHH", table, 6 + j * 12)
        need(start <= size - strings and length <= size - strings - start, "SFNT name string out of bounds")
        if name_id not in TRUE_TYPE_METADATA:
            continue
        value = table[strings + start:strings + start + length]
        if name_id in (0, 13, 14):
            metadata[name_id].append({"platform": platform, "encoding": encoding, "language": lang, **identity(value)})
        elif platform in (0, 1, 3):
            text = value.decode("mac_roman" if platform == 1 else "utf-16-be").strip("\x00").strip()
            names[name_id].append(((platform == 3 and lang == 0x409, platform == 3, platform == 0), text))
    need(names[1] and names[2] and names[5] and metadata[0], "Required SFNT names missing")
    result = {"name_table": identity(table)}
    for id_, label in ((1, "family"), (2, "subfamily"), (5, "version"), (16, "typographic_family"), (17, "typographic_subfamily")):
        vals = names.get(id_, [])
        if vals:
            best = max(v[0] for v in vals)
            result[label] = sorted({v[1] for v in vals if v[0] == best})
    for id_, label in ((0, "copyright_records"), (13, "license_description_records"), (14, "license_url_records")):
        result[label] = metadata.get(id_, [])
    return result


def afm_names(raw):
    header = raw.split(b"StartCharMetrics", 1)[0].splitlines()
    need(header and header[0].startswith(b"StartFontMetrics "), "Bad AFM header")
    meta = {}
    notice_lines = []
    for line in header:
        for key in ("FontName", "FamilyName", "Version"):
            prefix = key.encode("ascii") + b" "
            if line.startswith(prefix):
                need(key not in meta, "Duplicate AFM name")
                meta[key] = line[len(prefix):].decode("latin-1").strip()
        if line.startswith((b"Notice ", b"Comment Copyright ")):
            notice_lines.append({"kind": "Notice" if line.startswith(b"Notice ") else "Comment Copyright", **identity(line)})
    need("FamilyName" in meta and "FontName" in meta and notice_lines, "AFM metadata missing")
    meta["notice_header_lines"] = notice_lines
    return meta


def classify(member: str, raw: bytes) -> dict[str, object]:
    name = member.rsplit("/", 1)[-1]
    row = {}
    if member in NOTICE_MEMBERS or member in (PDF_README, SAMPLE_README):
        groups = {LICENSE: "wheel-license", DEJAVU: "dejavu-notice", STIX: "stix-notice",
                  PDF_README: "pdfcore-readme", SAMPLE_README: "sample-readme"}
        return {"category": groups[member], "reference_ids": [groups[member]]}
    if member.startswith(DATA + "fonts/ttf/"):
        need(name.endswith(".ttf"), "Unexpected TTF member")
        row["font_metadata"] = font_names(raw)
        if name.startswith("DejaVu"):
            row.update(category="dejavu-ttf", reference_ids=["dejavu-notice"])
        elif name.startswith("STIX"):
            row.update(category="stix-ttf", reference_ids=["stix-notice", "stix-license-section"])
        elif name.startswith("cm"):
            row.update(category="bakoma-cm-ttf", reference_ids=["bakoma-license-section"])
        else:
            need(name == "LastResortHE-Regular.ttf", "Unexpected TTF basename")
            row.update(category="lastresort-ttf", reference_ids=["lastresort-license-section"])
    elif member.startswith(DATA + "fonts/afm/"):
        need(name.endswith(".afm"), "Unexpected AFM member")
        row["font_metadata"] = afm_names(raw)
        if name.startswith("cm"):
            row.update(category="bakoma-cm-afm", reference_ids=["bakoma-license-section", "afm-embedded-header"])
        else:
            row.update(category="legacy-other-afm", reference_ids=["afm-embedded-header"])
    elif member.startswith(DATA + "fonts/pdfcorefonts/"):
        need(name.endswith(".afm"), "Unexpected PDF core AFM member")
        row.update(category="pdfcore-afm", font_metadata=afm_names(raw), reference_ids=["pdfcore-readme", "afm-embedded-header"])
    elif member.startswith(DATA + "stylelib/"):
        need(name.endswith(".mplstyle"), "Unexpected style member")
        row.update(category="solarized-style" if name == "Solarize_Light2.mplstyle" else "other-style",
                   reference_ids=["solarized-license-section"] if name == "Solarize_Light2.mplstyle" else ["wheel-license"])
        if name in STYLE_SOURCE_LEADS:
            lead, indices = STYLE_SOURCE_LEADS[name]
            lines = raw.splitlines(keepends=True)
            selected = [lines[i - 1] for i in indices]
            need(all(line.startswith(b"#") for line in selected), "Style provenance comment missing")
            row["provenance_comment_lead"] = {"label": lead, "line_numbers": list(indices), **identity(b"".join(selected))}
    elif member.startswith(DATA + "sample_data/"):
        row.update(category="sample-asset", reference_ids=["wheel-license", "sample-readme"])
        if name == "Stocks.csv":
            lines = raw.splitlines(keepends=True)
            need(bool(lines), "Stock data source comment missing")
            line = lines[0]
            # Match the complete pinned provenance comment; never treat it as a URL allowlist.
            need(
                line.rstrip(b"\r\n") == b"# Data source: https://finance.yahoo.com",
                "Stock data source comment missing",
            )
            row["provenance_comment_lead"] = {"label": "Yahoo Finance data source (not a grant)", "line_numbers": [1], **identity(line)}
    elif member.startswith(DATA + "images/"):
        row.update(category="image-resource", reference_ids=["wheel-license"])
    elif member.startswith(DATA):
        need(member in (DATA + "kpsewhich.lua", DATA + "matplotlibrc", DATA + "plot_directive/plot_directive.css"), "Unexpected data member")
        row.update(category="other-data", reference_ids=["wheel-license"])
    else:
        need(member.endswith(".pyd") and member.startswith("matplotlib/"), "Unexpected non-data member")
        refs = ["wheel-license"]
        if name.startswith("ft2font."):
            refs.extend(["freetype-section-lead", "harfbuzz-section-lead", "libraqm-section-lead", "sheenbidi-section-lead"])
        if name.startswith("_qhull."):
            refs.append("qhull-section-lead")
        row.update(category="native-pyd", reference_ids=refs)
    return row


def license_sections(license_raw):
    lines = license_raw.splitlines(keepends=True)
    by_name = {}
    for i, line in enumerate(lines):
        if line.startswith(b"Name: "):
            name = line.decode("utf-8").strip()[6:]
            need(name not in by_name, "Duplicate LICENSE section")
            by_name[name] = i
    starts = list(by_name.values()) + [len(lines)]
    result = {}
    for i, (name, start) in enumerate(by_name.items()):
        stop = starts[i + 1]
        while stop > start and not lines[stop - 1].strip():
            stop -= 1
        block = b"".join(lines[start:stop])
        fields = {}
        for key in ("Files", "License"):
            vals = [line.decode("utf-8").strip()[len(key) + 1:].strip()
                    for line in lines[start:stop] if line.startswith(key.encode() + b":")]
            need(len(vals) == 1, "Missing license section key")
            fields[key.lower()] = vals[0]
        result[name] = {"member": LICENSE, "lines_1_based_inclusive": [start + 1, stop], **identity(block), **fields}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in PINS:
        parser.add_argument("--" + key.replace("_", "-"), type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    for key in ("wheel_inputs", "corpus_index"):
        need(sha(getattr(args, key).read_bytes()) == PINS[key], "Pinned evidence JSON mismatch")
    locked = [r for r in json.loads(args.wheel_inputs.read_bytes()) if r["name"] == "matplotlib"]
    need(len(locked) == 1 and locked[0]["version"] == "3.11.2" and locked[0]["wheel_sha256"] == PINS["wheel"]
         and locked[0]["filename"] == "matplotlib-3.11.2-cp312-cp312-win_amd64.whl"
         and locked[0]["bytes"] == args.wheel.stat().st_size == 9349409, "Matplotlib wheel lock mismatch")
    corpus_index_raw = args.corpus_index.read_bytes()
    with checked_zip(args.r168, PINS["r168"]) as r168, checked_zip(args.wheel, PINS["wheel"]) as wheel, checked_zip(args.corpus, PINS["corpus"]) as corpus:
        inv_raw = r168.read(INVENTORY)
        need(sha(inv_raw) == INVENTORY_SHA, "Inventory mismatch")
        inv = json.loads(inv_raw)
        need(len(inv["files"]) == inv["file_count"] == 2507, "Unexpected historical inventory size")
        all_paths = {r["path"]: r for r in inv["files"]}
        need(len(all_paths) == 2507, "Duplicate inventory paths")
        observed = {path.removeprefix("_internal/"): row for path, row in all_paths.items()
                    if path.startswith("_internal/matplotlib/")}
        wheel_files = set(n for n in wheel.namelist() if not n.endswith("/"))
        scoped = {m for m in wheel_files if m.startswith(DATA) or (m.startswith("matplotlib/") and m.endswith(".pyd"))}
        need(scoped == set(observed), "Historical payload differs from wheel data/native roster")
        need(len(scoped) == 212 and sum(m.startswith(DATA) for m in scoped) == 204, "Unexpected scope count")
        record_rows = list(csv.reader(io.StringIO(wheel.read(DIST + "RECORD").decode("utf-8"))))
        need(all(len(r) == 3 for r in record_rows), "Invalid wheel RECORD row")
        record = {r[0]: (r[1], r[2]) for r in record_rows}
        need(len(record) == len(record_rows), "Duplicate RECORD path")
        rows = []
        for member in sorted(scoped):
            raw = wheel.read(member)
            historic = observed[member]
            ident = identity(raw)
            need(ident["sha256"] == historic["sha256"] and ident["bytes"] == historic["bytes"], "Inventory content mismatch")
            digest = "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode("ascii").rstrip("=")
            need(record[member] == (digest, str(len(raw))), "RECORD mismatch")
            if member.endswith(".pyd"):
                need(historic["machine"] == "x64", "Native historical machine mismatch")
                pe = struct.unpack_from("<I", raw, 0x3c)[0]
                need(raw[:2] == b"MZ" and raw[pe:pe+4] == b"PE\x00\x00"
                     and struct.unpack_from("<H", raw, pe+4)[0] == 0x8664, "Not AMD64 PE")
            rows.append({"historical_path": historic["path"], "wheel_member": member, **ident, "record_verified": True,
                         **classify(member, raw)})
        need(corpus.read("index.json") == corpus_index_raw, "Corpus index copy mismatch")
        refs = [row for row in json.loads(corpus_index_raw)["refs"]
                if row["component"] == "python:matplotlib@3.11.2"]
        need({r["source_member"] for r in refs} == NOTICE_MEMBERS and len(refs) == 3, "Corpus Matplotlib notice roster mismatch")
        notice_data = {}
        for ref in refs:
            m = ref["source_member"]
            raw = wheel.read(m)
            ident = identity(raw)
            need(ref["role"] == "original-runtime-wheel" and ref["source"]["sha256"] == PINS["wheel"]
                 and ref["sha256"] == ident["sha256"] and ref["bytes"] == ident["bytes"]
                 and raw == corpus.read(ref["content_path"]), "Notice reference mismatch")
            paths = [path for path, row in all_paths.items() if row["sha256"] == ident["sha256"] and row["bytes"] == ident["bytes"]]
            need(sorted(paths) == sorted(ref["partial_separate_exact_paths"]), "Historical separate notice path mismatch")
            notice_data[{"matplotlib-3.11.2.dist-info/LICENSE": "wheel-license", DEJAVU: "dejavu-notice", STIX: "stix-notice"}[m]] = {
                "member": m, **ident, "corpus_role": ref["role"], "historical_separate_exact_paths": sorted(paths)}
        for id_, m in (("pdfcore-readme", PDF_README), ("sample-readme", SAMPLE_README)):
            notice_data[id_] = {"member": m, **identity(wheel.read(m)), "historical_separate_exact_paths": [observed[m]["path"]],
                                "corpus_role": "additional observed wheel text; not one of three r167 Matplotlib notice rows"}
        section_map = {"BaKoMa Fonts": "bakoma-license-section", "Last Resort fonts": "lastresort-license-section",
                       "Stix fonts": "stix-license-section", "Solarized": "solarized-license-section",
                       "FreeType": "freetype-section-lead", "HarfBuzz": "harfbuzz-section-lead",
                       "libraqm": "libraqm-section-lead", "SheenBidi": "sheenbidi-section-lead", "QHull": "qhull-section-lead"}
        sections = license_sections(wheel.read(LICENSE))
        for name, id_ in section_map.items():
            notice_data[id_] = {"section_name": name, **sections[name]}
        notice_data["afm-embedded-header"] = {"scope": "Per-file AFM header name and raw Notice/Comment Copyright line hashes; not the font program or standalone permission text"}
        counts = dict(sorted(collections.Counter(r["category"] for r in rows).items()))
        need(counts == {"bakoma-cm-afm": 6, "bakoma-cm-ttf": 8, "dejavu-notice": 1, "dejavu-ttf": 14,
                        "image-resource": 51, "lastresort-ttf": 1, "legacy-other-afm": 41, "native-pyd": 8,
                        "other-data": 3, "other-style": 30, "pdfcore-afm": 14, "pdfcore-readme": 1,
                        "sample-asset": 14, "sample-readme": 1, "solarized-style": 1,
                        "stix-notice": 1, "stix-ttf": 17}, "Category counts changed")
        report = {"scope": "Historical r168 ordinary Matplotlib data and eight native PEs; exact private wheel members, wheel RECORD and prior notice corpus; no native execution, embedded object/source proof, legal coverage, release decision or candidate/install validation",
                  "pinned_sha256": PINS, "historical_inventory": INVENTORY, "historical_inventory_sha256": INVENTORY_SHA,
                  "locked_wheel": {k: locked[0][k] for k in ("name", "version", "filename", "bytes", "wheel_sha256")},
                  "counts": {"scope_members": 212, "data_members": 204, "native_pe_members": 8, "exact_matches": 212,
                             "wheel_data_missing": 0, "extra_historical_data": 0, "standalone_r167_notice_matches": 2,
                             "exact_data_bytes": sum(r["bytes"] for r in rows if r["wheel_member"].startswith(DATA)),
                             "exact_native_bytes": sum(r["bytes"] for r in rows if r["category"] == "native-pyd"),
                             "r167_notice_reference_count": 3, "by_category": counts},
                  "reference_ids_are_leads_not_coverage": True,
                  "references": notice_data,
                  "other_combined_license_sections_not_determined": {
                      name: section for name, section in sections.items() if name not in section_map},
                  "rows": rows}
        with args.report.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    main()
