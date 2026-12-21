"""Separate process synthetic LP64 native ABI probe; no wheel install."""
from __future__ import annotations
import argparse
import ctypes as C
import ctypes.wintypes as W
from pathlib import Path
import os
import struct
import sys
import json
from prepare import file_sha, require, write_json


def run(dll):
    require(os.name=='nt' and struct.calcsize('P')==8, 'Requires native x64 Windows Python')
    os.environ['OPENBLAS_NUM_THREADS']='1'
    os.environ['OMP_NUM_THREADS']='1'
    dll=dll.resolve()
    lib=C.CDLL(str(dll), winmode=0x1100)
    k=C.WinDLL('kernel32.dll',winmode=0x800,use_last_error=True)
    k.GetModuleFileNameW.argtypes=[W.HMODULE,W.LPWSTR,W.DWORD]
    k.GetModuleFileNameW.restype=W.DWORD
    buf=C.create_unicode_buffer(32768)
    length=k.GetModuleFileNameW(lib._handle,buf,len(buf))
    require(0<length<len(buf) and Path(buf.value).resolve()==dll, 'Loaded native DLL differs from requested path')
    config=lib.scipy_openblas_get_config
    config.argtypes=[];config.restype=C.c_char_p
    cfg=config().decode('ascii')
    require('USE64BITINT' not in cfg.upper() and 'OPENBLAS' in cfg.upper(), 'Unexpected LP64 config')
    I=C.c_int32;D=C.c_double;IP=C.POINTER(I);DP=C.POINTER(D)
    ptr=C.byref
    n=I(2);one=I(1);zero=I(0);alpha=D(1);beta=D(0)
    # Column-major A [[1,2],[3,4]], B [[5,6],[7,8]].
    a=(D*4)(1,3,2,4);b=(D*4)(5,7,6,8);out=(D*4)()
    gemm=lib.scipy_dgemm_;gemm.restype=None
    gemm.argtypes=[C.c_char_p,C.c_char_p,IP,IP,IP,DP,DP,IP,DP,IP,DP,DP,IP]
    gemm(b'N',b'N',ptr(n),ptr(n),ptr(n),ptr(alpha),a,ptr(n),b,ptr(n),ptr(beta),out,ptr(n))
    require(list(out)==[19,43,22,50], 'DGEMM failed')
    # Nontrivial pivot, exact binary solution [2,3].
    a2=(D*4)(0,4,2,0);rhs=(D*2)(6,8);pivot=(I*2)();info=I(-1)
    gesv=lib.scipy_dgesv_;gesv.restype=None
    gesv.argtypes=[IP,IP,DP,IP,IP,DP,IP,IP]
    gesv(ptr(n),ptr(one),a2,ptr(n),pivot,rhs,ptr(n),ptr(info))
    require(info.value==0 and list(rhs)==[2,3] and list(pivot)==[2,2], 'DGESV failed')
    x=(D*2)(1.5,-2);y=(D*2)(4,3);scale=D(2)
    axpy=lib.scipy_daxpy_;axpy.restype=None;axpy.argtypes=[IP,DP,DP,IP,DP,IP]
    axpy(ptr(n),ptr(scale),x,ptr(one),y,ptr(one))
    require(list(y)==[7,-1],'DAXPY failed')
    dot=lib.scipy_ddot_;dot.restype=D;dot.argtypes=[IP,DP,IP,DP,IP]
    value=dot(ptr(n),x,ptr(one),y,ptr(one))
    require(value==12.5,'DDOT failed')
    return {'dll_sha256':file_sha(dll),'bytes':dll.stat().st_size,'exact_requested_module_loaded':True,
            'config':cfg,'lp64_int_bytes':C.sizeof(I),'numerical':{'dgemm':list(out),'dgesv':list(rhs),
            'dgesv_pivot':list(pivot),'dgesv_info':info.value,'daxpy':list(y),'ddot':value},
            'scope':'Four direct synthetic native calls, not SciPy frozen/installed acceptance.'}


def compare(a,b):
    require(a['exact_requested_module_loaded'] and b['exact_requested_module_loaded'], 'Module identity not checked')
    require(a['lp64_int_bytes']==b['lp64_int_bytes']==4 and a['numerical']==b['numerical'], 'LP64 numerical mismatch')
    return {'passed':True,'exact_numerical_equality':True,'baseline_sha256':a['dll_sha256'],
            'candidate_sha256':b['dll_sha256'],'baseline_config':a['config'],'candidate_config':b['config'],
            'numerical':b['numerical'],'scope':b['scope']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    v=sub.add_parser('run');v.add_argument('dll',type=Path);v.add_argument('output',type=Path)
    v=sub.add_parser('compare')
    for n in ('baseline','candidate','output'):v.add_argument(n,type=Path)
    a=p.parse_args()
    if a.command=='run':res=run(a.dll)
    else:res=compare(json.loads(a.baseline.read_text('utf-8')),json.loads(a.candidate.read_text('utf-8')))
    write_json(a.output,res)


if __name__=='__main__':main()
