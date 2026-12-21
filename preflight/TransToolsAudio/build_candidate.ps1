# Disposable Windows hosted-runner diagnostic, never a production or public binary.
param(
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$Work,
    [Parameter(Mandatory)][string]$Evidence
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-StrictMode -Version Latest
$Source = (Resolve-Path $Source).Path
$Work = (Resolve-Path $Work).Path
$Evidence = (Resolve-Path $Evidence).Path
$python = (Get-Command python.exe).Source
$cmake = (Get-Command cmake.exe).Source
$ctest = (Get-Command ctest.exe).Source
$sha = '9d22c2a71d06a2d23c6c2e1bf55a4b806368f25a'
$tree = 'd213b17aa36d1396a8b014fea2916536f08b7acb'
if ((git -C $Source rev-parse HEAD) -cne $sha -or
    (git -C $Source rev-parse 'HEAD^{tree}') -cne $tree) {
    throw 'Unexpected libsndfile source.'
}
if (@(git -C $Source status --porcelain --untracked-files=all).Count -ne 0) {
    throw 'Unexpected source changes.'
}
if (@(git -C $Source ls-tree -r HEAD | Where-Object { $_ -match '^160000 ' }).Count -ne 0) {
    throw 'Source closure contains unreviewed Gitlinks.'
}
$cmakeVersion = @(& $cmake --version)[0]
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
$instances = @((& $vswhere -version '[18.0,19.0)' -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -format json | Out-String | ConvertFrom-Json))
# Retain a diagnostic even if the hosted image changes before compilation.
[ordered]@{
    runner_image = $env:ImageVersion
    windows_version = [Environment]::OSVersion.Version.ToString()
    cmake = $cmakeVersion
    visual_studio_versions = @($instances | ForEach-Object { $_.installationVersion })
} | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $Evidence 'runner-selection.json')
if ($cmakeVersion -cne 'cmake version 4.5.0') {
    throw "Candidate recipe expects hosted CMake 4.5.0, got $cmakeVersion."
}
& $python -c "import sys,struct,platform; assert sys.platform=='win32' and sys.version_info[:3]==(3,12,10) and struct.calcsize('P')==8 and platform.machine().lower() in ('amd64','x86_64')"
if ($instances.Count -ne 1 -or $instances[0].installationVersion -notmatch '^18\.13\.') {
    throw 'Expected one VS 2026 18.13 instance.'
}
$vs = $instances[0]
$vsPath = $vs.installationPath
$toolVersion = (Get-Content (Join-Path $vsPath 'VC/Auxiliary/Build/Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
if ($toolVersion -notmatch '^14\.52\.\d+$') { throw "Unexpected MSVC toolset: $toolVersion" }
$toolRoot = Join-Path $vsPath "VC/Tools/MSVC/$toolVersion/bin/Hostx64/x64"
$cl = Join-Path $toolRoot 'cl.exe'
$link = Join-Path $toolRoot 'link.exe'
$dumpbin = Join-Path $toolRoot 'dumpbin.exe'
$sdk = '10.0.26100.0'
$sdkInclude = Join-Path ${env:ProgramFiles(x86)} "Windows Kits/10/Include/$sdk/um/Windows.h"
if (-not (Test-Path $sdkInclude -PathType Leaf)) { throw "Missing pinned SDK $sdk." }
# Select and record the precise installed patch before configuring either build.
$toolRows = foreach ($tool in @($python, $cmake, $ctest, $cl, $link, $dumpbin)) {
    $file = Get-Item $tool
    [ordered]@{
        name = $file.Name
        version = $file.VersionInfo.FileVersion
        sha256 = (Get-FileHash $tool -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}
$archive = Join-Path $Work 'libsndfile-source.tar'
git -C $Source archive --format=tar --output=$archive HEAD
# Compile exact archive bytes, independent of Windows checkout CRLF settings.
$Source = Join-Path $Work 'source-tree'
New-Item -ItemType Directory -Path $Source | Out-Null
& tar.exe -xf $archive -C $Source
$sourceRecord = [ordered]@{
    source_commit = $sha
    source_tree = $tree
    source_archive_sha256 = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    license_sha256 = (Get-FileHash (Join-Path $Source 'COPYING') -Algorithm SHA256).Hash.ToLowerInvariant()
    git_version = (git --version)
    runner_image = $env:ImageVersion
    windows_version = [Environment]::OSVersion.Version.ToString()
    visual_studio_instance_version = $vs.installationVersion
    toolset = $toolVersion
    sdk = $sdk
    sdk_windows_h_sha256 = (Get-FileHash $sdkInclude -Algorithm SHA256).Hash.ToLowerInvariant()
    generator = 'Visual Studio 18 2026'
    cmake = $cmakeVersion
    tools = @($toolRows)
    scope = 'hosted diagnostic; toolchain patch captured before build; no artifact redistribution'
}
$sourceRecord | ConvertTo-Json -Depth 6 | Set-Content -Encoding utf8 (Join-Path $Evidence 'source-toolchain.json')
# The checkout and archive identity remain the original upstream; change only
# its disposable extracted copy, verifying both exact content identities.
$patchEvidence = Join-Path $Evidence 'source-patch.json'
& $python (Join-Path $PSScriptRoot 'apply_source_patch.py') $Source $patchEvidence
$sourceRecord['diagnostic_source_patch'] = Get-Content $patchEvidence -Raw | ConvertFrom-Json
$sourceRecord | ConvertTo-Json -Depth 8 | Set-Content -Encoding utf8 (Join-Path $Evidence 'source-toolchain.json')
Remove-Item $archive
# Clear only this subprocess's build discovery variables; never touch runner or host config.
foreach ($name in @('CMAKE_TOOLCHAIN_FILE','CMAKE_PREFIX_PATH','CMAKE_GENERATOR','CMAKE_GENERATOR_PLATFORM',
    'CMAKE_GENERATOR_TOOLSET','CMAKE_GENERATOR_INSTANCE','VCPKG_ROOT','VCPKG_INSTALLATION_ROOT',
    'VCPKG_DEFAULT_TRIPLET','VCPKG_DEFAULT_HOST_TRIPLET','PKG_CONFIG_PATH','PKG_CONFIG_LIBDIR')) {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}
$common = @('-G','Visual Studio 18 2026','-A',"x64,version=$sdk",'-T',"v145,host=x64,version=$toolVersion",
    "-DCMAKE_GENERATOR_INSTANCE=$vsPath",'-DCMAKE_POLICY_DEFAULT_CMP0091=NEW',
    '-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL','-DCMAKE_FIND_PACKAGE_PREFER_CONFIG=OFF',
    '-DENABLE_EXTERNAL_LIBS=OFF','-DENABLE_MPEG=OFF','-DENABLE_EXPERIMENTAL=OFF',
    '-DBUILD_PROGRAMS=OFF','-DBUILD_EXAMPLES=OFF','-DBUILD_REGTEST=OFF','-DENABLE_CPACK=OFF',
    "-DPython_EXECUTABLE=$python")
foreach ($name in @('Ogg','Vorbis','FLAC','Opus','mp3lame','mpg123','Speex','SQLite3')) {
    $common += "-DCMAKE_DISABLE_FIND_PACKAGE_${name}=TRUE"
}
$audit = Join-Path $PSScriptRoot 'native_audit.py'
$static = Join-Path $Work 'static'
$shared = Join-Path $Work 'shared'
foreach ($dir in @($static,$shared)) {
    if (Test-Path $dir) { throw 'Diagnostic requires fresh CMake build trees.' }
}
# CMake's generated compiler metadata independently confirms the selected cl.exe.
function Assert-Compiler([string]$dir) {
    $compilerFiles = @(Get-ChildItem (Join-Path $dir 'CMakeFiles') -Recurse -File -Filter 'CMakeCCompiler.cmake')
    if ($compilerFiles.Count -ne 1) { throw 'Missing unique generated C compiler metadata.' }
    $compilerText = Get-Content $compilerFiles[0].FullName -Raw
    $normalized = $compilerText.Replace('\','/').ToLowerInvariant()
    if (-not $normalized.Contains($cl.Replace('\','/').ToLowerInvariant())) {
        throw 'CMake resolved an unexpected C compiler.'
    }
}
# Upstream disables its tests for shared libraries; separate static tests are not
# substitutes for exercising the actual DLL later.
& $cmake -S $Source -B $static @common '-DBUILD_SHARED_LIBS=OFF' '-DBUILD_TESTING=ON'
& $python $audit config $static static (Join-Path $Evidence 'static-config.json')
Assert-Compiler $static
& $cmake --build $static --config Release --parallel 2
& $ctest --test-dir $static -C Release --parallel 2 --timeout 120 --output-on-failure --no-tests=error --output-junit (Join-Path $Evidence 'upstream-tests.xml')
& $cmake -S $Source -B $shared @common '-DBUILD_SHARED_LIBS=ON' '-DBUILD_TESTING=OFF' '-DCMAKE_SHARED_LINKER_FLAGS=/MAP'
& $python $audit config $shared shared (Join-Path $Evidence 'shared-config.json')
Assert-Compiler $shared
& $cmake --build $shared --config Release --parallel 2 --target sndfile
$dlls = @(Get-ChildItem $shared -Recurse -File -Filter '*.dll' | Where-Object { $_.Name -match '^(lib)?sndfile(-1)?\.dll$' })
$maps = @(Get-ChildItem $shared -Recurse -File -Filter '*.map' | Where-Object { $_.BaseName -match '^(lib)?sndfile(-1)?$' })
if ($dlls.Count -ne 1 -or $maps.Count -ne 1) { throw 'Expected exactly one shared DLL and its MSVC link map.' }
$map = $maps[0].FullName
& $python $audit map $map (Join-Path $Evidence 'link-map-review.json')
# Preserve the actual text map, stripping runner-specific workspace prefixes.
$mapText = Get-Content $map -Raw
foreach ($prefix in @($Source,$Work,$vsPath)) {
    $mapText = $mapText.Replace($prefix, '<diagnostic-path>').Replace($prefix.Replace('\','/'), '<diagnostic-path>')
}
$mapText | Set-Content -Encoding utf8 (Join-Path $Evidence 'libsndfile-link-map.txt')
$candidate = Join-Path $Work 'candidate-libsndfile_x64.dll'
Copy-Item $dlls[0].FullName -Destination $candidate
[ordered]@{
    bytes = (Get-Item $candidate).Length
    sha256 = (Get-FileHash $candidate -Algorithm SHA256).Hash.ToLowerInvariant()
    original_build_name = $dlls[0].Name
    source_commit = $sha
    source_license_sha256 = $sourceRecord.license_sha256
    source_patch_sha256_lf = $sourceRecord.diagnostic_source_patch.patch_sha256_lf
    patched_source_sha256_lf = $sourceRecord.diagnostic_source_patch.patched_sha256_lf
} | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $Evidence 'candidate-identity.json')
