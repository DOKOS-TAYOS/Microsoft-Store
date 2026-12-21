#!/usr/bin/env bash
# One isolated x64 LP64 build from the verified r155 candidate recipe.
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin
export LC_ALL=C
export MSYSTEM=UCRT64
unset CC CXX FC F77 F90 AR AS LD RANLIB CFLAGS CXXFLAGS FFLAGS FCFLAGS CPPFLAGS LDFLAGS MAKEFLAGS MAKELEVEL MFLAGS
source_dir=$(cygpath -u "$TT_OPENBLAS_SOURCE")
evidence_dir=$(cygpath -u "$TT_OPENBLAS_EVIDENCE")
cd "$source_dir"
test "$(command -v gcc)" = /ucrt64/bin/gcc
test "$(command -v gfortran)" = /ucrt64/bin/gfortran
test "$(gcc -dumpfullversion)" = 10.3.0
test "$(gfortran -dumpfullversion)" = 10.3.0
test "$(gcc -dumpmachine)" = x86_64-w64-mingw32
test "$(gfortran -dumpmachine)" = x86_64-w64-mingw32
{
    echo 'Historical toolchain diagnostics (not original publisher job):'
    gcc -v
    gfortran -v
    ld --version
    make --version
    ar --version
    objdump --version
    ucrt=$(cygpath -am /ucrt64)
    for name in libgfortran.a libgcc.a libgcc_eh.a libquadmath.a libwinpthread.a; do
        raw=$(gcc -print-file-name="$name")
        if test "$raw" = "$name" && test "$name" = libgcc_eh.a; then
            echo "Optional archive not found: $name"
            continue
        fi
        p=$(cygpath -u "$raw")
        test -f "$p"
        real=$(cygpath -am "$(realpath "$p")")
        case "${real,,}" in "${ucrt,,}/"*) ;; *) echo "Unexpected runtime archive path: $p" >&2; exit 1 ;; esac
        sha256sum "$p"
    done
} > "$evidence_dir/compiler-and-archives.txt" 2>&1
# Exact r155 upstream LP64 flags except explicit four-way parallelism and
# freshly staged exact source/patch. Never run upstream network/clean/package/upload steps.
cflags='-O2 -march=x86-64 -mtune=generic -fno-asynchronous-unwind-tables'
fflags="$cflags -frecursive -ffpe-summary=invalid,zero"
ldflags='-lucrt -static -static-libgcc -Wl,--defsym,quadmath_snprintf=snprintf'
export CFLAGS='-fvisibility=protected -fno-ident'
make_args=(-j4 BINARY=64 DYNAMIC_ARCH=1 USE_THREAD=1 USE_OPENMP=0
           NUM_THREADS=24 NO_WARMUP=1 NO_AFFINITY=1 CONSISTENT_FPCSR=1
           BUILD_LAPACK_DEPRECATED=1 TARGET=PRESCOTT BUFFERSIZE=20
           "LDFLAGS=$ldflags" 'DYNAMIC_LIST=PRESCOTT NEHALEM SANDYBRIDGE HASWELL SKYLAKEX'
           "COMMON_OPT=$cflags" "FCOMMON_OPT=$fflags" MAX_STACK_ALLOC=2048
           SYMBOLPREFIX=scipy_ LIBNAMEPREFIX=scipy_ FIXED_LIBNAME=1)
{
    printf 'CFLAGS=%q\n' "$CFLAGS"
    printf 'make'
    printf ' %q' "${make_args[@]}"
    printf '\n'
} > "$evidence_dir/effective-make-command.txt"
# Record the build transcript privately through text-only artifact. The
# workflow time limit is deliberate; no download or installation occurs here.
status=0
make "${make_args[@]}" 2>&1 | tee "$evidence_dir/build-log.txt" || status=$?
if test -f exports/output.map; then
    cp exports/output.map "$evidence_dir/output.map"
fi
test "$status" -eq 0
test -s "$evidence_dir/output.map"
test -s libscipy_openblas.dll
