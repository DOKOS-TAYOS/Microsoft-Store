# r174 isolated Common Controls provider observation

This diagnostic is intentionally separate from the released/transit TransTools
application. It consumes **only the pinned text scope derived from r168**. The
optional `derive_historical_scope()` offline function replays the archived graph
and inventory, validates their SHA-256 values and the original ZIP's size,
identity and CRCs, and reproduces the exact 1,529-byte scope. It is not necessary
to download that ZIP in the Windows run. The scope records three historical
normal-import consumers and precisely five distinct `comctl32.dll` import
symbols, not all imports or the current frozen app:

| Consumer (historical relative path) | Required symbols |
| --- | --- |
| `TransTools.exe` | `#380` |
| `_internal/matplotlib/backends/_tkagg.cp312-win_amd64.pyd` | `#410`, `#412`, `#413` |
| `_internal/tk86t.dll` | `InitCommonControlsEx` |

## Run separately in a native AMD64 Windows 26100 hosted environment

Use the reviewed Python interpreter with a clean environment and an existing,
controlled output directory. Commands below are separate processes, never two
context modes in a single process:

```powershell
python -B -m unittest discover -s "$dir" -p test_common_controls_probe.py -v
python -I -B "$dir/common_controls_probe.py" --mode default --report "$out/common-controls-default.json"
python -I -B "$dir/common_controls_probe.py" --mode v6 --manifest "$dir/common-controls-v6.manifest" --report "$out/common-controls-v6.json"
```

The `default` mode **observes** ordinary process startup with no synthetic
activation. Python's own embedded executable/runtime manifests may request
Common Controls v6, so do not equate this mode with legacy version 5 or force
that conclusion. Each report passively parses the System32 file's exports
independently, even when the actual loader selects a WinSxS assembly. The `v6`
mode pins the manifest bytes, creates and activates one's own bounded Common
Controls 6.0 context, and verifies the returned context handle and selected
assembly identity for this calling thread. `FindActCtxSectionStringW` DLL
redirection data plus the assembly roster information returned by `QueryActCtxW`
whitelist the exact anticipated path *before* one `LoadLibraryExW` request for
literal `comctl32.dll` with `LOAD_LIBRARY_SEARCH_SYSTEM32`. A mismatch between
predicted and actual `GetModuleFileNameW` provider path fails closed. No PATH,
current-directory or application-relative DLL selection is permitted. If the
host is not the reviewed native AMD64 Windows 10.0.26100 generation, the probe
fails closed. No external files are written; the only diagnostic output is a
new report in the supplied directory (existing reports are refused).

The selected OS file must be AMD64 PE32+ DLL. The bounded PE parser checks each
ordinal against the actual EAT base, range and **nonzero slot**, checks named
exports against their ordinal indices, and distinguishes direct executable RVA
from export forwarders. Sparse/absent ordinals are reported without asking
`GetProcAddress` (a non-null address alone is not adequate for gaps). Direct
exports must match the loaded module base plus file EAT RVA and the module
identified from the returned pointer. A forwarder is permitted only after its
whole finite target chain is checked in already-loaded, path/architecture-
validated OS modules, never by manually loading a new target. The address and
its owner are checked after lookup. Unresolved target/API-set aliases/cycles or
untrusted paths fail closed; no returned export pointers are invoked. The
loader itself can run OS module initialization. The report retains relative OS
provider paths, file hashes, lengths, architecture, export metadata, assembly
identity, build/revision and Boolean checks; no absolute host paths or addresses.

Default mode can be an observation success even if it observes missing slots.
Explicit v6 mode requires `success`, `observation_complete` and
`all_five_present_and_resolved`. A successful result is scoped only to this
host, the independent synthetic context and the exact historical five pairs.
In particular, matching default and explicit-v6 results do not prove a change
of provider. Neither mode validates an embedded TransTools manifest, an actual
frozen or installed application's activation/loading, real GUI functionality,
minimum Windows 19041, or release acceptance. No app/runtime/lock/MSIX change,
application startup, external DLL invocation or system DLL copies are intended.
The static scope and synthetic manifest both require exact LF bytes; retain the
local `.gitattributes` when moving the files.

Official Windows API documentation:

- [Visual styles / activation manifests](https://learn.microsoft.com/en-us/windows/win32/controls/cookbook-overview)
- [CreateActCtxW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createactctxw), [ActivateActCtx](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-activateactctx)
- [FindActCtxSectionStringW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-findactctxsectionstringw), [QueryActCtxW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-queryactctxw)
- [LoadLibraryExW](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-loadlibraryexw), [GetProcAddress](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-getprocaddress)
- [PE format and export directory](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)
