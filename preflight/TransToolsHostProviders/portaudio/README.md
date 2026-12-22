# r174 isolated PortAudio OS-provider lookup diagnostic

No production/runtime changes. The selected no-ASIO DLL is the same x64
307,712-byte SHA-256 `ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481`
member recorded in both historical r168 app and probe inventories. The source
archive is pinned to PortAudio v19.7.0 commit
`147dd722548358763a8b649b3e4b41dfffbcfbb6`. The passive derivation verifies
all exact input identities and four upstream source Git blob identities,
checks source lines/guards, confirms exact NUL-terminated strings within
the binary's .rdata section, and confirms that the three dynamic DLL names are
absent from the entire historical app/probe normal/delay import graph.

- 18 source lookup sites, 15 distinct dynamically loaded name/symbol pairs:
  8 DirectSound (7 dummy fallback, 1 also conditional DX8/half-duplex retry),
  6 AVRT (WASAPI host setup prerequisites, 3 of them also looked up by WDM-KS),
  1 KS pin (WDM-KS host API prerequisite).
- 5 additional WASAPI existing-module version-helper lookups. 3 are covered
  by r173's direct roster, not reprobed. 2 previously uncovered helpers are
  included as a separate fallback group: kernel32!IsWow64Process and
  ntdll!RtlGetVersion.
- Source branches and literal signals corroborate names. They do not prove
  binary call-site execution, preprocessor/link closure, successful fallback,
  app-global requirements or complete dynamic/transitive closure.

For a new isolated Windows native AMD64 runner matching build 10.0.26100:

```powershell
python -I portaudio_dynamic_probe.py --roster portaudio-dynamic-roster.json --report portaudio-dynamic-probe.json
```

The exact roster bytes are independently pinned in the consumer. Only three
reviewed OS DLLs are loaded by absolute verified System32 paths using
LOAD_LIBRARY_SEARCH_SYSTEM32; the two ancillary DLLs use already-loaded
module handles. The reviewed named exports are only queried via GetProcAddress;
actual loaded provider/export owner System32 paths and passive file identity
(machine, SHA-256, bytes) are recorded; no target functions are called, no
PortAudio/app PE is loaded, and no devices/audio/microphone are accessed.
No current host availability result provides Windows 19041, installation,
candidate, redistribution or actual backend-path validation. Optional
unavailability is a separately reported result, not a requirement or proof
of successful fallback; integrity errors remain fail-closed. Backend setup
prerequisite leads have a separate narrow diagnostic gate.

Portable controls (not a Windows execution):

```sh
python -m unittest -v test_portaudio_dynamic_probe
```

Optional reproducible passive derivation using the previously retained local
private r172 source/archive and r168/r173 evidence, with a new output file:

```sh
python -I derive_portaudio_dynamic_roster.py --source-archive SOURCE --dll DLL --r168-artifact R168 --r172-evidence R172 --historical-roster R173 --output NEW_ROSTER
```

Canonical roster: 16,185 bytes, SHA-256
`1443e4a34dd524e55fd4ba5547ed5e565006a06e321a21a6da6d3f30e6a2e89f`.
No source archives, DLLs or prior raw evidence ZIPs should be uploaded.
