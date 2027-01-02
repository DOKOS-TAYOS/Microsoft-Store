# TNE CP314 private candidate preparation (step 25)

The verified step15 tooling-clean raw and step20 functional evidence are retained.
The step21 shared VC145 report PASS is the static provider/host-OS basis, not
loading, minimum-OS or rights approval. Do not execute the historical r101
packer with substituted pins. No change to historical recipes or source.

1. `derive_tne.py --hub HUB --raw-zip RAW` predicts the exact native-only inventory
   from the reviewed archive. After explicit private derivation authorization,
   add `--reference REPORT --selection REDIST_SELECTION --output NEW_WORK
   --confirm-private-derivation` using the existing Windows CPython 3.14.11
   freeze venv. The script reuses the already observed selected provider bytes,
   validates literal runtime loader references and the exact older architecture
   source pins, and independently checks the two PE edits. No new freeze, DLL
   acquisition, application launch, package or distribution. Stop on mismatch.
   44 Windows copies, three old CRT files and five reviewed unused architecture
   files removed; three official canonical VC145 providers and two markers
   added; two NumPy consumer names edited. Three managed assemblies preserved.
   Expected native-only 1358 files, 93472314 bytes, canonical inventory digest
   `1d0383a51ccf34a38d9e65b739603338748522051036413e920c17b1186e90a6`.
2. `collect_tne_notices.py --hub HUB --raw-zip RAW --output NEW_MATERIALS` assembles
   36 exact notice files from previously retrieved public wheel texts, pinned
   CPython corpus, exact source notices in raw, proxy notice and new binary-edit
   notice. If retained historical SDK LICENSE bytes match the existing r101
   digest, add `--sdk-notice FILE`; otherwise the material remains incomplete.
   No mutation of the native-only payload. 18 unique public wheel texts cover
   21 selected additive rows, with canonical bootloader copy. CPython corpus
   Tcl/Tk not included; actual base PE comparison supports presence of other
   selected components but component applicability/source/rights remain open.
3. Review rights, source/exception, servicing, outstanding component notices,
   Pillow gate and any other release requirements. Select the complete final
   exact inventory only after a separate reviewed assembly of native-only
   payload and notice material plus any required additional notices. Private
   source and binary inputs remain outside the repo.
4. `pack_tne.py` is the new Windows-only unsigned MSIX packer, **not yet
   authorized to run**. Use explicit independently selected final inventory
   SHA-256, exact retained TNE identity with owner-selected newer package
   version, and real Windows SDK MakeAppx.exe. It requires the exact pinned
   native-only projection, all selected notices including SDK, actual-tree
   equality, original ICO, existing approved Win32 manifest model and
   byte-for-byte package inspection. No historical guard weakened. No actual
   MakeAppx, sign, install, upload or publishing in this preparation.

Portable prediction and notice assembly tested against the actual retained raw
and exact notice materials; five negative cases rejected. Synthetic unit tests
are separately runnable without Windows or binary inputs. Windows actual
derivation and packing still pending. The owner review gate before publication
remains mandatory.
