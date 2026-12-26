"""Private first TT MSIX preparation; no signing/install/Store action.

The exact native projection is conditional on remaining native source/rights and
audio acceptance. A later native replacement needs a reviewed new projection;
do not change the selected inventory digest to bypass it.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from derive_tne import require, sha, file_sha, inventory_digest
from derive_tt import load_inputs, predict
from pack_tne import reviewed_inventory
from collect_tt_notices import material
from collect_tne_notices import NOTICE_PLAN_SHA, pinned_json

F="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
U= "http://schemas.microsoft.com/appx/manifest/uap/windows10"
U10=U+"/10"
R=F+"/restrictedcapabilities"
LOGO="images/TransTools_logo.png"
LOGO_SHA="af2e4f1bb7958da47e05099be63bf5be7282946212d5ca45ce594adaf5f13bd1"
# Owner-selected Windows 11 24H2 technical floor, not a tested-support claim.
MIN_WINDOWS="10.0.26100.0"


def manifest(identity):
    for prefix,uri in (("",F),("uap",U),("uap10",U10),("rescap",R)):
        ET.register_namespace(prefix,uri)
    def f(name):return "{"+F+"}"+name
    root=ET.Element(f("Package"),{"IgnorableNamespaces":"uap uap10 rescap"})
    ET.SubElement(root,f("Identity"),{"Name":identity["name"],"Publisher":identity["publisher"],
                  "Version":identity["version"],"ProcessorArchitecture":"x64"})
    props=ET.SubElement(root,f("Properties"))
    for name,val in (("DisplayName",identity["display_name"]),("PublisherDisplayName",identity["publisher_display_name"]),
                     ("Logo",r"Assets\StoreLogo.png")):ET.SubElement(props,f(name)).text=val
    resources=ET.SubElement(root,f("Resources"))
    for lang in ("en-us","es-es"):ET.SubElement(resources,f("Resource"),{"Language":lang})
    deps=ET.SubElement(root,f("Dependencies"))
    ET.SubElement(deps,f("TargetDeviceFamily"),{"Name":"Windows.Desktop","MinVersion":MIN_WINDOWS,"MaxVersionTested":MIN_WINDOWS})
    apps=ET.SubElement(root,f("Applications"))
    app=ET.SubElement(apps,f("Application"),{"Id":"App","Executable":"TransTools.exe",
                     "{"+U10+"}RuntimeBehavior":"win32App","{"+U10+"}TrustLevel":"mediumIL"})
    ET.SubElement(app,"{"+U+"}VisualElements",{"DisplayName":identity["display_name"],
                  "Description":"Voice tracking and transition support.",
                  "BackgroundColor":"transparent","Square150x150Logo":r"Assets\Square150x150Logo.png",
                  "Square44x44Logo":r"Assets\Square44x44Logo.png"})
    caps=ET.SubElement(root,f("Capabilities"))
    ET.SubElement(caps,"{"+R+"}Capability",{"Name":"runFullTrust"})
    # Voice recording is a real feature. Declare intent; actual packaged
    # microphone permissions and app's separate consent still require testing.
    ET.SubElement(caps,f("DeviceCapability"),{"Name":"microphone"})
    ET.indent(root)
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)


def assets(logo,out):
    from PIL import Image,ImageOps
    require(file_sha(logo)==LOGO_SHA,"Original logo differs")
    with Image.open(logo) as src:
        require(src.format=="PNG","Original PNG required")
        image=src.convert("RGBA")
    out.mkdir()
    for name,base in (("StoreLogo",50),("Square44x44Logo",44),("Square150x150Logo",150)):
        for scale,suffix in ((1,""),(2,".scale-200")):
            size=base*scale
            scaled=ImageOps.contain(image,(size,size),Image.Resampling.LANCZOS)
            canvas=Image.new("RGBA",(size,size))
            canvas.alpha_composite(scaled,((size-scaled.width)//2,(size-scaled.height)//2))
            canvas.save(out/(name+suffix+".png"),format="PNG")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hub","raw-zip","reference","payload","inventory","identity","makeappx","work","evidence"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--inventory-sha256",required=True)
    parser.add_argument("--confirm-reviewed-inventory-identity-and-private-pack",action="store_true")
    args=parser.parse_args()
    require(args.confirm_reviewed_inventory_identity_and_private_pack and
            sys.platform=="win32" and sys.version_info[:3]==(3,14,11),
            "Private pack requires explicit review/authorization and retained Windows CP314 venv")
    hub=args.hub.resolve(strict=True)
    sys.path.insert(0,str(hub/"preflight/TensorNetworkEditorMSIX"))
    from prepare_msix import verify_tree,_unique_json,require_no_install_origin
    from pack_private import add_package_files,inspect_unsigned_msix,write_evidence
    p,ref=load_inputs(hub,args.reference)
    _,native,changes,_=predict(args.raw_zip,p,ref)
    expected=reviewed_inventory(args.inventory,args.inventory_sha256,
                               {"expected_native_only_inventory_sha256":inventory_digest(native),
                                "expected_native_only_count":len(native)})
    require_no_install_origin(expected)
    recorded=json.loads((hub/"preflight/TransToolsMSIX/store_identity.json").read_text("utf-8"),object_pairs_hook=_unique_json)
    identity=json.loads(args.identity.read_text("utf-8-sig"),object_pairs_hook=_unique_json)
    require(identity==recorded,"Require exact selected first-package identity and version")
    require(args.makeappx.is_file() and args.makeappx.name.casefold()=="makeappx.exe","Actual SDK MakeAppx.exe required")
    require(not args.payload.is_symlink() and not args.payload.is_junction(),"Unsafe payload")
    frozen=args.payload.resolve(strict=True)
    verify_tree(frozen,expected)
    n=pinned_json(hub/"docs/evidence/tne-tt-cp314-notice-plan-step21.json",NOTICE_PLAN_SHA)
    lookup={(wheel,member):f"licenses/python/{dist}/{member}"
            for dist,wheel,member,digest,size in n["apps"]["tt"]["additional_wheel_notice_rows"]}
    selected=material(hub,changes,(frozen/"licenses/application/LICENSE").read_bytes(),
                      lambda wheel,member:(frozen/lookup[(wheel,member)]).read_bytes())
    for name,data in selected.items():
        require(name in expected and expected[name]["bytes"]==len(data) and expected[name]["sha256"]==sha(data),
                "Required selected notice differs")
    work=args.work
    require(not work.exists() and not work.is_symlink() and not work.is_junction(),"New private workspace required")
    work=work.parent.resolve(strict=True)/work.name
    require(not work.is_relative_to(hub) and not work.is_relative_to(frozen) and not frozen.is_relative_to(work),
            "Workspace not separate")
    evidence=args.evidence.absolute()
    require(not evidence.exists() and not evidence.is_symlink() and not evidence.is_junction()
            and not evidence.is_relative_to(work) and not evidence.is_relative_to(frozen),"Separate evidence required")
    work.mkdir();stage=work/"staging"
    shutil.copytree(frozen,stage,symlinks=True)
    verify_tree(stage,expected)
    assets(stage/LOGO,stage/"Assets")
    (stage/"AppxManifest.xml").write_bytes(manifest(identity))
    add_package_files(stage,expected);verify_tree(stage,expected)
    candidate=work/"TransTools.unsigned.msix"
    subprocess.run([str(args.makeappx.resolve(strict=True)),"pack","/d",str(stage),"/p",str(candidate)],check=True)
    verify_tree(stage,expected)
    result=inspect_unsigned_msix(candidate,expected)
    write_evidence(evidence,result,identity,args.inventory_sha256,"packed-and-content-verified")


if __name__=="__main__":main()
