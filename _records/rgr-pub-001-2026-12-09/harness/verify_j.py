"""Run the unchanged full verifier with J's strict six-set baseline and new records."""
import json
from pathlib import Path
from pubharness.core import ROOT,read_json,write_json,file_hash
from pubharness import qualification_j as j
import verify_phase_b2 as verifier
from g_qualification import non_elevated

def main():
    non_elevated()
    # Preserve every original H file listed in its verified implementation.
    old=read_json(ROOT/'records/phase-b2/sol-fault-20261207/implementation-manifest.json')
    for name,sha in old['files'].items():
        if file_hash(ROOT/name)!=sha:raise RuntimeError('Prior verified H file changed: '+name)
    verifier.RUN_RECORDS=j.EVIDENCE
    verifier.PROTECTED_AFTER=j.EVIDENCE/'protected-after.json'
    def protected():
        result=j.protected()
        write_json(verifier.PROTECTED_AFTER,result)
        return result
    verifier.protected=protected
    result=verifier.run()
    if not result['successful']:raise RuntimeError('J verification failed')
    names=list(old['files'])+['pubharness/qualification_j.py','j_qualification.py','verify_j.py','tests/test_qualification_j.py']
    write_json(j.EVIDENCE/'implementation-manifest.json',{'verification_sha256':file_hash(j.EVIDENCE/'verification.json'),'files':{n:file_hash(ROOT/n) for n in names}})
    return result
if __name__=='__main__':print(json.dumps(main(),indent=2))
