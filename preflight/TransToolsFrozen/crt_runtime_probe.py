"""Synthetic focused numerical and CRT module-path probe, only for frozen diagnostic."""
from __future__ import annotations

import ctypes
from ctypes import wintypes as w
import hashlib
import importlib
from pathlib import Path
import sys

EXPECTED = {
    'msvcp140.dll':'59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685',
    'vcomp140.dll':'294397f642d824a97de354aa625f993a97f34d729eca1bde56d5a897ae574888',
    'vcruntime140.dll':'eb1ee979bf02324712346e5bdbfc59c785388bc50d18cc2688aae4b0734915a0',
    'vcruntime140_1.dll':'a14b4a42a2c6df04d6d53a8340816023d953406f7f3d94996c7cab30c414ff63',
}
ALIASES = ('msvcp140-8f141b4454fa78db34bc1f28c571b4da.dll','msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll')
TARGETS = set(EXPECTED)|set(ALIASES)|{'ucrtbase.dll','tbb12.dll'}
PAYLOAD_UCRT='2e5fb14b7bf8540278f3614a12f0226e56a7cc9e64b81cbd976c6fcf2f71cbfb'

def api_set(name: str) -> bool:
    return name.startswith(('api-ms-win-','ext-ms-win-')) and name.endswith('.dll')


def require(ok: bool, message: str) -> None:
    if not ok: raise RuntimeError(message)


def path_record(path: Path, root: Path, system: Path) -> dict:
    p=path.resolve();name=p.name.lower()
    if p.is_relative_to(root):location='payload';relative=p.relative_to(root).as_posix()
    elif p.parent==system:location='System32';relative=p.name
    else:location='external';relative=p.name
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'name':name,'location':location,'path':relative,'sha256':sha}


def loaded_modules(root: Path) -> list[dict]:
    k=ctypes.WinDLL('kernel32.dll',winmode=0x800,use_last_error=True)
    k.GetCurrentProcess.argtypes=[];k.GetCurrentProcess.restype=w.HANDLE
    k.K32EnumProcessModules.argtypes=[w.HANDLE,ctypes.POINTER(w.HMODULE),w.DWORD,ctypes.POINTER(w.DWORD)];k.K32EnumProcessModules.restype=w.BOOL
    k.GetModuleFileNameW.argtypes=[w.HMODULE,w.LPWSTR,w.DWORD];k.GetModuleFileNameW.restype=w.DWORD
    k.GetSystemDirectoryW.argtypes=[w.LPWSTR,w.UINT];k.GetSystemDirectoryW.restype=w.UINT
    buf=ctypes.create_unicode_buffer(32768);n=k.GetSystemDirectoryW(buf,len(buf));require(0<n<len(buf),'Cannot inspect system directory');system=Path(buf.value).resolve()
    count=512;needed=w.DWORD()
    for _ in range(5):
        handles=(w.HMODULE*count)();size=ctypes.sizeof(handles)
        require(bool(k.K32EnumProcessModules(k.GetCurrentProcess(),handles,size,ctypes.byref(needed))),'Module enumeration failed')
        if needed.value<=size:break
        count=needed.value//ctypes.sizeof(w.HMODULE)+64
    else:raise RuntimeError('Module enumeration did not stabilize')
    require(needed.value%ctypes.sizeof(w.HMODULE)==0,'Unexpected module array size')
    rows=[]
    for handle in handles[:needed.value//ctypes.sizeof(w.HMODULE)]:
        n=k.GetModuleFileNameW(handle,buf,len(buf));require(0<n<len(buf),'Module location unavailable');path=Path(buf.value)
        if path.name.lower() in TARGETS or api_set(path.name.lower()):rows.append(path_record(path,root,system))
    return sorted(rows,key=lambda x:(x['name'],x['location'],x['path'].lower()))


def validate_candidate_modules(rows: list[dict]) -> None:
    require(not any(x['name'] in ALIASES or x['name']=='tbb12.dll' for x in rows),'Unexpected loaded alias/TBB')
    for name,digest in EXPECTED.items():
        matches=[x for x in rows if x['name']==name];require(bool(matches),f'Missing loaded candidate runtime: {name}')
        expected_paths={f'_internal/{name}'}
        if name in ('msvcp140.dll','vcomp140.dll'):expected_paths.add(f'_internal/sklearn/.libs/{name}')
        for x in matches:
            require(x['location']=='payload' and x['path'].lower() in expected_paths and x['sha256']==digest,f'Unexpected loaded candidate path or bytes: {name}: {x["location"]}/{x["path"]}')

def ucrt_rows(rows: list[dict]) -> list[tuple]:
    return sorted((x['location'],x['path'].lower(),x['sha256']) for x in rows if x['name']=='ucrtbase.dll')


def api_rows(rows: list[dict]) -> list[tuple]:
    return sorted((x['name'],x['location'],x['path'].lower(),x['sha256']) for x in rows if api_set(x['name']))


def validate_ucrt_transition(before: list[dict], after: list[dict], *, pruned: bool) -> None:
    old,new=ucrt_rows(before),ucrt_rows(after)
    system=[r for r in old if r[0]=='System32' and r[1]=='ucrtbase.dll']
    local=('payload','_internal/ucrtbase.dll',PAYLOAD_UCRT)
    require(len(system)==1 and old==sorted(system+[local]),'Unexpected baseline UCRT identities; review host/bytes')
    if pruned:
        require(new==system,'UCRT-pruned stage must load only the exact current System32 UCRT')
        require(all(r[1]=='System32' for r in api_rows(after)),'Non-System32 API-set module in pruned stage')
    else:
        require(new==old and api_rows(after)==api_rows(before),'VC145-only stage changed UCRT/API-set module identity')



def run(mode: str) -> dict:
    require(mode in ('baseline','candidate','ucrt-pruned') and bool(getattr(sys,'frozen',False)),'Scope is frozen synthetic diagnostic only')
    # Use already collected modules, not additional hidden imports. Their existence is part
    # of the pinned r152 archive. No parallel Numba backend, network, audio device or GUI.
    np=importlib.import_module('numpy');fft=importlib.import_module('numpy.fft')
    scipy=importlib.import_module('scipy.linalg');pd=importlib.import_module('pandas')
    metrics=importlib.import_module('sklearn.metrics.pairwise');llvm=importlib.import_module('llvmlite.binding');soxr=importlib.import_module('soxr')
    a=np.array([[2.,0.],[0.,4.]])
    b=np.array([4.,12.]);sol=scipy.solve(a,b);require(np.array_equal(sol,[2.,3.]),'SciPy solution mismatch')
    dot=a@b;require(np.array_equal(dot,[8.,48.]),'NumPy matrix mismatch')
    fourier=fft.fft(np.array([1.,0.,0.,0.]));require(np.array_equal(fourier,[1.,1.,1.,1.]),'NumPy FFT mismatch')
    rolling=pd.Series([1.,2.,3.,4.]).rolling(2).sum().iloc[1:].to_numpy();require(np.array_equal(rolling,[3.,5.,7.]),'Pandas rolling mismatch')
    distances=metrics.euclidean_distances(np.array([[0.,0.],[3.,4.]]));require(np.array_equal(distances,[[0.,5.],[5.,0.]]),'scikit-learn distances mismatch')
    signal=np.sin(np.arange(1024,dtype=np.float64)*0.07).astype(np.float32);resampled=soxr.resample(signal,32000,16000,quality='HQ')
    require(resampled.shape==(512,) and np.all(np.isfinite(resampled)),'SoXR synthetic output mismatch')
    root=Path(sys.executable).resolve().parent;rows=loaded_modules(root)
    return {'mode':mode,'host_windows_version':list(sys.getwindowsversion()[:3]),'numeric':{'numpy_dot':dot.tolist(),'numpy_fft_real':fourier.real.tolist(),'scipy_solve':sol.tolist(),'pandas_rolling':rolling.tolist(),'sklearn_distances':distances.tolist(),'llvm_version':list(llvm.llvm_version_info),'soxr_shape':list(resampled.shape),'soxr_dtype':str(resampled.dtype),'soxr_sha256':hashlib.sha256(resampled.tobytes()).hexdigest()},'loaded_runtime_modules':rows,'real_microphone_opened':False}
