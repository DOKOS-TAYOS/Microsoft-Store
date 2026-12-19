# Additional CPython 3.12.10 Windows runtime notices

Verbatim upstream license files for the official Windows x64 CPython 3.12.10 build and its dependencies. The release build must preserve these texts alongside the Python and Tcl/Tk notices. Source selection is documented in [CPython PCbuild/get_externals.bat](https://github.com/python/cpython/blob/v3.12.10/PCbuild/get_externals.bat); Expat is compiled directly from the [bundled sources](https://github.com/python/cpython/blob/v3.12.10/PCbuild/pyexpat.vcxproj).

- OpenSSL: [official CPython binary dependencies, openssl-bin-3.0.16.2, amd64/LICENSE.txt](https://github.com/python/cpython-bin-deps/blob/openssl-bin-3.0.16.2/amd64/LICENSE.txt), Git blob 3e705150955c622ca1e9d2c71a9c3dfe2c830fcb.
- Expat: [CPython v3.12.10, Modules/expat/COPYING](https://github.com/python/cpython/blob/v3.12.10/Modules/expat/COPYING), Git blob ce9e5939291e45f9633f540efc6ae58a26c041ef.
- zlib: [CPython source dependencies, zlib-1.3.1/LICENSE](https://github.com/python/cpython-source-deps/blob/zlib-1.3.1/LICENSE), Git blob ab8ee6f71428c3e4646b12b64ad387cde33462e5. r153 verified that the CPython 3.12.10 x64 installed DLL and r152 frozen zlib1.dll are raw-byte identical, and that their normalized PE payload matches both pinned CPython zlib binary/source dependency references. The retained notice therefore applies to the r152 DLL. Preserve the notice and do not misrepresent zlib origin; recheck a future binary if its raw identity changes.

These files supplement, not replace, other bundled license and copyright notices. A different CPython runtime requires reviewing and updating the applicable runtime notices.
