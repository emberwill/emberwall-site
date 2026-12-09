"""Create a separate final-rescue path; preserve all H/G code and evidence."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,re
R=Path(__file__).resolve().parent
E=R/'records/phase-b2/sol-final-rescue-20261207';E.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f:f.write(json.dumps(v,indent=2)+'\n')
H=R/'records/phase-b2/sol-fault-20261207'
A=R.parent/'protocol/PROTOCOL-AMENDMENT-J-2026-12-07.md'
S=sha(A)
parent=R/'records/phase-b2/protected-before-20261207-h.json'
baseline=deepcopy(json.loads(parent.read_text()))
baseline[str(R.parent/'protocol')][A.name]=S
B=R/'records/phase-b2/protected-before-20261207-j.json';put(B,baseline)
put(E/'adoption.json',{'principal':'Will','authority':'User agreed with quoted final-rescue ruling: I agree-forty cents is fine. Let’s get this done','J_sha256':S,'message_timestamp':None,'reservation_usd':'0.40','single_new_authority':True,'no_third_rescue':True,'conditional_I_sha256':'32cb8e9610951119047de47edba289851d244fa0ab6375b7446b9ce29bea6f19'})
put(E/'baseline-lineage.json',{'parent_sha256':sha(parent),'new_baseline_sha256':sha(B),'sole_addition':A.name,'J_sha256':S})
for n in ['spend-plan.proposed.json']:
    put(E/n,json.loads((H/n).read_text()))
put(E/'fallback-precommitment.json',{'blocked_or_no_pass':'I conditionally adopted; no human-only rollover','pass':'I withdrawn','no_third_rescue':True})
price=json.loads((H/'public-eligibility.json').read_text())
price.update(kind='J_CURRENT_PUBLISHED_TARIFF',checked_date='2026-12-07',frozen_reference_maximum_usd='0.40',frozen_maximum_bounds_applicable_charges=True,decision='0.327680 <= 0.40; no request/cache/setting change',method='Official model page and caching guide opened and relevant passages inspected with web tool before J access.')
put(E/'public-eligibility.json',price)
source=(R/'pubharness/qualification_h.py').read_text(encoding='utf-8')
source=source.replace('sol-fault-20261207','sol-final-rescue-20261207').replace('will-annotator-h-sol-pilot-20261207','will-annotator-j-sol-pilot-20261207').replace('PROTOCOL-AMENDMENT-H-2026-12-07.md',A.name).replace("SHA256 = '2b4bebb6eb59d86bf1e7831f6e83f33e55cb0043b0a5fa0a7fe76b1326263bf4'",f"SHA256 = '{S}'").replace('openai-sol61-H-01','openai-sol61-J-01').replace('0.294912','0.40').replace("'H:","'J:")
source=source.replace("'H_","'J_").replace("'H_sha256'","'J_sha256'").replace('maximum_total_Sol_generation_posts_G_plus_H','maximum_total_Sol_generation_posts_G_plus_H_plus_J')
start=source.index('def authority():');end=source.index('\ndef freeze(',start)
authority='''def protected():
    parent = ROOT/'records/phase-b2/protected-before-20261207-h.json'
    baseline = ROOT/'records/phase-b2/protected-before-20261207-j.json'
    lineage = read_json(EVIDENCE/'baseline-lineage.json')
    expected = deepcopy(read_json(parent))
    expected[str(ROOT.parent/'protocol')][AMENDMENT.name] = SHA256
    if (file_hash(AMENDMENT) != SHA256 or file_hash(parent) != lineage['parent_sha256']
            or file_hash(baseline) != lineage['new_baseline_sha256'] or read_json(baseline) != expected):
        raise Hold('J permits only its exact adopted amendment addition to H')
    for name, value in expected.items():
        path=Path(name)
        actual=({p.relative_to(path).as_posix():file_hash(p) for p in sorted(path.rglob('*')) if p.is_file()}
                if isinstance(value,dict) else file_hash(path))
        if actual != value: raise Hold('Protected set changed outside J sole addition')
    return {'protected_unchanged':True,'protected_sets':len(expected),'baseline_sha256':file_hash(baseline)}

def authority():
    from . import qualification_h as old
    result=old.authority()
    outcome=read_json(old.WORKSPACE/'outcomes/openai-sol61.json')
    if outcome['generation_submissions'] != 0 or outcome.get('model_judgment') is not None:
        raise Hold('J only rescues the historical zero-generation H tariff fault')
    if file_hash(AMENDMENT) != SHA256 or read_json(EVIDENCE/'adoption.json')['J_sha256'] != SHA256:
        raise Hold('Exact adopted J required')
    proposal=ROOT/'records/phase-b2/audit-removal-20261207/PROTOCOL-AMENDMENT-I-2026-12-07.proposed.md'
    if file_hash(proposal) != '32cb8e9610951119047de47edba289851d244fa0ab6375b7446b9ce29bea6f19':
        raise Hold('Conditional I proposal changed')
    if (old.WORKSPACE/'attempts/openai-sol61.json').exists():raise Hold('Prior H submission exists')
    return result

'''
source=source[:start]+authority+source[end:]
start=source.index('def verified():');end=source.index('\ndef persisted_credential',start)
source=source[:start]+'''def verified():
    result=read_json(EVIDENCE/'verification.json')
    manifest=read_json(EVIDENCE/'implementation-manifest.json')
    if not result['successful'] or manifest['verification_sha256'] != file_hash(EVIDENCE/'verification.json'):
        raise Hold('Successful J offline verification required')
    for path,expected in manifest['files'].items():
        if file_hash(ROOT/path) != expected:raise Hold('Verified implementation changed')
    protected()

'''+source[end:]
# Old immutable budget prefix and FX carry-forward are reused. J alone reserves
# 0.40; H and G Sol reservations, if any, block access.
source=source.replace("if any(r['action_id'] in (action, 'G:'+CID)","if any(r['action_id'] in (action, 'H:'+CID, 'G:'+CID)")
start=source.index('def branch(outcome):');end=source.index('\ndef report(',start)
source=source[:start]+'''def branch(outcome):
    passed=outcome.get('passed') is True
    return {'action':'retain-audit-propose-Sol' if passed else 'adopt-I-remove-source-audit',
        'selected_candidate':CID if passed else None,
        'I_status':'withdrawn' if passed else 'adopted-by-J-condition',
        'reason':'pass' if passed else ('feasibility-precondition-fault' if outcome['generation_submissions']==0 else 'Sol-did-not-qualify'),
        'human_only_rollover':False,'no_third_rescue':True,'grant_activation_authorized':False,
        'slipped_error_measures_if_removal_adopted':'untested'}

'''+source[end:]
source=source.replace('Adopted H:', 'Adopted J final rescue:')
(R/'pubharness/qualification_j.py').write_text(source,encoding='utf-8')
cli=(R/'h_qualification.py').read_text().replace('qualification_h as h','qualification_j as h').replace("H's one fixed", "J's final fixed")
(R/'j_qualification.py').write_text(cli,encoding='utf-8')
print(json.dumps({'J_sha256':S,'baseline_sha256':sha(B),'generation_calls':0,'I_status':'proposed'}))
