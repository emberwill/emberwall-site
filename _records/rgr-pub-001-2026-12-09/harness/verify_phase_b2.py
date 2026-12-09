"""Offline B2 regression, protected-byte and old/new hash evidence. No real calls."""
import argparse
import ast
import json
import os
from pathlib import Path
import unittest
from pubharness.core import ROOT, file_hash, read_json, stamp, write_json

RECORDS=ROOT/'records/phase-b2'
F_RECORDS=RECORDS/'annotation-schema-20261207'
OUTPUT_RECORDS=RECORDS/'research-time-20261207'
H_RECORDS=RECORDS/'sol-fault-20261207'
RUN_RECORDS=H_RECORDS
ALLOWED_PROTOCOL='FREEZE-CHECKLIST-v0.3-phaseB.md'
# Newest authorized baseline first; never infer authorization from disk timestamps.
BASELINE_FILES=(
    RECORDS/'protected-before-20261207-h.json',
    RECORDS/'protected-before-20261207-g.json',
    RECORDS/'protected-before-20261207-f.json',
    RECORDS/'protected-before-20261206-e.json',
    RECORDS/'protected-before-20261205-d.json',
    RECORDS/'protected-before-20261205-b6.json',
    RECORDS/'protected-before-20261205-c.json',
    RECORDS/'protected-before-20261205-b5.json',
    RECORDS/'protected-before-20261204-b4.json',
    RECORDS/'protected-before-20261204-b3.json',
    RECORDS/'protected-before-20261204-postrun0.json',
    RECORDS/'protected-before.json',
)
# Preserve the original failing protected-after.json as rebaseline evidence.
PROTECTED_AFTER=RUN_RECORDS/'protected-after.json'


def tree(directory):
    return {p.relative_to(directory).as_posix():file_hash(p) for p in sorted(directory.rglob('*')) if p.is_file()}


def protected():
    baseline=next((p for p in BASELINE_FILES if p.is_file()),None)
    if baseline is None:raise RuntimeError('No explicitly listed protected-byte baseline exists')
    before=read_json(baseline);after={};okay=True
    strict_h=baseline.name=='protected-before-20261207-h.json'
    strict_g=baseline.name=='protected-before-20261207-g.json' or strict_h
    strict_f=baseline.name=='protected-before-20261207-f.json' or strict_g
    if strict_h:
        from copy import deepcopy
        from pubharness.qualification_h import SHA256, PARENT_SHA256, BASELINE_SHA256
        parent=RECORDS/'protected-before-20261207-g.json'
        amendment=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-H-2026-12-07.md'
        lineage=read_json(H_RECORDS/'baseline-lineage.json')
        expected=deepcopy(read_json(parent))
        expected[str(ROOT.parent/'protocol')][amendment.name]=SHA256
        if (file_hash(parent)!=PARENT_SHA256 or file_hash(amendment)!=SHA256
                or file_hash(baseline)!=BASELINE_SHA256 or before!=expected
                or lineage['adoption_words']!='H adopted'
                or lineage['parent_baseline_sha256']!=PARENT_SHA256
                or lineage['new_baseline_sha256']!=BASELINE_SHA256
                or lineage['adopted_sha256']!=SHA256):
            raise RuntimeError('H baseline is not the sole adopted-amendment addition to exact G')
    if strict_g:
        from copy import deepcopy
        parent=RECORDS/'protected-before-20261207-f.json'
        amendment=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-G-2026-12-07.md'
        lineage=read_json(OUTPUT_RECORDS/'baseline-lineage.json')
        expected=deepcopy(read_json(parent))
        expected[str(ROOT.parent/'protocol')][amendment.name]=file_hash(amendment)
        if (file_hash(parent)!='b8c6bc16b8d104db38fe377bfa2e90d79cad0f959dd25eec0594079b626c31b6'
                or read_json(RECORDS/'protected-before-20261207-g.json')!=expected or lineage['adoption_words']!='G adopted'
                or lineage['new_baseline_sha256']!=file_hash(RECORDS/'protected-before-20261207-g.json')
                or lineage['adopted_sha256']!=file_hash(amendment)):
            raise RuntimeError('G baseline is not the sole adopted-amendment addition to exact F')
    if strict_f:
        from copy import deepcopy
        lineage=read_json(F_RECORDS/'baseline-lineage.json')
        parent=RECORDS/'protected-before-20261206-e.json'
        amendment=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-F-2026-12-07.md'
        expected=deepcopy(read_json(parent))
        expected[str(ROOT.parent/'protocol')][amendment.name]=file_hash(amendment)
        if (file_hash(parent)!='eb0494e3be5be6e536e61bb0b738ec4c2278933b6fbb3f6932c7909a460273b8'
                or read_json(RECORDS/'protected-before-20261207-f.json')!=expected
                or lineage['new_baseline_sha256']!=file_hash(RECORDS/'protected-before-20261207-f.json')
                or lineage['adopted_sha256']!=file_hash(amendment)):
            raise RuntimeError('F baseline is not the sole adopted-amendment addition to exact E')
    for name,value in before.items():
        p=Path(name);actual=tree(p) if isinstance(value,dict) else file_hash(p);after[name]=actual
        if p.name=='protocol' and not strict_f:
            okay &= ({k:v for k,v in value.items() if k!=ALLOWED_PROTOCOL}=={k:v for k,v in actual.items() if k!=ALLOWED_PROTOCOL})
        else:okay &= actual==value
    result={'protected_unchanged':bool(okay),'only_allowed_protocol_change':None if strict_f else ALLOWED_PROTOCOL,'before':before,'after':after,
            'baseline_file':baseline.relative_to(ROOT).as_posix(),'baseline_sha256':file_hash(baseline),
            'coverage':'all inputs/exemplars including superseded, entire protocol including unchanged checklist under F, entire site clone including .git, Run 0 records and live log'}
    write_json(PROTECTED_AFTER,result)
    if not okay:raise RuntimeError('Protected bytes changed outside the designated checklist copy')
    return {'protected_unchanged':True,'protected_sets':len(before),
            'baseline_file':result['baseline_file'],'baseline_sha256':result['baseline_sha256'],
            'protected_after_file':PROTECTED_AFTER.relative_to(ROOT).as_posix()}


def inventory():
    result={}
    for root in (ROOT,ROOT.parent/'protocol'):
        for p in root.rglob('*'):
            if not p.is_file() or any(x in p.relative_to(root).parts for x in ('work','local-config','__pycache__')):continue
            if p in (RECORDS/'file-changes.json',OUTPUT_RECORDS/'file-changes.json',RUN_RECORDS/'file-changes.json'):continue
            result[p.relative_to(ROOT.parent).as_posix()]=file_hash(p)
    return result


def changes():
    before=read_json(RECORDS/'files-before.json');after=inventory()
    records=[{'path':p,'old_sha256':before.get(p),'new_sha256':after.get(p)} for p in sorted(set(before)|set(after)) if before.get(p)!=after.get(p)]
    write_json(RUN_RECORDS/'file-changes.json',{'kind':'B2_PROVENANCE_NOT_FREEZE','algorithm':'SHA-256 bytes; null old/new means added/removed',
        'excluded':'private local-config, work artifacts/cache, this inventory self-hash','files':records})
    return len(records)


def original_checks():
    before=read_json(RECORDS/'files-before.json')
    names=['checks.py','draft_checks.py','schema.py','v03_schema.py','release.py','release_v03.py','approval.py']
    result={name:{'before':before['harness/pubharness/'+name],'after':file_hash(ROOT/'pubharness'/name)} for name in names}
    authorization=read_json(RECORDS/'step11-checks-20261204/authorized-check-sources.json')
    amendment=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-B5-2026-12-05.md'
    if authorization['adoption_words']!='B5 adopted' or authorization['amendment_sha256']!=file_hash(amendment):
        raise RuntimeError('B5 check source authorization does not match adopted amendment')
    if set(authorization['sources'])!={'checks.py','draft_checks.py'}:
        raise RuntimeError('Unexpected B5 check source exception')
    b6=read_json(RECORDS/'b6-subject-20261205/authorized-check-sources.json')
    if (b6['adoption_words']!='B6 adopted' or b6['amendment_sha256']!=file_hash(ROOT.parent/'protocol/PROTOCOL-AMENDMENT-B6-2026-12-05.md')
            or b6['parent_authorization_sha256']!=file_hash(RECORDS/'step11-checks-20261204/authorized-check-sources.json')
            or set(b6['sources'])!={'checks.py','draft_checks.py','v03_schema.py'}):
        raise RuntimeError('B6 source authorization does not bind adopted amendment and preserved B5 authority')
    for name,value in result.items():
        expected=authorization['sources'].get(name)
        parent_hash=expected['implemented_sha256'] if expected else value['before']
        if expected:
            if expected['original_sha256']!=value['before']:
                raise RuntimeError('B5 original source comparison changed: '+name)
        if name in b6['sources']:
            if b6['sources'][name]!={'original_sha256':value['before'],'parent_implemented_sha256':parent_hash,'implemented_sha256':value['after']}:
                raise RuntimeError('B6 exact authorized source bytes changed: '+name)
            value['authorization']='B6 adopted; original and B5 parent hashes retained'
            value['parent_implemented_sha256']=parent_hash
        elif value['before']!=value['after']:
            raise RuntimeError('Original checks/schema/release gates changed: '+name)
    return result


def test_methods(path):
    parsed=ast.parse(path.read_text(encoding='utf-8-sig'))
    return {cls.name+'.'+method.name:ast.dump(method,include_attributes=False) for cls in parsed.body if isinstance(cls,ast.ClassDef)
            for method in cls.body if isinstance(method,ast.FunctionDef)}


def test_changes():
    result={}
    expected={
        'test_harness.py':{'GitIsolationTests.test_real_subprocess_scrub_no_remote_no_credentials'},
        'test_phase_b.py':{'ExecutorTests.test_executor_invocation_scrubbed_pinned_and_one_way_handoff',
            'ExecutorTests.test_executor_wrong_sid_remote_or_hash_holds','ExecutorTests.test_retired_executor_constructor_and_call_cannot_run',
            'ExecutorTests.test_retired_executor_rejects_old_config_without_reading_files',
            'ModelTests.response','ModelTests.test_formation_original_request_budget_and_seal',
            'ModelTests.test_incomplete_two_attempt_cap_and_finish_reason',
            'PilotTests.test_confirmations_apply_only_adopted_email_bounds',
            'ModelTests.packet','ModelTests.test_qwen_seal_num_ctx_and_no_regeneration',
            'ModelTests.test_qwen_exact_token_measurement_and_runtime_mismatch'}}
    for name,allowed in expected.items():
        before=test_methods(RECORDS/'pre-b2-tests'/name);after=test_methods(ROOT/'tests'/name)
        changed={k for k in set(before)|set(after) if before.get(k)!=after.get(k)}
        if changed!=allowed:raise RuntimeError('Unexpected prior regression change: '+name)
        result[name]={'changed_method_ids':sorted(changed),'reason':'B2 retires local launch; B4 updates formation fixtures; B6 aligns only the profile confirmation test with adopted r2. Environment/C06 regressions retained'}
    before=read_json(RECORDS/'files-before.json')
    snapshot=RECORDS/'step11-checks-20261204/pre-implementation/tests/test_v03.py'
    if before['harness/tests/test_v03.py']!=file_hash(snapshot):raise RuntimeError('Original v0.3 test snapshot changed')
    original=test_methods(snapshot);current=test_methods(ROOT/'tests/test_v03.py')
    changed={k for k in set(original)|set(current) if original.get(k)!=current.get(k)}
    allowed={'DraftCheckTests.test_clean_case_all_checks_pass_and_versioned','DraftCheckTests.test_rubric_each_pair_and_evidence'}
    if changed!=allowed:raise RuntimeError('Unexpected B5 prior regression change')
    result['test_v03.py']={'changed_method_ids':sorted(changed),
        'reason':'B5 updates matching rule_id/leaf; B6 changes only the C28 version expectation within the already changed version test'}
    before_b6=RECORDS/'b6-subject-20261205/pre-implementation/tests/test_step11_checks.py'
    old=test_methods(before_b6);new=test_methods(ROOT/'tests/test_step11_checks.py')
    if {k for k in set(old)|set(new) if old.get(k)!=new.get(k)}!={'Step11Tests.test_only_revised_checks_receive_b5_receipt_version'}:
        raise RuntimeError('Unexpected B6 change to B5 regressions')
    result['test_step11_checks.py']={'changed_method_ids':['Step11Tests.test_only_revised_checks_receive_b5_receipt_version'],
        'reason':'Only C28 now expects B6; B5 behavior regressions preserved'}
    f_allowed={'test_phase_b.py':{'ModelTests.packet','ModelTests.test_qwen_seal_num_ctx_and_no_regeneration',
                                  'ModelTests.test_qwen_exact_token_measurement_and_runtime_mismatch'},
               'test_qwen_timeout_e.py':{'QwenETests.test_nonstop_and_malformed_results_keep_counts_and_hold'}}
    authorization=read_json(F_RECORDS/'authorized-prior-test-changes.json')
    adoption=read_json(F_RECORDS/'adoption.json')
    if (authorization['amendment_sha256']!=file_hash(ROOT.parent/'protocol/PROTOCOL-AMENDMENT-F-2026-12-07.md')
            or authorization['adoption_words']!='F adopted' or set(authorization['files'])!=set(f_allowed)):
        raise RuntimeError('F prior-test fixture authorization differs')
    for name,allowed in f_allowed.items():
        snapshot=F_RECORDS/'pre-implementation/tests'/name
        current=ROOT/'tests'/name
        old,new=test_methods(snapshot),test_methods(current)
        changed={k for k in set(old)|set(new) if old.get(k)!=new.get(k)}
        evidence=authorization['files'][name]
        if (changed!=allowed or evidence['changed_method_ids']!=sorted(allowed)
                or file_hash(snapshot)!=adoption['preimplementation_files']['tests/'+name]
                or evidence['parent_file_sha256']!=file_hash(snapshot)
                or evidence['implemented_file_sha256']!=file_hash(current)):
            raise RuntimeError('Unexpected F prior regression change: '+name)
        from pubharness.core import digest
        if evidence['methods']!={k:{'parent_ast_sha256':digest(old[k].encode()),
                                  'implemented_ast_sha256':digest(new[k].encode())} for k in allowed}:
            raise RuntimeError('F changed-method evidence differs: '+name)
    result['F_fixture_changes']=authorization['files']
    g=read_json(OUTPUT_RECORDS/'authorized-prior-test-changes.json')
    if (g['adoption_words']!='G adopted' or g['amendment_sha256']!=file_hash(ROOT.parent/'protocol/PROTOCOL-AMENDMENT-G-2026-12-07.md')
            or set(g['files'])!={'test_review_time_d.py'}):
        raise RuntimeError('G prior-test authority differs')
    prior=read_json(OUTPUT_RECORDS/'pre-implementation-manifest.json')
    for path in (OUTPUT_RECORDS/'pre-implementation/tests').glob('*.py'):
        current=ROOT/'tests'/path.name
        if path.name=='test_review_time_d.py':
            evidence=g['files'][path.name]
            old,new=test_methods(path),test_methods(current)
            changed={k for k in set(old)|set(new) if old.get(k)!=new.get(k)}
            if (changed!={'ReviewTimeDTests.test_future_pilot_template_changes_only_new_build'}
                    or evidence['parent_file_sha256']!=file_hash(path)
                    or evidence['implemented_file_sha256']!=file_hash(current)):
                raise RuntimeError('G legacy fixture changed beyond explicit profile selection')
            # Every original assertion is retained verbatim in the same method.
            def assertions(p):
                return [ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(p.read_text(encoding='utf-8-sig')))
                        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr.startswith('assert')]
            if assertions(path)!=assertions(current):raise RuntimeError('G changed a prior D assertion')
        elif file_hash(current)!=prior['tests/'+path.name]:
            raise RuntimeError('G unexpectedly changed prior test bytes: '+path.name)
    result['G_fixture_changes']=g['files']
    return result


def run():
    started=stamp()
    # Test subprocesses must not inherit partial Git config injected by a host.
    # Names only: never inspect or persist any config/credential value.
    for name in tuple(os.environ):
        if name.startswith(('GIT_CONFIG_KEY_','GIT_CONFIG_VALUE_')) or name in ('GIT_CONFIG_PARAMETERS','GIT_CONFIG_COUNT'):
            del os.environ[name]
    os.environ['GIT_CONFIG_COUNT']='0'
    os.environ['GIT_CONFIG_NOSYSTEM']='1'
    os.environ['GIT_CONFIG_GLOBAL']=os.devnull
    for p in list(ROOT.glob('*.py'))+list((ROOT/'pubharness').glob('*.py'))+list((ROOT/'tests').glob('*.py')):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    for p in (ROOT/'config-examples').glob('*.json'):read_json(p)
    if read_json(ROOT/'config-examples/gemini.json')['model']!='PENDING':raise RuntimeError('Will model choice must remain PENDING')
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    with (RUN_RECORDS/'tests-final.log').open('w',encoding='utf-8',newline='\n') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    value={'kind':'B2_OFFLINE_VERIFICATION_NOT_LIVE_QUALIFICATION','started_at':started,'ended_at':stamp(),
           'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
           'successful':result.wasSuccessful(),'prior_test_changes':test_changes(),'checks_code':original_checks(),
           'protected':protected(),'live_provider_model_CLI_calls':0,'real_remote_pushes':0,'production_enabled':False,'selected_model':'PENDING'}
    value['test_process_git_configuration']='positive isolated test config; inherited values removed by name without inspection'
    fixture=ROOT/'work/b2-build-fixture/gemini-fixture'
    if fixture.exists():write_json(RUN_RECORDS/'fixture-inventory.json',{'root':str(fixture),'files':tree(fixture),'provider_calls':0,'actual_ratification':False})
    write_json(RUN_RECORDS/'verification.json',value);changes()
    if not result.wasSuccessful():raise RuntimeError('Full suite failed; see tests-final.log')
    return {k:v for k,v in value.items() if k not in ('checks_code','prior_test_changes')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory-only',action='store_true');a=p.parse_args()
    print(json.dumps({'protected':protected(),'changed_files':changes(),'preserved_checks':original_checks()} if a.inventory_only else run(),indent=2))
