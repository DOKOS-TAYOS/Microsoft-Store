# TransTools 0.3.0 — independent source/rebuild materials

For the proposed Microsoft Store package 1.0.0.0, x64, application source
commit `abcdc027bc306eb1e3a0f09365674914a6030d02`. The app code remains MIT; the
included components and their modified versions retain applicable licenses.
The package-specific notices and candidate/component identities accompany
the separately staged shared and app-specific material indexes.

## Rebuild or recombine in a directory you control

### Verify archived lock bytes without rewriting them

A retained TAR member can represent the exact pinned Git lock after a line-ending conversion. If and only if a documented LF-to-CRLF conversion reproduces the member byte-for-byte, compare the original Git blob and the converted candidate against the actual TAR member's size, SHA-256 and Git blob ID. Compare parsed logical rows with the pinned input manifest as a separate check. Perform conversion in memory or on a temporary copy; never normalize, replace or repack the retained archive. Stop if any byte differs beyond that exact conversion. Do not generalize this exception to other files or transformations.

For SoXR's combined wrapper/library diagnostic, build only from the fixed source, locks and flags. Confirm the wheel's `cp312-abi3-win_amd64` tag, `RECORD`, notices and extension identity before loading it. Test the one marked variant with the historical CPython 3.12.10 x64 diagnostic and, where compatibility is claimed, load the same extension in the target CPython 3.14.11 x64 environment using synthetic audio. Record the source marker returned by the loaded extension and the resample result. This demonstrates a local technical route only; it is not legal clearance or a production artifact. Static PE import/export checks likewise do not prove all calls, static linkage or redistribution rights.

1. Unpack the selected application source TAR (not the older 0.2.2 source).
   Keep the source, local builds and any synthetic test profile separate
   from the signed Store installation and user data. Obtain conventional
   CPython 3.14.11 x64 and the reviewed build tools yourself. The Windows
   compiler/SDK/redistributables are not granted an open-source license by
   this material.
2. Review the exact runtime and tools locks under `locks/`. Acquire the
   publicly available wheels for the compatible interpreter using both locks
   with hash verification; install into an independent virtual environment
   using a verified local wheel directory and
   `python -m pip install --no-index --find-links <wheel-directory> --require-hashes --no-deps -r runtime-proposed.lock -r tools-proposed.lock`.
   Use the paths of the supplied lock files. Do not install arbitrary
   unpinned substitutes as if they were the reviewed inputs.
3. Review the pinned `recipe-texts/`, native adapter TARs, exact source,
   configuration and patch files. For libsndfile use the exact source and
   MAT4 patch, the controlled Windows shared-library recipe and its
   configuration; use the retained source/patch/recipe materials for SoXR,
   including the nanobind source and explicit generated version/config
   overlays. The actual SoXR extension combines the wrapper and library;
   rebuilding the extension is the applicable replacement route, not a
   promise that an independent libsoxr DLL can be swapped. Use the separate
   shared ILP64 material asset and the included LP64 source/recipe for the
   two distinct OpenBLAS ABIs.
4. For a modified library, work on your own source copy after verifying
   the original inputs, then configure/build it with its required tools
   under their own licenses. The historical reviewed baseline scripts
   intentionally reject changed release inputs; use them to reproduce the
   baseline preparation, not as restrictions on your own modifications.
   Adapt the local build commands for the modified version. Use the
   interface-compatible libsndfile replacement at
   `_internal/_soundfile_data/libsndfile_x64.dll` and the rebuilt SoXR
   extension at `_internal/soxr/soxr_ext.pyd` in your own frozen onedir
   payload, or use those libraries with your local Python application.
   The independently tested libsndfile diagnostic retained all 41 required
   exports and round-tripped synthetic stereo PCM through SoundFile; the
   SoXR modified-wrapper diagnostic passed the synthetic and regression
   checks. The diagnostic binaries are not release assets.
5. The supplied portable PyInstaller specification and Store hooks are
   the source-level route, not an installed-package modification. Set
   `TT_SOURCE_ROOT` to your extracted source root and
   `TT_STORE_HOOK_ROOT` to the supplied hook directory. Review the spec and
   use the retained PyInstaller version with the portable spec in your
   own output/work directories. Retain the source logo at
   `images/TransTools_logo.png`. The Store projection removes optional
   ReportLab font files under `_internal/reportlab/fonts/` and the legacy
   Matplotlib PostScript metrics under
   `_internal/matplotlib/mpl-data/fonts/afm/`; retain PDF core fonts, used
   TrueType fonts and their notices. The Store spec omits the two affected
   Pillow ImageMath implementations. If you rebuild a version with other
   dependencies, separately assess those dependencies and license changes.
   The package's remaining native CRT providers are chosen from an
   independently licensed and eligible Microsoft REDIST installation;
   do not copy private Windows files from another machine.
6. Run and test the resulting independent build with fictitious data.
   Do not sign it with the original publisher's identity, replace a
   protected WindowsApps file or rely on a Store installation being
   writable. A distinct locally-built version need not reproduce the
   official package's SHA-256. Keep notices and rights applicable to the
   modified version.

A separate notice asset contains the exact selected license texts,
including the original LGPL 2.1 declarations, LGPL/GPL version 3 reference
texts and other applicable attributions. The version-specific material index identifies the selected assets and checksums. The licenses of the components control the applicable rights.
