"""Derive a private notice-only TNE pack input from the owner's tested step-32 MSIX.

No freezing, native changes, pack, signing, installation, or release approval.
Read the retained package only; only the 1,399 independently reviewed prepack
rows and the exact HACL* notice may reach the new payload.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile

from derive_tne import require, sha, file_sha, inventory_digest, load_plan, row
from pack_tne import reviewed_inventory
from assemble_tne import extra_material, verify

OLD_PACKAGE_SHA = "fc339b4dfba3b7d267b32fc9519deda20070500d0de58fe56a47e947624591a3"
OLD_INVENTORY_SHA = "38fab4528a8680b62a23463f606c655fd868c733a81f9a9158b72f1fc2fa0293"
OLD_DIGEST = "5fb985e28dc282ea8deb18b12b497b8ea900461abad4bc131260b0f86865b82f"
NEW_DIGEST = "a5902e44e2fcae8165ecafdf6fba5fe13414c69b07c80af66c659a5afef8ac29"
NEW_INVENTORY_SHA = "085f60481f112aae268825f50433c0a87e3652b43f2cffef10b9c2b64b2e273f"
NOTICE = "licenses/runtime/cp314-native-supplement/HACL-star/LICENSE.generated-MIT.txt"


def project(base, notice):
    require(len(base) == 1399 and inventory_digest(base) == OLD_DIGEST and NOTICE not in base,
            "Not the reviewed step-32 prepack inventory")
    require(len(notice) == 1207 and sha(notice) == "998ce04fb8ad9dedb0bc1b44938f8c3dcf1089780fa105ce1c8c30fb5554d78c",
            "HACL* notice identity differs")
    expected = dict(base)
    expected[NOTICE] = row(NOTICE, notice)
    raw = (json.dumps(sorted(expected.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()
    require(len(expected) == 1400 and sum(r["bytes"] for r in expected.values()) == 93746787
            and inventory_digest(expected) == NEW_DIGEST and sha(raw) == NEW_INVENTORY_SHA,
            "Independently reviewed notice-only projection differs")
    return expected, raw


def clean_path(path):
    return not any(p.is_symlink() or getattr(p, "is_junction", lambda: False)() for p in (path, *path.parents))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub", "old-package", "old-inventory", "output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--confirm-private-notice-only-copy",action="store_true")
    args=parser.parse_args()
    require(args.confirm_private_notice_only_copy and sys.platform == "win32"
            and sys.version_info[:3] == (3,14,11), "Explicit private CP314 Windows copy authorization required")
    hub=args.hub.resolve(strict=True)
    sys.path.insert(0,str(hub/"preflight/TensorNetworkEditorMSIX"))
    from pack_private import stored_msix_name
    require(all(clean_path(p.absolute()) for p in (args.old_package,args.old_inventory,args.output)), "Unsafe private path")
    package=args.old_package.resolve(strict=True)
    require(package.stat().st_size==46765309 and file_sha(package)==OLD_PACKAGE_SHA,"Old unsigned MSIX identity differs")
    base=reviewed_inventory(args.old_inventory,OLD_INVENTORY_SHA,load_plan(hub))
    notice=extra_material(hub,include_hacl=True)[NOTICE]
    expected,raw=project(base,notice)
    output=args.output.absolute()
    require(not output.exists() and output.parent.is_dir() and ".." not in output.parts,"Use fresh output directory")
    output=output.parent.resolve(strict=True)/output.name
    require(all(not output.is_relative_to(r) and not r.is_relative_to(output)
                for r in (hub,package,args.old_inventory.resolve(strict=True))),"Output overlaps inputs/hub")
    # The exact old MSIX has already passed complete content validation. Read
    # only canonical encoded members corresponding to the pinned prepack rows;
    # no generic archive extraction and no package metadata in the copy.
    output.mkdir()
    payload=output/"payload";payload.mkdir()
    with zipfile.ZipFile(package) as archive:
        found={}
        allowed={stored_msix_name(n):n for n in base}
        for info in archive.infolist():
            if info.orig_filename not in allowed:
                continue
            name=allowed[info.orig_filename]
            require(name not in found and info.filename==info.orig_filename and not info.is_dir()
                    and info.file_size==base[name]["bytes"],"Unexpected source package member")
            b=archive.read(info)
            require(row(name,b)==base[name],"Source package member differs")
            target=payload/name;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:f.write(b)
            found[name]=base[name]
        require(found==base,"Old package missing prepack data")
    f=payload/NOTICE;f.parent.mkdir(parents=True,exist_ok=True)
    with f.open("xb") as stream:stream.write(notice)
    verify(payload,expected)
    require(file_sha(package)==OLD_PACKAGE_SHA,"Original MSIX altered")
    (output/"final-inventory.json").write_bytes(raw)
    report={"scope":"Private notice-only prepack copy; no pack or rights approval", "files":len(expected),
            "bytes":sum(r["bytes"] for r in expected.values()),"old_unsigned_msix_sha256":OLD_PACKAGE_SHA,
            "canonical_inventory_sha256":NEW_DIGEST,"inventory_file_sha256":NEW_INVENTORY_SHA}
    (output/"notice-only-result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":main()
