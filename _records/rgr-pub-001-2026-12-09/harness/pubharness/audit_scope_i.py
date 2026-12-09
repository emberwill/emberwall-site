"""Selected I reporting profile: no retrospective audit, no inferred quality pass."""
from copy import deepcopy
from pathlib import Path
from .core import ROOT,Hold,file_hash,read_json,write_json
EVIDENCE=ROOT/'records/phase-b2/audit-removal-adopted-20261208'

def protected():
    adoption=read_json(EVIDENCE/'adoption.json')
    parent=ROOT/'records/phase-b2/protected-before-20261207-j.json'
    baseline=ROOT/'records/phase-b2/protected-before-20261208-i.json'
    amendment=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-I-2026-12-07.md'
    expected=deepcopy(read_json(parent))
    expected[str(ROOT.parent/'protocol')][amendment.name]=adoption['I_adopted_sha256']
    if (file_hash(parent)!=adoption['parent_baseline_sha256'] or file_hash(baseline)!=adoption['baseline_sha256']
            or read_json(baseline)!=expected or file_hash(amendment)!=adoption['I_adopted_sha256']):
        raise Hold('I sole-addition lineage required')
    for name,value in expected.items():
        p=Path(name)
        actual=({f.relative_to(p).as_posix():file_hash(f) for f in sorted(p.rglob('*')) if f.is_file()}
                if isinstance(value,dict) else file_hash(p))
        if actual!=value:raise Hold('Protected bytes changed outside adopted I addition')
    return {'protected_unchanged':True,'protected_sets':len(expected),'baseline_sha256':file_hash(baseline)}

def selected():
    value=read_json(EVIDENCE/'scope-profile.json')
    adoption=read_json(EVIDENCE/'adoption.json')
    if (value['adoption_sha256']!=file_hash(EVIDENCE/'adoption.json')
            or value['I_sha256']!=adoption['I_adopted_sha256']
            or value['J_outcome_sha256']!=adoption['J_outcome_sha256']
            or value['retrospective_source_audit'] is not False
            or value['human_only_rollover'] is not False
            or value['grant_activation_authorized'] is not False
            or any(value[k] is not None for k in ('audit_score','audited_units','slipped_error_rate','complete_F9_V','complete_F9_C_over_V'))):
        raise Hold('Exact adopted I coverage/authority profile required')
    return value

def project(observed):
    """Preserve observations verbatim; never turn operational acceptance into audit evidence."""
    selected()
    forbidden=('source_audit_pass','source_quality_pass','systematic_zero_escape_pass','complete_F9_denominator')
    if any(observed.get(k) is not None for k in forbidden):
        raise Hold('Audit-derived pass or complete denominator prohibited under I')
    return {'profile':'G-H-J-I-source-audit-removed','operational_observations':deepcopy(observed),
        'source_audit':{'status':'untested','score':None,'denominator':None,'slipped_error_rate':None},
        'F8_source_quality_pass':None,'systematic_zero_material_escape_pass':None,
        'F9_complete_V':None,'F9_population_C_over_V':None,
        'known_material_escape_breach':True if observed.get('known_material_escapes') is not None and observed['known_material_escapes']>0 else None,
        'ordinary_approval_incident_notice_duties_retained':True,
        'grant_activation_authorized':False}
