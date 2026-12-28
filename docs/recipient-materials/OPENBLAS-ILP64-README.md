# OpenBLAS ILP64 source and build materials — Windows x64

Source and build information for the shared DLL selected for Tensor Network Editor Store
1.2.0.0 and TransTools Store 1.0.0.0. The installed applications' own code
remains MIT. Third-party components retain the terms of their respective
source notices and licenses. 
The selected DLL has SHA-256
`e73e883d02912264233c7b4ff580df99f9b187432350c5ac1bf449768a1b47db`.
The original NumPy 2.5.5 wheel DLL is not the selected binary. The exact
OpenBLAS source and wrapper TARs are from commits
`1ad90fb122f1e5d06646c40d807c7d48f38f7d9b` and
`596ed7c42625e6a85b03cd1112b019d2e4c4b350`. Unpack them separately
in a user-owned build directory; the wrapper OpenBLAS gitlink corresponds
to the separate source archive.

The supplied patch, adapted build script, effective make command and
source-input record identify the selected build. Read them before building;
supply paths to an independently obtained eligible GCC/GFortran 10.3.0
Windows x64 UCRT toolchain and the local source/recipe trees. The archive
includes GCC source and its detached signature, the pinned MinGW source and
the complete selected Rtools GCC/CRT/headers/winpthreads recipe directories.
The latter are source/recipe references, not a claim that the historical
winpthreads package-revision number was reproduced. No compiler, SDK or
Microsoft redistributable binary is supplied. Obtain such tools separately
under their own terms.

Apply the retained source changes and configuration; use the local source
and wrapper trees to rebuild the library. You may instead change the source
and build a modified, interface-compatible DLL for your own program or
independent writable application build. Maintain the ILP64 ABI (the selected
baseline and replacement have 10,064 equal named exports and equal import
sets); test the result with synthetic numerical inputs. Historical hash
checks for the official package are identity checks, not a prohibition on
building modified versions. Do not modify a signed Store package or use a
publisher signing identity. No promise of bit-for-bit reproducibility of
a distinct compiler installation is made.

See the exact notice archive for each application and the component source
license texts. Use the version-specific material index to verify asset identities and checksums.
