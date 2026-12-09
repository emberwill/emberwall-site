"""G qualification only: metadata, freeze, one-use runs, guarded inspection, reporting."""
import argparse
import ctypes
import json
from pathlib import Path
from pubharness.core import ROOT, Hold, file_hash, read_json, stamp, write_json
from pubharness import annotation_g as contract
from pubharness import qualification_g as qualification


def non_elevated():
    if ctypes.windll.shell32.IsUserAnAdmin():
        raise Hold('G qualification requires non-elevated PowerShell')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',default=str(qualification.WORKSPACE))
    p.add_argument('--operator',required=True,choices=['Will'])
    p.add_argument('--allow-live',action='store_true')
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('preflight');s.add_argument('--confirmations',required=True)
    sub.add_parser('metadata')
    sub.add_parser('freeze')
    s=sub.add_parser('run');s.add_argument('--candidate',required=True)
    s=sub.add_parser('inspect');s.add_argument('--candidate',required=True)
    s=sub.add_parser('report');s.add_argument('--semantic-reviews',required=True)
    args=p.parse_args();non_elevated();directory=Path(args.directory).resolve()
    if directory!=qualification.WORKSPACE.resolve():
        raise Hold('G has one registered workspace; no alternate-directory attempt slots')
    candidates,_=contract.frozen()
    if args.command=='metadata':
        if not args.allow_live:raise Hold('Metadata requires explicit live flag')
        if (directory/'batch-plan.json').exists():raise Hold('No metadata adaptation after batch freezing')
        values=[qualification.metadata_readiness(c) for c in candidates]
        write_json(directory/'metadata-readiness.json',values,exclusive=True)
        return {'metadata':values,'candidate_input_submissions':0,'generation_submissions':0}
    if args.command=='preflight':
        if not args.allow_live:raise Hold('Metadata requires explicit live flag')
        directory.mkdir(parents=True,exist_ok=True)
        if (directory/'preflights.json').exists() or (directory/'batch-plan.json').exists():
            raise Hold('Preflights already frozen; no post-result recovery')
        confirmations=read_json(args.confirmations)
        metadata=read_json(directory/'metadata-readiness.json') if (directory/'metadata-readiness.json').exists() else None
        values=[qualification.preflight(c,confirmations,metadata=metadata[i] if metadata else None) for i,c in enumerate(candidates)]
        write_json(directory/'preflights.json',values,exclusive=True)
        write_json(directory/'preflight-confirmations.json',confirmations,exclusive=True)
        return {'preflights':values,'generation_submissions':0}
    if args.command=='freeze':
        return qualification.freeze(directory,read_json(directory/'preflights.json'),
                                    read_json(directory/'preflight-confirmations.json'))
    if args.command=='run':
        if not args.allow_live:raise Hold('Registered generation requires explicit live flag')
        verification=read_json(contract.EVIDENCE/'verification.json')
        implemented=read_json(contract.EVIDENCE/'implementation-manifest.json')
        if (not verification['successful'] or not verification['protected']['protected_unchanged']
                or any(file_hash(ROOT/name)!=sha for name,sha in implemented['files'].items())):
            raise Hold('Successful G offline verification and unchanged implemented sources required')
        return qualification.run_one(directory,args.candidate)
    if args.command=='inspect':
        return qualification.unseal(directory,args.candidate)
    reviews=read_json(args.semantic_reviews)
    results=[];comparison=[]
    human=read_json(contract.PILOT/'scoring/pre-annotator-scoring.json')
    for candidate in candidates:
        cid=candidate['candidate_id']
        outcome=read_json(directory/'outcomes'/(cid+'.json'))
        if outcome['diagnostics'].get('structural_ok'):
            payload=qualification.unseal(directory,cid)
            labels=payload['labels']
            assessment=contract.qualify(labels,reviews.get(cid,{}))
            outcome.update(passed=assessment['passed'],qualification=assessment,
                           status='pass' if assessment['passed'] else 'fail-semantic')
            comparison.append({'candidate_id':cid,'original_human_judgments':human['elements'],
                               'candidate_labels':labels['elements'],'qualification':assessment})
        results.append(outcome)
    selection=contract.select(results)
    value={'kind':'G_PRACTICE_QUALIFICATION_NOT_FIELD_AGREEMENT','reported_at':stamp(),
           'amendment_sha256':qualification.AMENDMENT,'batch_plan_sha256':file_hash(directory/'batch-plan.json'),
           'results':results,'selection':selection,'comparison':comparison,
           'semantic_review_sha256':file_hash(args.semantic_reviews),'principal_authority':'Will',
           'production_enabled':False,'grant_r2_unchanged':True}
    write_json(directory/'qualification-report.json',value,exclusive=True)
    return {k:v for k,v in value.items() if k!='comparison'}


if __name__=='__main__':
    try:print(json.dumps(main(),ensure_ascii=False,indent=2))
    except Hold as exc:
        print(json.dumps({'status':'hold','reason':str(exc),'production_enabled':False}))
        raise SystemExit(2)
