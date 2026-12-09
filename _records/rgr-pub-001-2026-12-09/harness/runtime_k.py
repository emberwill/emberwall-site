"""K entry point. Existing provider/operator/finalization gates remain in force."""
import json,runpy,sys
from pubharness.runtime_k import activate

def main():
    profile=activate()
    if len(sys.argv)==2 and sys.argv[1]=='profile':
        print(json.dumps(profile,indent=2));return
    targets={'harness':'harness','phase-b':'phase_b'}
    if len(sys.argv)<2 or sys.argv[1] not in targets:raise SystemExit('Use runtime_k.py profile | harness <args> | phase-b <args>')
    target=targets[sys.argv[1]];sys.argv=[target+'.py',*sys.argv[2:]]
    runpy.run_module(target,run_name='__main__')

if __name__=='__main__':main()
