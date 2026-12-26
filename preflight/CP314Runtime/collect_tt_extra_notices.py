"""Materialize supplemental public TT notices; no network, raw mutation or pack."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from derive_tne import require, safe_path, sha, row
from collect_tne_notices import pinned_json, git_text

PLAN = "docs/evidence/tt-cp314-supplemental-notices-step28.json"
PLAN_SHA = "a2e4f9e54f30adf69067a5d96fbadd1c947bd1caf2331be42824202c9a5d8d82"


def material(hub):
    plan = pinned_json(hub / PLAN, PLAN_SHA)
    rows = plan["rows"]
    require(len(rows) == 51 and len({r["sha256"] for r in rows}) == 20,
            "Incomplete Rust source notice roster")
    out = {}
    attributed = []
    for r in rows + plan["extra"]:
        # Verify the retained alternative too; do not imply that selecting
        # Apache-2.0 for self_cell independently imposes GPL-2.0.
        data = git_text(hub, safe_path(r["reference"]), r["sha256"], r["bytes"])
        if not r.get("selected_for_preliminary_notice_bundle", True):
            continue
        category = "rust" if r in rows else "native"
        name = safe_path(f'licenses/supplemental/{category}/{r["component"]}-{r["version"]}/{r["member"]}')
        require(name.casefold() not in {n.casefold() for n in out}, "Duplicate notice destination")
        out[name] = data
        attributed.append({"path":name,"component":r["component"],"version":r["version"],
                           "license_expression":r["license_expression"],"sha256":r["sha256"]})
    require(len(out) == 53, "Unexpected selected supplemental files")
    index = {"scope":"Supplemental notices; not a complete SBOM or rights decision. "
                     "Dual-license texts preserve alternatives. Proposed self_cell branch: Apache-2.0; "
                     "verify final effective license applicability before distribution.",
             "components":attributed}
    out["licenses/supplemental/NOTICE-INDEX.json"] = (json.dumps(index,ensure_ascii=False,indent=2)+"\n").encode()
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    hub = args.hub.resolve(strict=True)
    output = args.output
    require(not output.exists() and not output.is_symlink() and
            not getattr(output, "is_junction", lambda:False)(), "Choose a new private output")
    output = output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub), "Output must be outside hub")
    contents = material(hub)
    output.mkdir()
    for name,data in sorted(contents.items()):
        p=output/name
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:
            f.write(data)
    report = {"scope":"Supplemental source notice references only; no pack or distribution.",
              "files":[row(n,b) for n,b in sorted(contents.items())]}
    with (output/"notice-materials.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
