"""Pure derivation of the reviewed libsndfile diagnostic with archive retention.

No compilation, filesystem writes, download or redistribution authorization.
Use only for a separately approved isolated retained private recipe.
"""
from __future__ import annotations

import hashlib

BASE_GIT_PATH = "preflight/TransToolsAudio/build_candidate.ps1"
BASE_SHA256 = "41a40a9080806c85c894dec5e8237313548f0537b19cf6fdd66eb727e7ebb845"

_HEADER = b"# Disposable Windows hosted-runner diagnostic, never a production or public binary.\n"
_RETAINED_HEADER = (
    b"# Private retained variant of the Windows diagnostic; not an approved production build.\n"
)
_SCOPE = (
    b"    scope = 'hosted diagnostic; toolchain patch captured before build; "
    b"no artifact redistribution'\n"
)
_RETAINED_SCOPE = (
    b"    scope = 'private retained diagnostic-derived recipe; "
    b"toolchain patch captured before build; no artifact redistribution'\n"
)
_REMOVE = b"Remove-Item $archive\n"
_CHECK = (
    b"if ((Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant() "
    b"-cne $sourceRecord['source_archive_sha256']) {\n"
    b"    throw 'Retained libsndfile source archive changed.'\n"
    b"}\n"
)
_KEEP = b"# Keep the exact emitted source archive for private material review.\n" + _CHECK
_FINAL = (
    b"# Check and record the actual archive after the build; the archive stays in Work.\n"
    + _CHECK
    + b"[ordered]@{\n"
    b"    name = 'libsndfile-source.tar'\n"
    b"    bytes = (Get-Item $archive).Length\n"
    b"    sha256 = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()\n"
    b"} | ConvertTo-Json | Set-Content -Encoding utf8 "
    b"(Join-Path $Evidence 'source-archive-retained.json')\n"
)


def derive_retained_recipe(original: bytes) -> bytes:
    """Return one exact LF-byte derivation; reject any unreviewed input."""
    if type(original) is not bytes or hashlib.sha256(original).hexdigest() != BASE_SHA256:
        raise ValueError("Unreviewed libsndfile recipe bytes; use the pinned raw Git blob")
    derived = original
    for old, new in ((_HEADER, _RETAINED_HEADER), (_SCOPE, _RETAINED_SCOPE), (_REMOVE, _KEEP)):
        if derived.count(old) != 1:
            raise ValueError("Unexpected libsndfile recipe structure")
        derived = derived.replace(old, new, 1)
    if not derived.endswith(b"\n"):
        raise ValueError("Unexpected libsndfile recipe termination")
    return derived + _FINAL
