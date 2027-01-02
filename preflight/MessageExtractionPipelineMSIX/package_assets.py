"""Derive private package logos and a listing icon from one approved PNG master."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from package_stage import APPROVED_SHAPES, BASE_PATHS, HUB, ledger, separate


MAX_MASTER_BYTES = 16 * 1024**2


def derive(master: Path, expected_sha256: str, output: Path, *, confirmed: bool) -> dict:
    if not confirmed:
        raise ValueError("An approved original artwork and private asset creation are required")
    separate(master, output, HUB)
    if output.exists() or output.is_symlink():
        raise ValueError("Asset output must be a new directory")
    for parent in reversed(output.absolute().parents):
        ledger.safe_stat(parent, directory=True)
    size, digest = ledger.hash_regular_file(master)
    if size > MAX_MASTER_BYTES or digest != expected_sha256:
        raise ValueError("Master artwork bytes differ from reviewed SHA-256 or exceed bounds")
    # Pillow is an artwork-only tool already used in the hub. Do not install
    # it in the runtime/freezer environment or add it to the shipped payload.
    from PIL import Image, __version__ as pillow_version

    with Image.open(master) as source:
        if source.format != "PNG" or source.width != source.height or not 600 <= source.width <= 4096:
            raise ValueError("Expected a single square 600–4096 pixel PNG master")
        if getattr(source, "n_frames", 1) != 1:
            raise ValueError("Expected static original artwork, not an animation")
        source.verify()
    with Image.open(master) as source:
        original = source.convert("RGBA")
        # Do not propagate arbitrary source metadata into package/listing PNGs.
        original.info.clear()
    if ledger.hash_regular_file(master) != (size, digest):
        raise ValueError("Master changed while reading")
    output.mkdir()
    assets = output / "Assets"
    listing = output / "Listing"
    assets.mkdir()
    listing.mkdir()
    for path in sorted(BASE_PATHS):
        name = Path(path).stem
        for suffix in ("", ".scale-200", ".scale-400"):
            asset = f"Assets/{name}{suffix}.png"
            pixels = APPROVED_SHAPES[asset]
            original.resize((pixels, pixels), Image.Resampling.LANCZOS).save(output / asset, format="PNG")
    original.resize((300, 300), Image.Resampling.LANCZOS).save(listing / "AppTile300.png", format="PNG")
    report = {"master_sha256": digest, "pillow_version": pillow_version,
              "assets": ledger.capture_tree(assets), "listing": ledger.capture_tree(listing),
              "scope": "derived private candidate artwork; visually review every size before approval"}
    (output / "artwork-evidence.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master", type=Path, required=True)
    parser.add_argument("--master-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--confirm-approved-artwork", action="store_true")
    args = parser.parse_args()
    print(json.dumps(derive(args.master, args.master_sha256, args.output,
                            confirmed=args.confirm_approved_artwork), indent=2))


if __name__ == "__main__":
    main()
