"""Current K behavior, independent of preserved pre-K historical cap fixtures."""
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
import json,subprocess,sys,tempfile,unittest
from unittest.mock import patch
from pubharness import runtime_k as k
from pubharness.core import ROOT,Hold,now,stamp,rows,file_hash,canonical
from pubharness.models_b import FORMATION_SYSTEM,input_bound
from pubharness.transport_b import Ambiguous

class Wire:
    def __init__(self,response=None):self.calls=[];self.response=response
    def request(self,*args):
        self.calls.append(args)
        if isinstance(self.response,Exception):raise self.response
        return self.response

class RuntimeKTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp');self.d=Path(self.temp.name)
        self.fx={'wallet_currency':'USD','cad_per_usd':'1','source':'TEST FX','observed_at':stamp(),'usage_baseline':'TEST zero'}
    def tearDown(self):self.temp.cleanup()
    def ledger(self):return k.SpendLedger(self.d/'budget',self.fx)
    def config(self,**updates):
        at=now()
        c={'model':'mistral-small-2603','confirmed_by':'Will','price_observed_at':stamp(),
           'price_source':'TEST','terms_evidence':'TEST','context_tokens':262144,
           'input_usd_per_million':0.15,'output_usd_per_million':0.6,'max_tokens':4096,'temperature':0,'random_seed':42,
           'minute_budget':{'confirmed_by':'Will','model':'mistral-small-2603','account_binding':'TEST-only',
              'source':'TEST account capacity','remaining_tokens':100000,'observed_at':stamp(at-timedelta(seconds=1)),
              'valid_until':stamp(at+timedelta(seconds=30))}}
        c.update(updates);return c
    def request(self):return {'original_request':{'sentences':{'R1':'TEST'}},'pre_review_grant':{}}
    def adapter(self,wire,c=None):return k.MistralFormation(wire,c or self.config(),self.ledger(),self.d/'formation',state_directory=self.d/'state')
    def response(self):return {'id':'TEST','model':'mistral-small-2603','choices':[{'finish_reason':'stop','message':{'content':json.dumps({'review_complete':True,'findings':[]})}}]}
    def test_K_baseline_is_six_sets_and_only_amendment_addition(self):
        p=k.protected();self.assertEqual(6,p['protected_sets']);self.assertEqual(k.I_BASELINE_SHA256,p['parent_baseline_sha256'])
    def test_42_warning_60_exact_halt_and_overage_gate(self):
        b=self.ledger();self.assertFalse(b.reserve('below',41,'TEST')['warn'])
        self.assertTrue(b.reserve('warning',1,'TEST')['warn'])
        self.assertTrue(b.reserve('exact',18,'TEST')['halt'])
        before=file_hash(b.path)
        for n in [0,1]:
            with self.assertRaises(Hold):b.reserve('extra',n,'TEST')
        self.assertEqual(before,file_hash(b.path));self.assertEqual(Decimal(60),b.spent())
    def test_prior_reservations_and_fx_are_preserved_and_never_refunded(self):
        b=self.ledger();b.reserve('prior',25,'TEST');before=b.path.read_bytes();fx=file_hash(b.fx_path)
        b=k.SpendLedger(b.directory);b.reserve('new',Decimal('0.50'),'TEST')
        self.assertTrue(b.path.read_bytes().startswith(before));self.assertEqual(fx,file_hash(b.fx_path))
        self.assertEqual(Decimal('25.50'),b.spent());self.assertTrue(all(r['status']=='reserved-not-refunded-on-uncertainty' for r in rows(b.path)))
    def test_invalid_fx_or_amount_holds_without_reservation(self):
        b=self.ledger()
        for x in [-1,'NaN','Infinity']:
            with self.assertRaises(Hold):b.reserve('bad',x,'TEST')
        with self.assertRaises(Hold):k.SpendLedger(self.d/'missing').reserve('bad',1,'TEST')
        self.assertFalse(b.path.exists())
    def test_C26_cap_only_preserves_other_limits_and_raw_evidence(self):
        d={'attempts':1,'timeout_seconds':120,'poll_seconds':1800,'spent_cad':59,'repair':'TEST','allowed_repairs':['TEST'],'confirmed_side_effect_replayed':False}
        r=k.evaluate('C26',d);self.assertEqual('pass',r['status']);self.assertEqual(d,r['inputs']);self.assertEqual(k.VERSION,r['rule_version'])
        for change in [{'spent_cad':60},{'attempts':4},{'timeout_seconds':121},{'poll_seconds':1801},{'repair':'no'},{'confirmed_side_effect_replayed':True}]:
            self.assertEqual('fail',k.evaluate('C26',{**d,**change})['status'])
        self.assertEqual('unknown',k.evaluate('C26',{**d,'spent_cad':None})['status'])
    def test_combined_input_and_output_must_be_strictly_below_100000(self):
        wire=Wire();a=self.adapter(wire)
        with patch.object(k,'input_bound',return_value=100000-a.config['max_tokens']):
            with self.assertRaises(Hold):a.call(self.request())
        self.assertEqual([],wire.calls);self.assertFalse(a.ledger.path.exists())
    def test_absent_stale_or_insufficient_minute_budget_holds_before_charge(self):
        for value in [None,{}, {**self.config()['minute_budget'],'remaining_tokens':1},
                      {**self.config()['minute_budget'],'valid_until':stamp(now()-timedelta(seconds=1))}]:
            wire=Wire();a=self.adapter(wire,self.config(minute_budget=value))
            with self.assertRaises(Hold):a.call(self.request())
            self.assertEqual([],wire.calls);self.assertFalse(a.ledger.path.exists())
    def test_full_original_request_sent_intact_with_budget_reservation(self):
        wire=Wire(self.response());r=self.request();result=self.adapter(wire).call(r)
        self.assertTrue(result['review_complete']);self.assertEqual(1,len(wire.calls))
        self.assertEqual(r,json.loads(wire.calls[0][2]['messages'][1]['content']))
        self.assertGreater(self.ledger().spent(),0)
    def test_429_uncertainty_keeps_reservation_and_no_implicit_retry(self):
        wire=Wire(Ambiguous('TEST 429 uncertainty'));a=self.adapter(wire)
        with self.assertRaises(Ambiguous):a.call(self.request())
        before=a.ledger.path.read_bytes()
        with self.assertRaises(Hold):a.call(self.request())
        self.assertEqual(before,a.ledger.path.read_bytes());self.assertEqual(1,len(wire.calls))
    def test_active_entrypoint_selects_K_without_provider_calls(self):
        p=subprocess.run([sys.executable,'-B',str(ROOT/'runtime_k.py'),'profile'],capture_output=True,text=True,check=True)
        d=json.loads(p.stdout);self.assertEqual('60',d['cap_cad']);self.assertEqual('42',d['warning_cad']);self.assertFalse(d['grant_activation'])

if __name__=='__main__':unittest.main()
