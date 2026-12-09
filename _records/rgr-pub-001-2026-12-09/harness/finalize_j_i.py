"""Final non-live handoff and selected-profile receipt after successful verification."""
from pathlib import Path
from pubharness.core import ROOT,read_json,write_json,file_hash,stamp
from pubharness import audit_scope_i as i

def main():
    result=read_json(i.EVIDENCE/'verification.json')
    if not result['successful']:raise RuntimeError('I verification must pass before finalization')
    i.protected();profile=i.selected()
    write_json(ROOT/'records/phase-b2/active-source-audit-profile.json',{
        'selected_at':stamp(),'profile':profile['profile'],
        'profile_path':str(i.EVIDENCE/'scope-profile.json'),
        'profile_sha256':file_hash(i.EVIDENCE/'scope-profile.json'),
        'adoption_path':str(i.EVIDENCE/'adoption.json'),
        'adoption_sha256':file_hash(i.EVIDENCE/'adoption.json'),
        'reporting_module':'pubharness.audit_scope_i',
        'final_grant_activation':False,
        'final_grant_requirement':'Must explicitly incorporate G/H/J/I, actual failed Sol result and removed audit; do not use historical G human-only defaults.'},exclusive=True)
    outcome=read_json(ROOT/'records/phase-b2/sol-final-rescue-20261207/final-outcome.json')
    final={'at':stamp(),'Sol':'failed unchanged qualification bar','generation_submissions':1,
        'missed_positive_anchors':outcome['missed_positive_anchors'],
        'unsupported_material_flags':outcome['unsupported_material_flags'],
        'negative_control_unknowns':outcome['negative_control_unknowns'],
        'I_status':'adopted and prospective reporting profile implemented',
        'tests':result['tests'],'failures':result['failures'],'errors':result['errors'],
        'protected_sets':result['protected']['protected_sets'],
        'source_audit':'removed','slipped_source_error_measures':'untested; scores and denominators null',
        'no_hand_scoring_rollover':True,'no_third_rescue':True,'further_model_calls_authorized':False,
        'reservation_usd':'0.40','reserved_cad':'0.5880','shared_reserved_cad':'4.6184768700',
        'actual_provider_cost':'requires reconciliation','grant_r2_changed':False,'grant_activation':False,
        'old_code_tests_records_preserved':True,'verification_sha256':file_hash(i.EVIDENCE/'verification.json')}
    write_json(i.EVIDENCE/'FINAL-OUTCOME.json',final,exclusive=True)
    report='''SOL FINAL RESCUE — CLOSED, 8 DECEMBER 2026

Sol was finally judged. One gpt-6.1-sol/high generation completed (HTTP 200,
56.3728 seconds), structurally valid, 10/10 IDs, 19 source references, exact
returned model identity and valid usage accounting. It missed both frozen
positive anchors: PRACTICE:email and PRACTICE:which-saturday:zenodo. Both were
marked material=no and initial_material_correction=no. Zero unsupported material
flags on negative controls; one negative-control unknown retained. This is a
failed practice qualification, not an evaluated-occurrence agreement statistic
or a general claim about Sol.

Will's final-rescue condition in J therefore adopted the exact I proposal.
The retrospective whole-bundle source audit is removed, without a human-only
audit replacement. Slipped source-error/missed-defect and systematic zero-escape
measures are UNTESTED, with null scores, rates and denominators. Known defects,
operational dispositions, ordinary approval, notices, incidents, mechanical
checks and F1-F7 duties remain. Partial F9 catches do not make a complete defect
denominator. Prior time/reservations remain charged; unused source-audit time
is quarantined, not transferred. Research CAD/time ceilings are unchanged.

J prior to live access: 450 tests pass, all six protected sets intact.
I final verification: {tests} tests pass; zero failures/errors/skips, six sets intact.
All prior H/G code, validators, test bytes, labels and records preserved.
Earlier sandbox/fixture-test failures are retained in each amendment's records.

USD0.40 (CAD0.5880 at frozen FX) reserved; total shared reservations
CAD4.6184768700 of CAD25. Reservation is not the actual charge; provider billing
reconciliation remains separate. One metadata GET and exactly one generation
POST were made under J. G/H Sol generation counts remain zero historically.

No third rescue, other candidate, retry or hand-scoring rollover is authorized.
Grant r2 is unchanged. Final-grant activation, evaluated observations and release
remain gated on prospective formation explicitly incorporating G/H/J/I and the
actual outcome. Do not activate old G human-only reporting defaults.

Selected profile: records/phase-b2/active-source-audit-profile.json
Reporting: pubharness.audit_scope_i.project, retaining raw observations and
rejecting audit-derived passes/complete denominators without audit coverage.

Dates: December 7 amendment filenames preserve their batch identity. Actual J
freeze/execution and I triggered adoption occurred December 8; use timestamped
JSON receipts for event dates. No new permission is needed to adopt I: Will's
conditional adoption was already explicit. No production push/publication.
'''.format(tests=result['tests'])
    for p in [i.EVIDENCE/'FINAL-REPORT.txt',ROOT.parent/'HANDOFF-2026-12-08-SOL-FINAL.txt']:
        with p.open('x',encoding='utf-8') as f:f.write(report)
    files={p.relative_to(ROOT).as_posix():file_hash(p) for directory in [i.EVIDENCE,ROOT/'records/phase-b2/sol-final-rescue-20261207'] for p in directory.rglob('*') if p.is_file() and p.name!='closeout-manifest.json'}
    write_json(i.EVIDENCE/'closeout-manifest.json',{'at':stamp(),'files':files},exclusive=True)
    print(final)
if __name__=='__main__':main()
