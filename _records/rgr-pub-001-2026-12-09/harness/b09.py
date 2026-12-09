"""Offline B09 profile and C34 qualification only; never launches production."""
import argparse,json
from pathlib import Path
from pubharness.bindings_b09 import activate_schema_view

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('profile');c=sub.add_parser('c34');c.add_argument('--grant',required=True);c.add_argument('--request',required=True);c.add_argument('--output')
    args=p.parse_args();profile=activate_schema_view()
    if args.command=='profile':print(json.dumps(profile,indent=2));return
    from pubharness.checks import evaluate
    grant=json.loads(Path(args.grant).read_text(encoding='utf-8'));request=json.loads(Path(args.request).read_text(encoding='utf-8'))
    result={'kind':'OFFLINE_UNRATIFIED_B09_C34','profile':profile,
      'receipt':evaluate('C34',{'grant':grant,'request':request}),'production_enabled':False}
    if args.output:
        from pubharness.core import write_json
        write_json(Path(args.output),result,exclusive=True)
    print(json.dumps({'kind':result['kind'],'status':result['receipt']['status'],
      'issues':result['receipt']['observed'].get('issues'),'schema_view':profile['schema_view'],
      'production_enabled':False},indent=2))

if __name__=='__main__':main()
