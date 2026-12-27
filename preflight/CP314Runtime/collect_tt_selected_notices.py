"""Collect pinned, non-executable step-42 texts and separate source-header evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from derive_tne import require, row
from stage_tt_retained_native import link, read_pinned
from prepare_tt_selected_inputs import safe_file

PLAN = "docs/evidence/tt-cp314-native-notice-inputs-step42.json"
PLAN_SHA = "25787a98f4037d81d8c5c9de7aa0a5ecda26d1c918d6613e6feca10e279ee419"


def collect(hub, retained, output):
    require(not output.exists() and not link(output) and not link(retained), "New distinct private output required")
    hub, retained = hub.resolve(strict=True), retained.resolve(strict=True)
    output = output.parent.resolve(strict=True)/output.name
    require(all(not output.is_relative_to(p) and not p.is_relative_to(output) for p in (hub, retained)),
            "Output must be disjoint")
    plan = read_pinned(hub/PLAN, PLAN_SHA)
    require(plan["schema"]=="tt-step42-private-notice-inputs-v1", "Unexpected notice plan")
    content = {}
    seen = set()
    for item in plan["files"]:
        name = item["destination"]
        require(name.casefold() not in seen and item["kind"] in ("notice", "header") and
                name.startswith("licenses/native-replacements/" if item["kind"]=="notice" else "header-evidence/"),
                "Invalid or duplicate notice destination")
        seen.add(name.casefold())
        source = safe_file({"hub":hub,"retained":retained}[item["root"]], item["source"])
        b = source.read_bytes()
        require(row(name,b)=={"path":name,"bytes":item["bytes"],"sha256":item["sha256"]},
                "Notice source differs: "+name)
        require(b"\0" not in b, "Unexpected non-text notice input")
        content[name] = b
    output.mkdir()
    for name,b in sorted(content.items()):
        p=output/name
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(b)
    result={"scope":"Pinned notice inputs for independent review, header source evidence kept outside payload.",
            "notice_plan_sha256":PLAN_SHA,"files":[row(name,b) for name,b in sorted(content.items())]}
    (output/"notice-inputs-receipt.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8",newline="\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hub","retained","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    collect(args.hub,args.retained,args.output)


if __name__=="__main__":
    main()
