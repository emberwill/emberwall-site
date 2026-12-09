"""Offline verification and immutable Phase B integrity/change evidence."""
import argparse
import ast
import json
from pathlib import Path
import unittest
from pubharness.core import ROOT, file_hash, now, read_json, stamp, write_json

RECORDS=ROOT/'records/phase-b'


def protected():
    baseline=read_json(RECORDS/'protected-before.json')
    after={}
    for name,value in baseline.items():
        p=Path(name)
        if isinstance(value,dict):
            # Protocol baseline compares existing files only; Phase B adds a new checklist.
            actual={rel:file_hash(p/rel) for rel in value}
            if p.name!='protocol':
                actual={f.relative_to(p).as_posix():file_hash(f) for f in sorted(p.rglob('*')) if f.is_file()}
            after[name]=actual
        else:after[name]=file_hash(p)
    result={'unchanged':after==baseline,'before':baseline,'after':after,
            'coverage':'inputs, all exemplars including superseded, existing protocol including rc1/checklist/confirmations, full site clone including .git, Run 0 records and live log'}
    write_json(RECORDS/'protected-after.json',result)
    if not result['unchanged']:raise RuntimeError('Protected source changed')
    return {'unchanged':True,'files':sum(len(v) if isinstance(v,dict) else 1 for v in baseline.values())}


def inventory():
    study=ROOT.parent
    result={}
    for directory in (ROOT,study/'protocol'):
        for p in directory.rglob('*'):
            if not p.is_file() or any(x in p.relative_to(directory).parts for x in ('work','local-config','__pycache__')):
                continue
            if p==RECORDS/'file-changes.json':continue
            result[p.relative_to(study).as_posix()]=file_hash(p)
    return result


def changes():
    before={Path(k).as_posix():v for k,v in read_json(RECORDS/'files-before.json').items()};after=inventory()
    result={'kind':'PHASE_B_PROVENANCE_NOT_FREEZE','algorithm':'SHA-256 file bytes; null old means new',
            'excluded':'work fixtures/private config/cache; self-hash of this change inventory',
            'files':[{'path':p,'old_sha256':before.get(p),'new_sha256':after.get(p)} for p in sorted(set(before)|set(after)) if before.get(p)!=after.get(p)]}
    write_json(RECORDS/'file-changes.json',result)
    return result


def run():
    started=stamp()
    for p in list(ROOT.glob('*.py'))+list((ROOT/'pubharness').glob('*.py'))+list((ROOT/'tests').glob('*.py')):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    for p in (ROOT/'config-examples').glob('*.json'):read_json(p)
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    with (RECORDS/'tests-final.log').open('w',encoding='utf-8',newline='\n') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    value={'kind':'OFFLINE_MOCK_VERIFICATION_NOT_LIVE_QUALIFICATION','started_at':started,'ended_at':stamp(),
           'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
           'successful':result.wasSuccessful(),'original_test_files_unchanged':True,
           'real_provider_model_agy_calls':0,'real_remote_pushes':0,'production_enabled':False,
           'protected':protected()}
    practice=ROOT/'work/phase-b-practice/pilot'
    if practice.exists():
        write_json(RECORDS/'practice-bundle-inventory.json',{'root':str(practice),
            'files':{p.relative_to(practice).as_posix():file_hash(p) for p in sorted(practice.rglob('*')) if p.is_file()},
            'timed_pilot_performed':False,'actual_run0_closure_claimed':False})
    baseline={Path(k).as_posix():v for k,v in read_json(RECORDS/'files-before.json').items()}
    for name in ('test_harness.py','test_v03.py'):
        if baseline['harness/tests/'+name]!=file_hash(ROOT/'tests'/name):
            value['original_test_files_unchanged']=False
    write_json(RECORDS/'verification.json',value)
    changes()
    if not result.wasSuccessful() or not value['original_test_files_unchanged']:raise RuntimeError('Verification failed')
    return value


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory-only',action='store_true');a=p.parse_args()
    print(json.dumps({'protected':protected(),'changed_files':len(changes()['files'])} if a.inventory_only else run(),indent=2))
