"""Verify the adopted I profile while preserving prior J/H/G implementation bytes."""
import json
from pubharness.core import ROOT,read_json,write_json,file_hash
from pubharness import audit_scope_i as i
from g_qualification import non_elevated
import verify_phase_b2 as verifier

def main():
    non_elevated()
    manifest=read_json(ROOT/'records/phase-b2/sol-final-rescue-20261207/implementation-manifest.json')
    for name,sha in manifest['files'].items():
        if file_hash(ROOT/name)!=sha:raise RuntimeError('Verified J/H file changed: '+name)
    verifier.RUN_RECORDS=i.EVIDENCE
    verifier.PROTECTED_AFTER=i.EVIDENCE/'protected-after.json'
    def protected():
        result=i.protected();write_json(verifier.PROTECTED_AFTER,result);return result
    verifier.protected=protected
    result=verifier.run()
    write_json(i.EVIDENCE/'implementation-manifest.json',{'verification_sha256':file_hash(i.EVIDENCE/'verification.json'),'files':{n:file_hash(ROOT/n) for n in ['pubharness/audit_scope_i.py','tests/test_audit_scope_i.py','verify_i.py']},'prior_J_manifest_sha256':file_hash(ROOT/'records/phase-b2/sol-final-rescue-20261207/implementation-manifest.json')})
    return result
if __name__=='__main__':print(json.dumps(main(),indent=2))
