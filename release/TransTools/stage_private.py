"""Explicit private staging from independently reviewed exact TT inputs.

No packer, signer, installer, upload, distribution or release authorization.
Never invoked by an active workflow; use only with separate stage approval on
an exclusive trusted private workspace. A failure may leave partial output.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

from final_file_ledger import (
    canonical_rows, capture_tree, file_identity, ledger_digest, read_ledger,
    safe_stat, same_path_handle, unchanged_after_read, verify_tree,
)
from manifest_contract import read_contract, render_manifest
from package_postflight import staged_ledger
from review_candidate import read_plan, verify_candidate


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def absent_stage_root(stage: Path, inputs: tuple[Path,...]) -> Path:
    stage=Path(stage)
    require(".." not in stage.parts,"Stage path has parent traversal")
    stage=stage.absolute()
    for ancestor in reversed(stage.parents):
        safe_stat(ancestor,directory=True)
    require(not os.path.lexists(stage),"Stage path already exists")
    prospective=stage.resolve(strict=False)
    for root in inputs:
        real=Path(root).resolve(strict=True)
        require(not prospective.is_relative_to(real) and not real.is_relative_to(prospective),
                "Stage overlaps a reviewed input root")
    return stage


def copy_reviewed_file(source: Path, destination: Path, row: dict[str,Any]) -> None:
    """Copy one regular reviewed byte stream into an exclusive new file."""
    before=safe_stat(source,directory=False)
    require(before.st_size==row["bytes"],"Source file size differs from review")
    fd=os.open(source,os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
    count=0;digest=hashlib.sha256()
    with os.fdopen(fd,"rb") as src,destination.open("xb") as dst:
        opened=os.fstat(src.fileno())
        require(same_path_handle(before,opened),"Source file changed before copying")
        while chunk:=src.read(1024*1024):
            count+=len(chunk)
            require(count<=row["bytes"],"Source file exceeds reviewed size")
            digest.update(chunk);dst.write(chunk)
        after=os.fstat(src.fileno())
        require(file_identity(after)==file_identity(opened),"Source changed during copying")
        require(unchanged_after_read(source,before,after,src.fileno()),"Source changed after copying")
    require(count==row["bytes"] and digest.hexdigest()==row["sha256"],"Copied content differs from review")


def stage_reviewed_inputs(*,plan_raw:bytes,trusted_plan_sha256:str,evidence:dict[str,bytes],frozen:Path,
                          assets:Path,private_sources:Path,stage:Path,staged_raw:bytes,
                          trusted_staged_sha256:str) -> dict:
    """Verify same candidate and independently reviewed composition, then stage.

    This is an explicit write operation ONLY to the newly requested directory.
    Caller must authorize private construction separately; matching pins do not
    establish that approval. No cleanup or retry over an existing directory.
    """
    frozen,assets,private_sources=map(Path,(frozen,assets,private_sources))
    stage=absent_stage_root(stage,(frozen,assets,private_sources))
    # All gates run before creating a directory or copying bytes.
    candidate=verify_candidate(plan_raw=plan_raw,trusted_plan_sha256=trusted_plan_sha256,
                                evidence=evidence,frozen=frozen,assets=assets,private_sources=private_sources)
    pins=read_plan(plan_raw,trusted_plan_sha256)["evidence_sha256"]
    expected=staged_ledger(evidence["freeze_ledger"],pins["freeze_ledger"],
                           evidence["manifest_contract"],pins["manifest_contract"])
    require(ledger_digest(expected)==trusted_staged_sha256 and expected==staged_raw
            and candidate["staged_ledger_sha256"]==trusted_staged_sha256,
            "Reviewed staged ledger does not equal exact candidate composition")
    staged_rows=read_ledger(staged_raw,trusted_staged_sha256)
    frozen_rows=read_ledger(evidence["freeze_ledger"],pins["freeze_ledger"])
    contract=read_contract(evidence["manifest_contract"],pins["manifest_contract"])
    manifest=render_manifest(evidence["manifest_contract"],pins["manifest_contract"])
    stage.mkdir(exist_ok=False)
    for row in frozen_rows:
        relative=row["path"].split("/");destination=stage.joinpath(*relative)
        destination.parent.mkdir(parents=True,exist_ok=True)
        copy_reviewed_file(frozen.joinpath(*relative),destination,row)
    for row in contract["assets"]:
        relative=row["path"].split("/");destination=stage.joinpath(*relative)
        destination.parent.mkdir(parents=True,exist_ok=True)
        copy_reviewed_file(assets/relative[-1],destination,row)
    # Package-owned manifest is added last; never overwrite any input file.
    with (stage/"AppxManifest.xml").open("xb") as stream:
        stream.write(manifest)
    verify_tree(stage,staged_raw,trusted_staged_sha256)
    # Recheck source closure after staging; failure leaves a partial/unaccepted
    # stage for diagnosis and absolutely does not imply permission to pack.
    verify_tree(frozen,evidence["freeze_ledger"],pins["freeze_ledger"])
    expected_assets=canonical_rows([{"path":r["path"].removeprefix("Assets/"),"bytes":r["bytes"],"sha256":r["sha256"]}
                                    for r in contract["assets"]])
    require(capture_tree(assets)==expected_assets,"Asset input tree changed during staging")
    return {"scope":"Exact private staging only; no packer or distribution authority",
            "stage_created":True,"staged_files":len(staged_rows),"staged_ledger_sha256":trusted_staged_sha256,
            "manifest_sha256":candidate["manifest_sha256"],"candidate_review":candidate,
            "package_created":False,"sdk_validated":False,"signed":False,"distribution_authorized":False}
