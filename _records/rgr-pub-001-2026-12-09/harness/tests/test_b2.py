from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
from pubharness.core import ROOT, Hold, canonical, digest, read_json, rows, write_json, instant
from pubharness.transport_b import HTTP, Ambiguous
from pubharness.gemini_b2 import (GeminiExecutor, build_request, output_schema, safe_context,
    scan_hygiene, assert_request_body, list_models, validate_config, legacy_references)
from pubharness.development_v03 import prepare
from pubharness.drafting import context_from_inputs, model_context, trace_for_text, check_store
from pubharness.draft_checks import payload_text
from pubharness.executor_b import import_handoff, AgyExecutor
from pubharness.ledger import SpendLedger
from pubharness.review import ReviewStore
from pubharness.checks import evaluate
from phase_b import parser, run


class Wire:
    def __init__(self,responses=()):self.responses=list(responses);self.calls=[]
    def request(self,method,path,data=None,**kwargs):
        if method=='POST':assert_request_body(data)
        self.calls.append((method,path,deepcopy(data)))
        if not self.responses:raise AssertionError('Unexpected mock transport call')
        value=self.responses.pop(0)
        if isinstance(value,Exception):raise value
        return deepcopy(value)


class B2Fixture(unittest.TestCase):
    def setUp(self):
        (ROOT/'work/test-temp').mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp');self.d=Path(self.temp.name)
        self.m,self.g,self.request,self.support,self.payloads=prepare(self.d/'fixture')
        self.context=context_from_inputs(self.m,self.d/'fixture/inputs',self.support)
        self.projected=model_context(self.m,self.context,self.context['voice_exemplars'])

    def tearDown(self):self.temp.cleanup()

    def config(self):
        return {'transport':'gemini-api-b2','model':'gemini-4-neon','expected_model_version':'PENDING',
            'confirmed_by':'Will','project_id':'rgr-pub-test','paid_tier_verified_by':'Will',
            'terms_source':'https://ai.google.dev/gemini-api/terms','terms_observed_at':'2026-12-02T20:00:00Z',
            'price_source':'https://ai.google.dev/gemini-api/docs/pricing','price_observed_at':'2026-12-02T20:00:00Z',
            'input_usd_per_million':3,'output_usd_per_million':15,'input_token_limit':1048576,
            'output_token_limit':65536,'max_output_tokens':8192,'temperature':1,'top_p':0.95,'top_k':64,'seed':42,'thinking_level':'HIGH'}

    def budget(self):
        return SpendLedger(self.d/'budget',{'cad_per_usd':1.5,'source':'TEST FX','observed_at':'2026-12-02T20:00:00Z',
            'wallet_currency':'USD','usage_baseline':'TEST zero'})

    def output(self):
        return {'elements':{e['element_id']:{'payload':deepcopy(self.payloads[e['type']]),
            'traces':trace_for_text(payload_text(self.payloads[e['type']]),self.context)['traces']}
            for e in self.m['variables']['structured_site_update']['elements'] if e['required']}}

    def response(self,version='gemini-4-neon-20261118',output=None,finish='STOP'):
        return {'modelVersion':version,'responseId':'mock-response','usageMetadata':{'promptTokenCount':1000,'candidatesTokenCount':500,'thoughtsTokenCount':200},
            'candidates':[{'finishReason':finish,'content':{'role':'model','parts':[{'text':json.dumps(output or self.output())}]}}]}

    def executor(self,wire,config=None,ledger=None):
        return GeminiExecutor(wire,config or self.config(),ledger or self.budget(),self.d/'executor',state_directory=self.d/'shared-state')

    def changed_context(self):
        value=deepcopy(self.projected);value['note']+='\nAnother authorized occurrence.'
        return value


class RequestTests(B2Fixture):
    def test_pending_model_never_calls_or_reserves(self):
        wire=Wire();b=self.budget()
        with self.assertRaises(Hold):self.executor(wire,{**self.config(),'model':'PENDING'},b)
        self.assertEqual(wire.calls,[]);self.assertEqual(b.spent(),0)
        self.assertEqual(read_json(ROOT/'config-examples/gemini.json')['model'],'PENDING')

    def test_paid_project_and_sampling_are_required(self):
        for change in ({'paid_tier_verified_by':'PENDING'},{'confirmed_by':'PENDING'},{'input_usd_per_million':0},
                       {'max_output_tokens':65537},{'temperature':3},{'model':'gemini-2.5-flash','thinking_level':'HIGH'}):
            with self.assertRaises(Hold):validate_config({**self.config(),**change})

    def test_every_request_is_text_only_explicit_json_and_sampling(self):
        body,schema,safe=build_request(self.projected,self.config())
        self.assertEqual(set(body),{'systemInstruction','contents','generationConfig'})
        g=body['generationConfig']
        self.assertEqual(g['responseMimeType'],'application/json');self.assertIn('responseSchema',g)
        self.assertEqual(g['thinkingConfig'],{'thinkingLevel':'HIGH','includeThoughts':False})
        self.assertEqual((g['temperature'],g['topP'],g['topK'],g['seed'],g['candidateCount']),(1,0.95,64,42,1))
        for field in ('tools','toolConfig','cachedContent','fileData','inlineData','googleSearch','urlContext','codeExecution'):
            self.assertNotIn(field,body)
        self.assertTrue(scan_hygiene(body))

    def test_unknown_fields_and_tools_rejected_at_http_boundary(self):
        body,_,_=build_request(self.projected,self.config())
        h=HTTP('https://generativelanguage.googleapis.com',operator='Will',allow_live=True,key='GEMINI_API_KEY')
        for key in ('tools','toolConfig','cachedContent','urlContext'):
            with self.assertRaises(Hold):h.request('POST','/v1beta/models/gemini-4-neon:generateContent',{**body,key:[]})
        body['contents'][0]['parts']=[{'fileData':{'fileUri':'https://example.invalid'}}]
        with self.assertRaises(Hold):assert_request_body(body)

    def test_header_key_never_in_url_or_body(self):
        body,_,_=build_request(self.projected,self.config());captured=[]
        class Opener:
            def open(_,req,**kwargs):
                captured.append(req)
                return nullcontext(SimpleNamespace(read=lambda n:b'{"models":[]}'))
        h=HTTP('https://generativelanguage.googleapis.com',operator='Will',allow_live=True,key='GEMINI_API_KEY');h.opener=Opener()
        with patch.dict(os.environ,{'GEMINI_API_KEY':'FAKE_TEST_ONLY'}):h.request('POST','/v1beta/models/gemini-4-neon:generateContent',body)
        req=captured[0]
        self.assertEqual(req.get_header('X-goog-api-key'),'FAKE_TEST_ONLY')
        self.assertNotIn('FAKE_TEST_ONLY',req.full_url);self.assertNotIn(b'FAKE_TEST_ONLY',req.data)
        self.assertIsNone(req.get_header('Authorization'))

    def test_url_keys_and_other_endpoints_forbidden(self):
        h=HTTP('https://generativelanguage.googleapis.com',operator='Will',allow_live=True,key='GEMINI_API_KEY')
        for method,path in [('GET','/v1beta/models?key=FORBIDDEN'),('POST','/v1beta/interactions'),('POST','/upload/v1beta/files')]:
            with self.assertRaises(Hold):h.request(method,path,{})

    def test_credential_shapes_and_private_paths_hold_before_http_or_reservation(self):
        bad=['AIza'+'A'*35,'ghp_'+'a'*30,'sk-'+'x'*24,'api_key = ABCDEFGHIJKLMNOP',
             r'C:\Users\publisher\secret.json',r'F:\Workbench\private\file',r'\\server\private\file',
             '/home/operator/.ssh/id_rsa','local-config/inbox.json','file:///secret','.env']
        for value in bad:
            with self.subTest(pattern=value[:12]):
                context=deepcopy(self.projected);context['note']+=value;wire=Wire();budget=self.budget()
                with self.assertRaises(Hold):self.executor(wire,ledger=budget).call('initial',context)
                self.assertEqual(wire.calls,[]);self.assertEqual(budget.spent(),0)

    def test_approved_exemplar_paths_are_omitted_and_unrecognized_context_held(self):
        c=deepcopy(self.projected)
        c['voice_exemplars']=[{'path':r'C:\Users\publisher\voice.md','text':'---\nnote: A different approved work\n---\napproved public style','sha256':'a'*64}]
        self.assertNotIn('path',safe_context(c)['voice_exemplars'][0])
        with self.assertRaises(Hold):safe_context({**c,'private_file_contents':'not an approved source class'})
        c['voice_exemplars'][0]['text']='password=ABCDEFGHIJK'
        with self.assertRaises(Hold):safe_context(c)

    def test_model_list_is_paginated_and_has_no_invented_availability(self):
        wire=Wire([{'models':[{'name':'models/gemini-4-neon','version':'stable','supportedGenerationMethods':['generateContent']}],'nextPageToken':'page two'},
                   {'models':[{'name':'models/embedding','supportedGenerationMethods':['embedContent']}]}])
        result=list_models(wire)
        self.assertTrue(result['complete']);self.assertEqual(len(result['models']),1)
        self.assertIn('pageToken=page+two',wire.calls[1][1])


class ResponseTests(B2Fixture):
    def test_valid_output_feeds_unchanged_C28_C34_and_records_version(self):
        wire=Wire([self.response()]);a=self.executor(wire)
        result=a.call('initial',self.projected);handoff=read_json(result['handoff'])
        self.assertEqual(result['reported_model_version'],'gemini-4-neon-20261118')
        self.assertEqual(handoff['provenance']['transport'],'gemini-api-b2')
        self.assertEqual(handoff['provenance']['input_evidence_sha256'],digest(safe_context(self.projected)))
        store=ReviewStore(self.d/'review',self.m['variables']['structured_site_update']['elements'],kind='DEVELOPMENT')
        checks=import_handoff(self.m,self.context,store,handoff)
        self.assertTrue(all(r['status']=='pass' for r in checks))
        self.assertEqual(evaluate('C34',{'grant':self.g,'request':self.request})['status'],'pass')
        store.begin('B2-fixture')
        for eid in store.state():store.decide(eid,'accepted_as_is')
        store.close();release=store.apply_to_manifest(self.m)
        self.assertEqual(evaluate('C33',{'manifest':release,'directory':str(store.directory)})['status'],'pass')

    def test_replay_does_not_regenerate_or_recharge(self):
        wire=Wire([self.response()]);budget=self.budget();a=self.executor(wire,ledger=budget)
        first=a.call('initial',self.projected);spent=budget.spent()
        second=a.call('initial',self.projected)
        self.assertEqual(first['handoff_sha256'],second['handoff_sha256']);self.assertTrue(second['idempotent'])
        self.assertEqual(len(wire.calls),1);self.assertEqual(spent,budget.spent())

    def test_new_ids_cannot_reset_initial_attempt_count(self):
        wire=Wire([self.response()]);a=self.executor(wire);a.call('initial',self.projected)
        with self.assertRaises(Hold):a.call('new-id',self.projected)
        self.assertEqual(len(wire.calls),1)

    def test_changed_version_stickily_holds_all_further_use(self):
        wire=Wire([self.response(),self.response('gemini-4-neon-CHANGED')]);a=self.executor(wire)
        a.call('first-occurrence',self.projected)
        with self.assertRaises(Hold):a.call('next-occurrence',self.changed_context())
        self.assertTrue((self.d/'shared-state/executor-hold.json').exists())
        with self.assertRaises(Hold):a.call('another-id',self.changed_context())
        self.assertEqual(len(wire.calls),2)
        self.assertEqual(rows(self.d/'executor/attempts.jsonl')[-1]['reported_model_version'],'gemini-4-neon-CHANGED')

    def test_missing_version_holds_and_is_recorded(self):
        wire=Wire([self.response(version=None)]);a=self.executor(wire)
        with self.assertRaises(Hold):a.call('initial',self.projected)
        self.assertIsNone(rows(self.d/'executor/attempts.jsonl')[-1]['reported_model_version'])
        with self.assertRaises(Hold):a.call('new-id',self.changed_context())
        self.assertEqual(len(wire.calls),1)

    def test_explicit_expected_version_is_checked_on_first_response(self):
        a=self.executor(Wire([self.response()]),{**self.config(),'expected_model_version':'gemini-4-neon-OTHER'})
        with self.assertRaises(Hold):a.call('initial',self.projected)

    def test_reported_version_is_opaque_and_known_baseline_mismatch_stops_before_call(self):
        wire=Wire([self.response('001')]);a=self.executor(wire)
        self.assertEqual(a.call('initial',self.projected)['reported_model_version'],'001')
        b=self.executor(wire,{**self.config(),'expected_model_version':'002'})
        with self.assertRaises(Hold):b.call('next',self.changed_context())
        self.assertEqual(len(wire.calls),1)

    def test_uncertain_response_charged_once_no_hidden_retry(self):
        wire=Wire([Ambiguous('TEST response lost')]);budget=self.budget();a=self.executor(wire,ledger=budget)
        with self.assertRaises(Ambiguous):a.call('initial',self.projected)
        charged=budget.spent();self.assertGreater(charged,0)
        self.assertIsNone(rows(self.d/'executor/attempts.jsonl')[-1]['reported_model_version'])
        with self.assertRaises(Hold):a.call('initial',self.projected)
        self.assertEqual(budget.spent(),charged);self.assertEqual(len(wire.calls),1)

    def test_schema_missing_extra_wrong_types_and_nontext_hold(self):
        for n,change in enumerate(('missing','extra','type','tool','max_tokens','blocked','duplicate')):
            raw=self.response()
            if change=='missing':
                output=self.output();output['elements'].pop(next(iter(output['elements'])));raw=self.response(output=output)
            if change=='extra':
                output=self.output();next(iter(output['elements'].values()))['payload']['unknown']='forbidden';raw=self.response(output=output)
            if change=='type':
                output=self.output();output['elements']['DRILL:email']['payload']['subject']=123;raw=self.response(output=output)
            if change=='tool':raw['candidates'][0]['content']['parts']=[{'functionCall':{'name':'publish'}}]
            if change=='max_tokens':raw['candidates'][0]['finishReason']='MAX_TOKENS'
            if change=='blocked':raw['promptFeedback']={'blockReason':'SAFETY'}
            if change=='duplicate':raw['candidates'][0]['content']['parts']=[{'text':'{"elements":{},"elements":{}}'}]
            a=GeminiExecutor(Wire([raw]),self.config(),self.budget(),self.d/('executor-'+str(n)),state_directory=self.d/('state-'+str(n)))
            with self.assertRaises(Hold):a.call('initial',self.projected)

    def test_reservation_precedes_submission_and_covers_full_output_limit(self):
        budget=self.budget()
        outer=self
        class CheckedWire(Wire):
            def request(self,method,path,data=None,**kw):
                outer.assertGreater(budget.spent(),0)
                return super().request(method,path,data,**kw)
        a=self.executor(CheckedWire([self.response()]),ledger=budget);result=a.call('initial',self.projected)
        from decimal import Decimal
        self.assertGreaterEqual(Decimal(result['maximum_reserved_usd']),Decimal(65536)*15/1000000)

    def test_spend_cap_and_context_failure_make_no_call(self):
        budget=self.budget();budget.reserve('prior',16,'test')
        wire=Wire();a=self.executor(wire,ledger=budget)
        with self.assertRaises(Hold):a.call('initial',self.projected)
        self.assertEqual(wire.calls,[])
        with self.assertRaises(Hold):self.executor(Wire(),{**self.config(),'input_token_limit':1}).call('context',self.projected)


class RetirementTests(B2Fixture):
    def test_no_cli_or_config_can_select_old_executor(self):
        p=parser();choices=p._subparsers._group_actions[0].choices
        self.assertFalse({'agy-run','agy-import','reserve-executor'} & set(choices))
        self.assertFalse((ROOT/'config-examples/agy.json').exists());self.assertFalse((ROOT/'config-examples/isolation.json').exists())
        with self.assertRaises(Hold):AgyExecutor(self.d,{},operator='Will',allow_live=True)
        with self.assertRaises(Hold):AgyExecutor.call(object.__new__(AgyExecutor),'id',{})

    def test_preflight_fails_on_any_nested_retired_reference_before_process_use(self):
        from pubharness.preflight import preflight
        m=deepcopy(self.m);m['standing']['roles']['executor']['settings']='C:/tools/AGY.exe'
        with patch('pubharness.preflight.subprocess.run',side_effect=AssertionError('no subprocess')):
            value=preflight(m,self.g,self.d/'fixture/inputs',self.d,self.budget(),at=instant('2026-12-03T12:00:00Z'))
        self.assertEqual(value['status'],'hold');self.assertEqual(value['checks'][0]['status'],'fail')
        self.assertTrue(legacy_references({'nested':[{'executable':'agy'}]}))

    def test_v03_preflight_has_api_boundary_without_account_or_isolation_gate(self):
        from pubharness.preflight import preflight
        with patch('pubharness.preflight.shutil.which',return_value=None),patch('pubharness.preflight.subprocess.run',side_effect=AssertionError('no local executor process')):
            value=preflight(self.m,self.g,self.d/'fixture/inputs',self.d,self.budget(),at=instant('2026-12-03T12:00:00Z'))
        checks={c['name']:c for c in value['checks']}
        self.assertEqual(checks['B2_text_only_boundary']['status'],'pass')
        self.assertNotIn('credential_separation_subprocess',checks);self.assertEqual(value['provider_calls'],0)

    def test_fixture_is_local_and_does_not_ratify_or_choose_model(self):
        args=parser().parse_args(['--directory',str(self.d/'cli'),'gemini-fixture'])
        value=run(args)
        self.assertEqual(value['model'],'PENDING');self.assertEqual(value['provider_calls'],0)
        marker=read_json(Path(value['fixture'])/'B2-fixture.json')
        self.assertIn('NOT_GRANT_RATIFICATION',marker['kind'])


class CommandTests(B2Fixture):
    def test_offline_configuration_pin_and_changed_settings_hold_actual_route(self):
        from pubharness.gemini_b2 import role_pin
        c=self.config();config=self.d/'chosen-config.json';write_json(config,c)
        result=run(parser().parse_args(['--directory',str(self.d/'cli'),'gemini-config-check','--config',str(config)]))
        self.assertEqual(result['provider_calls'],0);self.assertEqual(result['role_pin'],role_pin(c))
        m=deepcopy(self.m);g=deepcopy(self.g)
        m['kind']='DEVELOPMENT';m['standing']['prohibitions'].remove('no real model calls')
        m['standing']['roles']['executor']=role_pin(c)
        g['standing']=deepcopy(m['standing'])
        f=self.d/'fixture';write_json(f/'manifest-v03.json',m);write_json(f/'grant-TEST.json',g)
        write_json(config,{**c,'temperature':0.5})
        args=parser().parse_args(['--directory',str(self.d/'cli'),'--operator','Will','--allow-live','gemini-draft',
            '--manifest',str(f/'manifest-v03.json'),'--grant',str(f/'grant-TEST.json'),'--request',str(f/'request-v03.DRILL.json'),
            '--support',str(f/'inputs/support.json'),'--inputs',str(f/'inputs'),'--config',str(config),'--id','initial'])
        wire=Wire()
        with patch('phase_b.http_for',return_value=wire):
            with self.assertRaises(Hold):run(args)
        self.assertEqual(wire.calls,[])

    def test_first_fixture_draft_replay_and_one_defect_linked_repair(self):
        from pubharness.executor_b import defect_reference
        root=self.d/'cli';root.mkdir()
        fx=self.budget().fx
        SpendLedger(root/'budget',fx)
        fixture=run(parser().parse_args(['--directory',str(root),'gemini-fixture']))['fixture']
        config=self.d/'gemini.json';write_json(config,self.config())
        wrong=self.output();wrong['elements']['DRILL:email']['payload']['text']+='\n99999'
        wire=Wire([self.response(output=wrong),self.response()])
        real=GeminiExecutor
        def executor(http,c,ledger,d):return real(http,c,ledger,d,state_directory=self.d/'cli-state')
        def args(identifier,*extra):return parser().parse_args(['--directory',str(root),'--operator','Will','--allow-live',
            'gemini-draft','--fixture',fixture,'--config',str(config),'--id',identifier,*extra])
        with patch('phase_b.http_for',return_value=wire),patch('pubharness.gemini_b2.GeminiExecutor',side_effect=executor):
            initial=run(args('initial'))
            failure=next(r for r in initial['checks'] if r['status']!='pass')
            defects=self.d/'defects.json';write_json(defects,[defect_reference(failure)])
            replay=run(args('initial'));self.assertTrue(replay['idempotent'])
            repaired=run(args('repair','--repair-defects',str(defects)))
            self.assertTrue(all(r['status']=='pass' for r in repaired['checks']))
            with self.assertRaises(Hold):run(args('third','--repair-defects',str(defects)))
        self.assertEqual(len(wire.calls),2)
        repair_body=json.loads(wire.calls[1][2]['contents'][0]['parts'][0]['text'])
        self.assertIn('draft_repair',repair_body);self.assertTrue(scan_hygiene(wire.calls[1][2]))
        self.assertNotEqual(initial['checks_receipt'],replay['checks_receipt'])
        self.assertTrue(Path(initial['checks_receipt']).exists())
