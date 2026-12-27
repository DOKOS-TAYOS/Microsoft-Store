"""Prepare private TT replacement notice inputs from the verified step-42 ZIP.

No application payload, license clearance, package, installation or deployment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile

from derive_tne import require, row
from stage_tt_retained_native import inventory, link, read_pinned
from prepare_tt_selected_inputs import check_zip
from assemble_tt_retained import selected_additions

ZIP_SHA = "2a28cb011ff61ad628fccf18cfb381ed5d3f85770c87977435c21318ef02f7cf"
NATIVE_SHA = "7b4095656cf26e8c378b5082b56131cc76dccfff51bfc51720fd0180457dcdca"
INPUT_PLAN = "docs/evidence/tt-cp314-native-notice-inputs-step42.json"
INPUT_SHA = "25787a98f4037d81d8c5c9de7aa0a5ecda26d1c918d6613e6feca10e279ee419"
ASSEMBLY_PLAN = "docs/evidence/tt-cp314-retained-assembly-step44.json"
ASSEMBLY_SHA = "35703cdafdd9f01861832d6cdba67257ce7567b824e7c7d93bc84ff5f19ef69a"


def first_comment(data: bytes) -> bytes:
    require(data.startswith(b"/*") and b"*/" in data, "Missing leading source notice")
    end = data.index(b"*/") + 2
    require(data[end:end + 2] == b"\r\n" or data[end:end + 1] == b"\n",
            "Unexpected notice line ending")
    return data[:end] + (b"\r\n" if data[end:end + 2] == b"\r\n" else b"\n")


def extract_notices(archive: zipfile.ZipFile, input_plan: dict,
                    expected: dict) -> dict[str, bytes]:
    receipt = json.loads(archive.read("reports/notice-inputs-receipt.json"))
    require(receipt["notice_plan_sha256"] == INPUT_SHA, "Notice receipt mismatch")
    receipt_rows = inventory(receipt["files"])
    extracted: dict[str, bytes] = {}
    headers: dict[str, bytes] = {}
    for item in input_plan["files"]:
        name = item["destination"]
        expected_row = {"path": name, "bytes": item["bytes"], "sha256": item["sha256"]}
        require(receipt_rows.get(name) == expected_row, "Wrong received notice row")
        if item["kind"] == "notice" and name.startswith("licenses/native-replacements/"):
            member = name.replace("licenses/native-replacements/", "notices/", 1)
            target = extracted
        elif item["kind"] == "header" and name.startswith("header-evidence/"):
            member = name.replace("header-evidence/", "headers/", 1)
            target = headers
        else:
            raise ValueError("Invalid notice scope")
        data = archive.read(member)
        require(row(name, data) == expected_row and b"\0" not in data,
                "Notice or header identity differs")
        target[name] = data
    require(len(extracted) == 24 and len(headers) == 6 and
            set(receipt_rows) == set(extracted) | set(headers), "Unexpected input roster")
    snd = "header-evidence/sndfile/"
    sun = first_comment(headers[snd + "G72x-g721.c"])
    require(sun == first_comment(headers[snd + "G72x-g72x.c"]), "Sun notices differ")
    robin = [first_comment(headers["header-evidence/soxr/robin-map/" + name])
             for name in ("robin_growth_policy.h", "robin_hash.h", "robin_map.h")]
    require(robin[0] == robin[1] == robin[2], "Robin-map notices differ")
    extracted.update({
        "licenses/native-replacements/sndfile/G72x/SUN-NOTICE.txt": sun,
        "licenses/native-replacements/sndfile/sndfile.hh/BSD-NOTICE.txt":
            first_comment(headers[snd + "sndfile.hh"]),
        "licenses/native-replacements/soxr/robin-map/MIT-NOTICE.txt": robin[0],
    })
    require({name: row(name, data) for name, data in extracted.items()} == expected,
            "Derived notice roster differs from reviewed assembly plan")
    return extracted


def prepare(hub: Path, evidence: Path, output: Path) -> None:
    require(not output.exists() and not link(output), "Use a new private output")
    hub = hub.resolve(strict=True)
    output = output.parent.resolve(strict=True) / output.name
    require(not output.is_relative_to(hub) and not evidence.resolve(strict=True).is_relative_to(output),
            "Use a disjoint private output")
    check_zip(evidence, ZIP_SHA)
    plan = read_pinned(hub / INPUT_PLAN, INPUT_SHA)
    assembly = read_pinned(hub / ASSEMBLY_PLAN, ASSEMBLY_SHA)
    expected = selected_additions(assembly, NATIVE_SHA)
    with zipfile.ZipFile(evidence) as archive:
        files = extract_notices(archive, plan, expected)
    output.mkdir()
    for name, data in sorted(files.items()):
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(data)
    print(json.dumps({"scope": "Private additions only, no pack or rights clearance",
                      "files": len(files), "assembly_plan_sha256": ASSEMBLY_SHA}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub", "evidence", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    prepare(args.hub, args.evidence, args.output)


if __name__ == "__main__":
    main()
