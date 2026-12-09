"""Record actual J qualification and trigger Will's precommitted I adoption."""
from copy import deepcopy
from pathlib import Path
import json
from pubharness.core import ROOT,Hold,read_json,write_json,file_hash,stamp
from pubharness import qualification_j as j,annotation_g as g

def main():
    d=j.WORKSPACE; E=j.EVIDENCE
    payload=j.unseal(d);labels=payload['labels'];byid={r['element_id']:r for r in labels['elements']}
    reviews={}
    for a in g.frozen()[1]['positive_anchors']:
        row=byid[a['element_id']]
        # Actual returned rows explicitly deny the required material correction.
        # No threshold adjustment, output repair or human rescoring is involved.
        if row['material']!='no' or row['initial_material_correction']!='no':
            raise Hold('This closeout applies only to the observed explicit misses; do not infer another review')
        reviews[a['element_id']]={'correct_problem':False,'reason':'Returned reason: '+row['reason']+' Required registered problem was not identified; returned material=no and initial_material_correction=no.','reviewer':'Codex','review_type':'qualification against unchanged frozen positive anchors; no new field-study human scoring'}
    rpath=E/'semantic-review.json';write_json(rpath,reviews,exclusive=True)
    result=j.report(d,rpath)
    if result['J_result']['passed']:raise Hold('Unexpected pass; do not adopt I')
    qreport=read_json(d/'qualification-report.json')
    write_json(E/'final-outcome.json',{'at':stamp(),'J_sha256':j.SHA256,'qualification_report_sha256':file_hash(d/'qualification-report.json'),'verification_sha256':file_hash(E/'verification.json'),'generation_submissions':1,'metadata_calls':1,'Sol_judgment':'failed unchanged positive-anchor bar','missed_positive_anchors':[a['element_id'] for a in qreport['J_result']['qualification']['anchors'] if not a['passed']],'unsupported_material_flags':qreport['J_result']['qualification']['unsupported_material_flags'],'negative_control_unknowns':qreport['J_result']['qualification']['negative_control_unknowns'],'branch':result['branch'],'reservation_usd':'0.40','reservation_cad':'0.5880','shared_reserved_cad':'4.6184768700','actual_provider_spend':'requires reconciliation; reservation is not a charge','no_retry':True,'no_other_candidate':True,'grant_r2_changed':False,'production_enabled':False},exclusive=True)
    proposal=ROOT/'records/phase-b2/audit-removal-20261207/PROTOCOL-AMENDMENT-I-2026-12-07.proposed.md'
    if file_hash(proposal)!='32cb8e9610951119047de47edba289851d244fa0ab6375b7446b9ce29bea6f19':raise Hold('Exact I required')
    IE=ROOT/'records/phase-b2/audit-removal-adopted-20261208';IE.mkdir(exist_ok=True)
    amendment=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-I-2026-12-07.md'
    text=proposal.read_text(encoding='utf-8')
    text=text.replace('proposed amendment I:','adopted amendment I:')
    # Retain proposal verbatim after an authoritative adoption cover, avoiding a
    # quiet edit to its historical trigger/evidence wording.
    cover='''# Adoption cover — I adopted by the condition in J

Actual trigger recorded 8 December 2026. Will precommitted adoption in his final
rescue ruling, implemented by amendment J. The one Sol generation completed but
missed both frozen positive anchors. I is therefore adopted now, without a new
permission request. This is a model-judgment failure, distinct from H's tariff
non-run. No third rescue or human-only retrospective audit is authorized.

The preserved proposal below describes its historical H trigger and says to
await adoption. Those historical status/stop statements are superseded by this
cover only. All scope, claims, retained duties and cumulative budget provisions
are adopted unchanged. The new protected parent is J, preserving every H/J
entry and adding only this I file. Bind the selected scope profile to this
adoption and actual J result. No grant r2 edit, final-grant activation or release.

Original proposal SHA256: 32cb8e9610951119047de47edba289851d244fa0ab6375b7446b9ce29bea6f19.
The December 7 filenames identify the original amendment batch; actual execution
and triggered adoption timestamps are December 8 in the machine-readable receipts.

---

'''
    with amendment.open('x',encoding='utf-8') as f:f.write(cover+proposal.read_text(encoding='utf-8'))
    parent=ROOT/'records/phase-b2/protected-before-20261207-j.json';baseline=deepcopy(read_json(parent))
    baseline[str(ROOT.parent/'protocol')][amendment.name]=file_hash(amendment)
    newbase=ROOT/'records/phase-b2/protected-before-20261208-i.json';write_json(newbase,baseline,exclusive=True)
    write_json(IE/'adoption.json',{'at':stamp(),'principal':'Will','authority':'J final-rescue conditional adoption; no repeated confirmation required','J_sha256':j.SHA256,'J_outcome_sha256':file_hash(E/'final-outcome.json'),'I_proposal_sha256':file_hash(proposal),'I_adopted_sha256':file_hash(amendment),'parent_baseline_sha256':file_hash(parent),'baseline_sha256':file_hash(newbase),'sole_addition':amendment.name,'source_audit_removed':True,'no_human_only_rollover':True,'final_grant_activation':False},exclusive=True)
    # Carry every field-specific rule forward, including known breaches and
    # partial F9 coverage, instead of reducing I to a single summary flag.
    table=[]
    for line in proposal.read_text(encoding='utf-8').splitlines():
        if line.startswith('| ') and 'Proposed reporting rule' not in line and not line.startswith('| ---'):
            cells=line.strip('|').split('|')
            if len(cells)==2:table.append({'field':cells[0].strip(),'rule':cells[1].strip()})
    write_json(IE/'scope-profile.json',{'profile':'G-H-J-I-source-audit-removed','active_for_prospective_grant_formation':True,'adoption_sha256':file_hash(IE/'adoption.json'),'I_sha256':file_hash(amendment),'J_outcome_sha256':file_hash(E/'final-outcome.json'),'retrospective_source_audit':False,'human_only_rollover':False,'audit_score':None,'audited_units':None,'slipped_error_rate':None,'source_quality_status':'untested','systematic_zero_material_escape':'untested','complete_F9_V':None,'complete_F9_C_over_V':None,'known_defects_preserved':True,'ordinary_approval_and_incident_duties':True,'field_rules':table,'research_ceiling_minutes':246,'historical_allocations':[24,150,48,16,8],'source_audit_unused_allocation':'quarantined-not-transferred','prior_time_preserved':True,'service_minutes':240,'provider_cap_cad':'25','shared_reserved_cad':'4.6184768700','grant_r2_changed':False,'grant_activation_authorized':False},exclusive=True)
    print(json.dumps({'Sol_passed':False,'missed_anchors':2,'unsupported_material_flags':qreport['J_result']['qualification']['unsupported_material_flags'],'I_status':'adopted','scope_profile':str(IE/'scope-profile.json'),'production_enabled':False},indent=2))
if __name__=='__main__':main()
