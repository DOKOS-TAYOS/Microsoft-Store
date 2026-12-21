"""Compare original and CRT-only candidate synthetic reports, preserving all prior acceptance."""
import argparse
import json
from pathlib import Path

from crt_runtime_probe import validate_candidate_modules


def compare(base: dict, candidate: dict) -> dict:
    a,b=base['crt_probe'],candidate['crt_probe']
    if a['mode']!='baseline' or b['mode']!='candidate' or a['numeric']!=b['numeric']:
        raise ValueError('Focused numerical or mode mismatch')
    ignored={'portaudio_path','crt_probe'}
    if {k:v for k,v in base.items() if k not in ignored}!={k:v for k,v in candidate.items() if k not in ignored}:
        raise ValueError('Prior frozen diagnostic result changed')
    if base['microphone_opened'] or candidate['microphone_opened'] or base['installed_app'] or candidate['installed_app']:
        raise ValueError('Unexpected scope')
    validate_candidate_modules(b['loaded_runtime_modules'])
    return {'passed':True,'prior_probe_fields_exact_except_stage_path':True,'focused_numeric_exact':True,'baseline_loaded_runtime':a['loaded_runtime_modules'],'candidate_loaded_runtime':b['loaded_runtime_modules'],'numeric':b['numeric'],'scope':'Synthetic frozen probe only, no true app entry launch, microphone, minimum-OS or installed acceptance.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for a in ('baseline','candidate','output'):p.add_argument(a,type=Path)
    args=p.parse_args();result=compare(json.loads(args.baseline.read_text('utf-8')),json.loads(args.candidate.read_text('utf-8')))
    with args.output.open('x',encoding='utf-8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')


if __name__=='__main__':main()
