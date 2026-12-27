import re

import pytest
import stage_app_local_crt as adapter
from cp314_pack_only import sha


def fake_canonical(name):
    match = re.fullmatch(r"(msvcp140|vcruntime140)(?:-[0-9a-f]{32})?\.dll", name)
    return match.group(1) + ".dll" if match else None


def test_provider_exact_hash_and_symbols(tmp_path):
    p = tmp_path / "msvcp140.dll"
    p.write_bytes(b"synthetic provider")
    ref = {
        "files": {p.name: sha(p.read_bytes())},
        "msvcp140_required_alias_symbols": ["required"],
    }

    def inspect(data, exports):
        return {"machine": 0x8664, "version": adapter.VERSION, "exports": ["required"]}

    assert (
        adapter.check_provider(tmp_path, inspect, ref)[p.name]["sha256"]
        == ref["files"][p.name]
    )
    p.write_bytes(b"altered")
    with pytest.raises(ValueError, match="SHA-256"):
        adapter.check_provider(tmp_path, inspect, ref)


def test_provider_missing_export(tmp_path):
    p = tmp_path / "msvcp140.dll"
    p.write_bytes(b"synthetic")
    ref = {
        "files": {p.name: sha(p.read_bytes())},
        "msvcp140_required_alias_symbols": ["required"],
    }

    def inspect(data, exports):
        return {"machine": 0x8664, "version": adapter.VERSION, "exports": []}

    with pytest.raises(ValueError, match="symbols"):
        adapter.check_provider(tmp_path, inspect, ref)


def test_exact_alias_consumers():
    import json

    ref = json.loads(adapter.ALIAS_REFERENCE.read_bytes())
    alias = ref["alias"]
    provider = ref["providers"][0]["sha256"]
    files = {"_internal/" + alias: {"sha256": provider}}
    for row in ref["literal_members"]:
        if row["classification"] == "pe-consumer" and row["wheel"].startswith("numpy-"):
            files["_internal/" + row["member"]] = {"sha256": row["sha256"]}
    assert len(adapter.check_alias_input(files, "dl", fake_canonical, ref)) == 2
    with pytest.raises(ValueError, match="Consumer absent"):
        adapter.check_alias_input(files, "rl", fake_canonical, ref)
    files["_internal/msvcp140-" + "0" * 32 + ".dll"] = {"sha256": provider}
    with pytest.raises(ValueError, match="Unexpected CRT alias"):
        adapter.check_alias_input(files, "dl", fake_canonical, ref)


def test_authorization_refusal(tmp_path, monkeypatch):
    monkeypatch.delenv("STORE_CP314_NATIVE_STAGE_AUTHORIZED", raising=False)
    with pytest.raises(ValueError, match="authorization"):
        adapter.stage(
            tmp_path / "source",
            tmp_path / "dest",
            tmp_path / "redist",
            "rl",
            "1.1.6.0",
            "0" * 64,
        )
    assert not (tmp_path / "dest").exists()
