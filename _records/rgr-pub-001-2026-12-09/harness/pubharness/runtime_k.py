"""Prospective K runtime; pre-K implementations remain historical byte evidence."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import sys
from .core import ROOT,Hold,append,canonical,digest,file_hash,instant,lock,now,read_json,rows,stamp
from .ledger import SpendLedger as LegacySpendLedger
from .models_b import MistralFormation as LegacyMistralFormation, FORMATION_SYSTEM,input_bound
from .checks import evaluate as legacy_evaluate,result

CAP=Decimal('60')
WARNING=Decimal('42')
VERSION='RGR-PUB-001/checks/K/1'
EVIDENCE=ROOT/'records/phase-b2/source-fixes-k-20261208'
AMENDMENT=ROOT.parent/'protocol/PROTOCOL-AMENDMENT-K-2026-12-08.md'
K_SHA256='3bc9b38a67e03344545680b397604b78f2a50f8a38c1a7e8520dd88707b699c7'
I_BASELINE_SHA256='06ba50cc4e9558eaf8162d508906b29925fc0e61d5ea6b7df491411980190b3b'

def protected():
    adoption=read_json(EVIDENCE/'adoption.json')
    parent=ROOT/'records/phase-b2/protected-before-20261208-i.json'
    baseline=ROOT/'records/phase-b2/protected-before-20261208-k.json'
    i_adoption=read_json(ROOT/'records/phase-b2/audit-removal-adopted-20261208/adoption.json')
    expected_i=deepcopy(read_json(ROOT/'records/phase-b2/protected-before-20261207-j.json'))
    expected_i[str(ROOT.parent/'protocol')]['PROTOCOL-AMENDMENT-I-2026-12-07.md']=i_adoption['I_adopted_sha256']
    if (file_hash(parent)!=I_BASELINE_SHA256 or read_json(parent)!=expected_i
            or i_adoption['baseline_sha256']!=I_BASELINE_SHA256
            or file_hash(ROOT/'records/phase-b2/protected-before-20261207-j.json')!=i_adoption['parent_baseline_sha256']
            or file_hash(ROOT.parent/'protocol/PROTOCOL-AMENDMENT-I-2026-12-07.md')!=i_adoption['I_adopted_sha256']):
        raise Hold('K requires the unchanged adopted I lineage')
    expected=deepcopy(expected_i);expected[str(ROOT.parent/'protocol')][AMENDMENT.name]=K_SHA256
    if (file_hash(AMENDMENT)!=K_SHA256 or adoption['adopted_sha256']!=K_SHA256
            or adoption['quotes'][0]!='K adopted.' or adoption['parent_baseline_sha256']!=I_BASELINE_SHA256
            or adoption['baseline_sha256']!=file_hash(baseline) or read_json(baseline)!=expected):
        raise Hold('K permits its exact adopted amendment as the sole protected addition to I')
    for name,value in expected.items():
        p=Path(name)
        actual=({f.relative_to(p).as_posix():file_hash(f) for f in sorted(p.rglob('*')) if f.is_file()}
                if isinstance(value,dict) else file_hash(p))
        if actual!=value:raise Hold('Protected bytes changed outside K sole addition')
    return {'protected_unchanged':True,'protected_sets':len(expected),'baseline_file':str(baseline),'baseline_sha256':file_hash(baseline),'parent_baseline_sha256':I_BASELINE_SHA256,'sole_addition':AMENDMENT.name}

class SpendLedger(LegacySpendLedger):
    """Same reservation gate and journal, with K's prospective cap/warning."""
    def status(self):
        total=self.spent()
        return {'reserved_cad':str(total),'cap_cad':str(CAP),'warn':total>=WARNING,'halt':total>=CAP,
                'exchange_basis':self.fx,'cost_profile':'K',
                'actual_build_spend_cad':"0: Codex made no real calls; Will's actual cost requires provider usage reconciliation"}

    def reserve(self,action_id,maximum_usd,role):
        with lock(self.directory/'budget-lock'):
            if not self.fx or not all(self.fx.get(k) for k in ('cad_per_usd','source','observed_at','wallet_currency','usage_baseline')):
                raise Hold('Missing dated USD-to-CAD exchange/console baseline evidence')
            if self.fx['wallet_currency']!='USD':raise Hold('Wallet currency must be explicit USD')
            amount=Decimal(str(maximum_usd));rate=Decimal(str(self.fx['cad_per_usd']))
            if not amount.is_finite() or amount<0 or not rate.is_finite() or rate<=0:raise Hold('Invalid spend amount or FX basis')
            cost=amount*rate
            if self.spent()>=CAP or self.spent()+cost>CAP:raise Hold('CAD $60 hard ceiling')
            append(self.path,{'action_id':action_id,'role':role,'at':stamp(),
                'maximum_usd':str(amount),'reserved_cad':str(cost),'exchange_basis_sha256':digest(self.fx),
                'status':'reserved-not-refunded-on-uncertainty'})
            return self.status()

def evaluate(check_id,data,at=None,*,approval_key=None):
    if check_id!='C26':return legacy_evaluate(check_id,data,at,approval_key=approval_key)
    observed={};status='unknown'
    if data is None:observed={'reason':'Evidence not supplied'}
    else:
        try:
            if data['spent_cad'] is None:observed={'reason':'Spend conversion/evidence unavailable'}
            else:
                ok=0<=data['attempts']<=3 and data['timeout_seconds']<=120 and data['poll_seconds']<=1800
                ok &= data['spent_cad']<CAP and data['repair'] in data['allowed_repairs'] and not data['confirmed_side_effect_replayed']
                status='pass' if ok else 'fail';observed={'attempts':data['attempts'],'spent_cad':data['spent_cad'],'cap_cad':str(CAP)}
        except KeyError as error:observed={'missing_field':str(error)}
        except (TypeError,ValueError,AttributeError,IndexError):status='fail';observed={'reason':'Malformed evidence'}
    receipt=result(check_id,status,data if data is not None else {},observed,at)
    receipt['rule_version']=VERSION
    return receipt

class MistralFormation(LegacyMistralFormation):
    """K preflight: full request kept intact; unavailable minute capacity holds."""
    def call(self,request):
        if set(request)!={'original_request','pre_review_grant'}:raise Hold('Formation must read original request and exact saved grant')
        messages=[{'role':'system','content':FORMATION_SYSTEM},{'role':'user','content':canonical(request).decode()}]
        total=input_bound(messages)+self.config['max_tokens']
        if total>=100000:raise Hold('K Mistral input bound plus maximum output must be strictly below 100000 tokens; never truncate')
        evidence=self.config.get('minute_budget')
        if not isinstance(evidence,dict):raise Hold('K Mistral minute-budget evidence missing; no submission')
        try:
            observed=instant(evidence['observed_at']);expires=instant(evidence['valid_until']);at=now()
            available=evidence['remaining_tokens']
            valid=(evidence['confirmed_by']=='Will' and evidence['model']==self.config['model']
                and bool(evidence['account_binding']) and bool(evidence['source'])
                and type(available) is int and total<=available<=100000
                and observed<=at<=expires and 0<(expires-observed).total_seconds()<=60)
        except (KeyError,TypeError,ValueError):valid=False
        if not valid:raise Hold('K Mistral fresh account minute budget absent or insufficient; no submission')
        # Original reserve, durable intent, uncertain-response preservation and no-retry rules apply.
        try:return super().call(request)
        except Hold as error:
            if str(error)=='CAD $25 reservation reached: halt before model submission':
                raise Hold('CAD $60 reservation reached: halt before model submission') from None
            raise

def activate():
    """Activate before CLI import; replace only the three explicitly versioned exports."""
    protected()
    replacements={'SpendLedger':(LegacySpendLedger,SpendLedger),'MistralFormation':(LegacyMistralFormation,MistralFormation),
                  'evaluate':(legacy_evaluate,evaluate)}
    for name,module in tuple(sys.modules.items()):
        if name.startswith('pubharness.') and module is not None and name!=__name__:
            for attribute,(old,new) in replacements.items():
                if getattr(module,attribute,None) is old:setattr(module,attribute,new)
    return {'cost_profile':'K','cap_cad':str(CAP),'warning_cad':str(WARNING),'C26_version':VERSION,'Mistral_limit':'input bound + max output <100000 and fresh minute capacity','grant_activation':False}
