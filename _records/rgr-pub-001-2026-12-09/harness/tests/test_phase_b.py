from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pubharness.core import ROOT, Hold, digest, git, instant, read_json, rows, write_json
from pubharness.adapters import Ambiguous, formation_review_v03, MockModelAdapter
from pubharness.transport_b import HTTP, Intent, Zenodo, Buttondown, adopt, credential_status, zenodo_evidence, buttondown_evidence, NoRedirect, ALL_SUBSCRIBERS_FILTERS, metadata_matches
from pubharness.models_b import MistralFormation, OllamaAnnotation, input_bound, positive_annotation
from pubharness.ledger import SpendLedger
from pubharness.git_b import QualificationGit
from pubharness.bibliography_b import import_bibliography
from pubharness.inbox_b import SMTPInbox
from pubharness.executor_b import AgyExecutor, import_handoff
from pubharness.development_v03 import prepare, ScriptedExecutor
from pubharness.drafting import context_from_inputs, trace_for_text
from pubharness.review import ReviewStore
from pubharness.outcomes_v03 import annotator_packet
from phase_b import clock_confirmation, chain_check, parser, run


class Wire:
    def __init__(self, responses=(), base='https://sandbox.zenodo.org'):
        self.responses, self.calls, self.base = list(responses), [], base

    def request(self, method, path, data=None, **kwargs):
        self.calls.append((method, path, data, kwargs))
        if not self.responses:
            raise AssertionError('Unexpected mock call')
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return deepcopy(value)


class Fixture(unittest.TestCase):
    def setUp(self):
        (ROOT / 'work/test-temp').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'work/test-temp')
        self.d = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def json(self, name, value):
        path = self.d / name
        write_json(path, value)
        return path


class TransportTests(Fixture):
    def test_explicit_operator_required(self):
        for kwargs in ({}, {'operator':'Will'}, {'allow_live':True}):
            with self.assertRaises(Hold):
                HTTP('https://sandbox.zenodo.org', **kwargs)

    def test_bad_origins_and_redirects(self):
        for base in ('https://evil.example', 'https://zenodo.org@evil.example', 'http://zenodo.org',
                     'https://zenodo.org/?access_token=x', 'http://localhost:11434', 'https://zenodo.org:1234'):
            with self.assertRaises(Hold):
                HTTP(base, operator='Will', allow_live=True)
        self.assertIsNone(NoRedirect().redirect_request(None))

    def test_controlled_writes_blocked_before_network(self):
        z = HTTP('https://zenodo.org', operator='Will', allow_live=True)
        b = HTTP('https://api.buttondown.com', operator='Will', allow_live=True)
        for method, path, data in [('POST','/api/deposit/depositions',{}), ('PUT','/api/files/x',b'x')]:
            with self.assertRaises(Hold):
                z.request(method,path,data)
        for path, data in [('/v1/emails/x/send',{}),('/v1/emails',{'status':'sent'}),('/v1/emails',{'status':'draft','archival_mode':'enabled'})]:
            with self.assertRaises(Hold):
                b.request('POST',path,data)

    def test_keys_only_presence_not_values(self):
        with patch.dict(os.environ, {'MISTRAL_API_KEY':'FAKE_TEST_ONLY'}):
            status = credential_status()
        self.assertEqual(status['MISTRAL_API_KEY'], 'set')
        self.assertNotIn('FAKE_TEST_ONLY', json.dumps(status))

    def test_malformed_response_is_uncertain(self):
        h = HTTP('https://zenodo.org', operator='Will', allow_live=True)
        response = SimpleNamespace(read=lambda n:b'not json')
        class Opener:
            def open(self,*a,**k):
                from contextlib import nullcontext
                return nullcontext(response)
        h.opener = Opener()
        with self.assertRaises(Ambiguous):
            h.request('GET','/api/deposit/depositions')

    def test_intent_fsync_before_submit_and_no_duplicate_on_restart(self):
        calls = []
        def submit():
            self.assertEqual(rows(self.d/'x.jsonl')[0]['phase'],'intent')
            calls.append(1)
            raise Ambiguous('lost')
        with self.assertRaises(Ambiguous):
            Intent(self.d,'x',{'body':'a'}).run(submit,lambda p:None)
        result = Intent(self.d,'x',{'body':'a'}).run(submit,lambda p:{'state':'observed'})
        self.assertEqual(result['state'],'observed')
        self.assertEqual(len(calls),1)
        with self.assertRaises(Hold):
            Intent(self.d,'x',{'body':'b'}).run(submit,lambda p:None)

    def test_stale_lock_requires_inspection(self):
        (self.d/'x-lock').mkdir()
        (self.d/'x-lock/.lock').write_text('stopped-process')
        with self.assertRaises(Hold):
            Intent(self.d,'x',{}).run(lambda:None,lambda p:None)

    def test_zenodo_draft_and_idempotence(self):
        m={'title':'RGR-QUAL-z','description':'test'}
        raw={'id':10,'metadata':m,'submitted':False,'state':'unsubmitted','files':[]}
        wire=Wire([raw,raw])
        z=Zenodo(wire)
        self.assertEqual(z.draft(self.d,'z',m)['state'],'draft')
        z.draft(self.d,'z',m)
        self.assertEqual([c[0] for c in wire.calls],['POST','GET'])

    def test_zenodo_reserved_doi_response_is_normalized(self):
        m={'title':'RGR-QUAL-z','prereserve_doi':True}
        raw={'id':10,'metadata':{'title':'RGR-QUAL-z','prereserve_doi':{'doi':'10.5072/test','recid':10}},'submitted':False,'state':'unsubmitted'}
        result=Zenodo(Wire([raw])).draft(self.d,'z',m)
        self.assertEqual(result['doi'],'10.5072/test')
        self.assertFalse(metadata_matches({'metadata':{'title':'changed'}},m))

    def test_zenodo_unknown_create_holds_then_operator_adopts(self):
        m={'title':'RGR-QUAL-z'}
        wire=Wire([Ambiguous('lost')])
        z=Zenodo(wire)
        with self.assertRaises(Ambiguous):z.draft(self.d,'z',m)
        with self.assertRaises(Hold):z.draft(self.d,'z',m)
        obs=zenodo_evidence({'id':10,'metadata':m,'submitted':False,'state':'unsubmitted'})
        adopt(self.d,'z','10',obs)
        wire.responses=[{'id':10,'metadata':m,'submitted':False,'state':'unsubmitted'}]
        self.assertEqual(z.draft(self.d,'z',m)['id'],'10')
        self.assertEqual(len([c for c in wire.calls if c[0]=='POST']),1)

    def test_zenodo_upload_rejects_external_bucket_and_production(self):
        z=Zenodo(Wire([{'submitted':False,'state':'unsubmitted','links':{'bucket':'https://evil.example/api/files/a'}}]))
        with self.assertRaises(Hold):z.upload('10','qualification.pdf',b'%PDF-test')
        with self.assertRaises(Hold):Zenodo(Wire(base='https://zenodo.org')).publish('10')

    def test_operator_sandbox_cli_create_upload_publish_replay(self):
        metadata={'title':'RGR-QUAL-zenodo-q01','description':'exact'}
        path=self.json('metadata.json',metadata);pdf=self.d/'test.pdf';pdf.write_bytes(b'%PDF-test-bytes')
        draft={'id':10,'metadata':{**metadata,'doi':'10.5072/test'},'submitted':False,'state':'unsubmitted',
               'files':[{'filename':'qualification.pdf','filesize':len(pdf.read_bytes())}],
               'links':{'bucket':'https://sandbox.zenodo.org/api/files/abc-123'}}
        published={**draft,'state':'done','submitted':True}
        wire=Wire([draft,draft,draft,{},draft,pdf.read_bytes(),draft,draft,{},published,published,pdf.read_bytes(),published,published,pdf.read_bytes()])
        def args(*items):return parser().parse_args(['--directory',str(self.d),'--operator','Will','--allow-live',*items])
        with patch('phase_b.http_for',return_value=wire):
            self.assertEqual(run(args('zenodo-create','--id','q01','--metadata',str(path)))['id'],'10')
            self.assertEqual(run(args('zenodo-upload','--id','q01','--pdf',str(pdf)))['state'],'uploaded_verified')
            self.assertEqual(run(args('zenodo-publish','--id','q01'))['state'],'published')
            self.assertEqual(run(args('zenodo-publish','--id','q01'))['state'],'published')
        self.assertEqual(len([c for c in wire.calls if c[0]=='POST' and c[1].endswith('/publish')]),1)

    def test_budget_example_cannot_poison_exchange_baseline(self):
        path=self.json('fx.json',{'cad_per_usd':None})
        args=parser().parse_args(['--directory',str(self.d),'budget-init','--fx',str(path)])
        with self.assertRaises(Hold):run(args)
        self.assertFalse((self.d/'budget/exchange-basis.json').exists())

    def test_zenodo_publish_normalizes_pending_and_published(self):
        m={'title':'RGR-QUAL-z','doi':'10.5072/example'}
        draft={'id':10,'metadata':m,'submitted':False,'state':'unsubmitted'}
        published={**draft,'submitted':True,'state':'done'}
        z=Zenodo(Wire([draft,{},published]))
        self.assertEqual(z.publish('10')['state'],'published')
        self.assertEqual(zenodo_evidence({**draft,'submitted':True,'state':'processing'})['state'],'unknown')

    def test_buttondown_exact_copy_and_mapping(self):
        raw={'id':'uuid','subject':'test','body':'bytes\n','slug':'rgr-qual-b','status':'draft','archival_mode':'disabled','filters':ALL_SUBSCRIBERS_FILTERS}
        wire=Wire([raw,raw],base='https://api.buttondown.com')
        b=Buttondown(wire)
        self.assertEqual(b.draft(self.d,'b','test','bytes\n')['audience'],'all_subscribers')
        b.draft(self.d,'b','test','bytes\n')
        with self.assertRaises(Hold):b.send()
        self.assertEqual([c[0] for c in wire.calls],['POST','GET'])
        self.assertEqual(buttondown_evidence({**raw,'filters':None})['audience'],'unknown')
        self.assertEqual(buttondown_evidence({**raw,'archival_mode':'enabled_for_paid_subscribers'})['archive'],'unknown')

    def test_buttondown_wrong_archive_or_body_holds(self):
        raw={'id':'uuid','subject':'test','body':'changed','slug':'rgr-qual-b','status':'draft','archival_mode':'disabled','filters':ALL_SUBSCRIBERS_FILTERS}
        with self.assertRaises(Hold):Buttondown(Wire([raw])).draft(self.d,'b','test','exact')

    def test_clock_freshness_and_explicit_operator_basis(self):
        at=instant('2026-12-03T16:00:00Z')
        self.assertEqual(clock_confirmation('NRC comparison','2026-12-03T15:59:30Z',60,10,at=at)['halifax'],'2026-12-03T12:00:00-04:00')
        for reference in ('2026-12-03T16:01:00Z','2026-12-03T15:00:00Z'):
            with self.assertRaises(Hold):clock_confirmation('NRC',reference,60,10,at=at)

    def test_chain_order_and_unknown_hold(self):
        def r(state,t,**kw):return {'observed_at':'2026-12-03T16:00:0'+str(t)+'Z','result':{'state':state,**kw}}
        z,g,b=r('published',1),r('merged',2),r('draft',3,archive='hidden',audience='all_subscribers')
        self.assertEqual(chain_check(z,g,b)['state'],'qualification_chain_observed')
        with self.assertRaises(Hold):chain_check(z,r('merged',4),b)
        with self.assertRaises(Hold):chain_check(r('unknown',1),g,b)


class GitTests(Fixture):
    def setup_git(self):
        repo,origin=self.d/'repo',self.d/'origin.git'
        repo.mkdir();origin.mkdir()
        git(repo,'init','-b','main');git(origin,'init','--bare')
        git(repo,'config','user.name','Test');git(repo,'config','user.email','test@invalid.example')
        (repo/'x').write_text('test')
        git(repo,'add','x');git(repo,'commit','-m','initial')
        return repo,origin,git(repo,'rev-parse','HEAD')

    def test_local_bare_cas_and_idempotence(self):
        repo,origin,first=self.setup_git()
        q=QualificationGit(repo,origin,'rgr-qualification/test')
        self.assertIsNone(q.current())
        self.assertEqual(q.push(None,first)['state'],'merged')
        self.assertTrue(q.push(None,first)['idempotent'])
        (repo/'x').write_text('changed');git(repo,'add','x');git(repo,'commit','-m','change')
        second=git(repo,'rev-parse','HEAD')
        with self.assertRaises(Hold):q.push(None,second)
        self.assertEqual(q.push(first,second)['commit'],second)
        with self.assertRaises(Hold):q.push(second,first)

    def test_main_and_remote_authorization(self):
        with self.assertRaises(Hold):QualificationGit(self.d,'https://github.com/test/private.git','main',operator='Will',allow_live=True,private_repo='https://github.com/test/private.git')
        with self.assertRaises(Hold):QualificationGit(self.d,'https://github.com/test/private.git','rgr-qualification/test')

    def test_git_credential_stays_in_scoped_process_header(self):
        calls=[]
        def runner(args,**kwargs):
            calls.append((args,kwargs));return SimpleNamespace(returncode=0,stdout=b'')
        origin='https://github.com/test/private.git'
        q=QualificationGit(self.d,origin,'rgr-qualification/test',operator='Will',allow_live=True,private_repo=origin,runner=runner)
        with patch.dict(os.environ,{'GIT_PUSH_TOKEN':'FAKE_TEST_ONLY'}):self.assertIsNone(q.current())
        args,kw=calls[0]
        self.assertNotIn('FAKE_TEST_ONLY',' '.join(args));self.assertNotIn('GIT_PUSH_TOKEN',kw['env'])
        self.assertEqual(kw['env']['GIT_CONFIG_KEY_0'],'http.'+origin+'.extraHeader')
        self.assertNotIn('GIT_TRACE',kw['env'])


class ModelTests(Fixture):
    def config(self):
        return {'model':'mistral-small-2603','confirmed_by':'Will','price_observed_at':'2026-12-03T16:00:00Z',
                'price_source':'official dated test fixture','terms_evidence':'test only','context_tokens':262144,
                'input_usd_per_million':0.15,'output_usd_per_million':0.6,'max_tokens':4096,'temperature':0,'random_seed':42}

    def budget(self):
        return SpendLedger(self.d/'budget',{'cad_per_usd':1.5,'source':'test FX','observed_at':'2026-12-03T16:00:00Z','wallet_currency':'USD','usage_baseline':'test zero'})

    def response(self,complete=True,finish='stop'):
        return {'id':'generation','model':'mistral-small-2603','choices':[{'finish_reason':finish,'message':{'content':json.dumps({'review_complete':complete,'findings':[]})}}]}

    def test_formation_original_request_budget_and_seal(self):
        request={'original_request':{'sentences':{'R1':'original'}},'pre_review_grant':{'saved':'grant'}}
        wire=Wire([self.response()])
        budget=self.budget()
        a=MistralFormation(wire,self.config(),budget,self.d/'formation')
        result=a.call(request)
        self.assertTrue(result['review_complete'])
        self.assertGreater(budget.spent(),0)
        sent=json.loads(wire.calls[0][2]['messages'][1]['content'])
        self.assertEqual(sent,request)
        self.assertTrue(Path(result['formation_record']['path']).is_file())
        self.assertFalse((self.d/'formation/sealed/shadow/formation-1.json').exists())
        with self.assertRaises(Hold):a.call(request)

    def test_incomplete_two_attempt_cap_and_finish_reason(self):
        wire=Wire([self.response(finish='length'),{**self.response(False),'id':'generation-2'}])
        a=MistralFormation(wire,self.config(),self.budget(),self.d/'formation')
        request={'original_request':{},'pre_review_grant':{}}
        self.assertFalse(a.call(request)['review_complete']);self.assertFalse(a.call(request)['review_complete'])
        with self.assertRaises(Hold):a.call(request)
        self.assertEqual(len(wire.calls),2)

    def test_uncertain_model_charged_and_never_blind_retry(self):
        wire=Wire([Ambiguous('lost')]);budget=self.budget()
        a=MistralFormation(wire,self.config(),budget,self.d/'formation')
        request={'original_request':{},'pre_review_grant':{}}
        with self.assertRaises(Ambiguous):a.call(request)
        spent=budget.spent()
        with self.assertRaises(Hold):a.call(request)
        self.assertEqual(spent,budget.spent())

    def test_model_does_not_submit_when_reservation_reaches_cap(self):
        from decimal import Decimal
        from pubharness.models_b import FORMATION_SYSTEM
        from pubharness.core import canonical
        request={'original_request':{},'pre_review_grant':{}}
        messages=[{'role':'system','content':FORMATION_SYSTEM},{'role':'user','content':canonical(request).decode()}]
        c=self.config()
        amount=(Decimal(input_bound(messages))*Decimal(str(c['input_usd_per_million']))+Decimal(c['max_tokens'])*Decimal(str(c['output_usd_per_million'])))/1000000
        budget=SpendLedger(self.d/'budget',{'cad_per_usd':1,'source':'test','observed_at':'2026-12-03T16:00:00Z','wallet_currency':'USD','usage_baseline':'test zero'})
        budget.reserve('prior',Decimal(25)-amount,'test')
        wire=Wire()
        with self.assertRaises(Hold):MistralFormation(wire,c,budget,self.d/'formation').call(request)
        self.assertEqual(wire.calls,[]);self.assertTrue(budget.status()['halt'])

    def test_model_alias_context_and_price_validation(self):
        for change in ({'model':'mistral-small-latest'},{'input_usd_per_million':-1},{'temperature':1}):
            with self.assertRaises(Hold):MistralFormation(Wire(),{**self.config(),**change},self.budget(),self.d/'formation')
        a=MistralFormation(Wire(),{**self.config(),'context_tokens':1},self.budget(),self.d/'formation')
        with self.assertRaises(Hold):a.call({'original_request':{},'pre_review_grant':{}})

    def test_C34_saved_grant_guard_remains(self):
        m,g,r,s,p=prepare(self.d/'fixture')
        a=MistralFormation(Wire([self.response()]),self.config(),self.budget(),self.d/'formation')
        with self.assertRaises(Hold):formation_review_v03(a,r,g,'0'*64)
        result=formation_review_v03(a,r,g,digest(g))
        self.assertFalse(result['mock_only']);self.assertFalse(result['approval'])

    def qconfig(self):
        return {'model':'qwen3:8b','digest':'a'*64,'quantization':'Q4_K_M','runtime_version':'0.test',
                'num_ctx':32768,'num_predict':4096,'temperature':0,'seed':42,'think':False,
                'template_sha256':digest(b'template'),'template_allowance_verified_by':'Will'}

    def packet(self):
        return {'kind':'DRILL','source_evidence':{'source-1':{'text':'The source.\nSecond line.\n','role':'note',
                'sha256':digest(b'The source.\nSecond line.\n')}},'voice_exemplars':[],'rubric':'test',
                'elements':[{'element_id':'DRILL:one','initial_text':'The source.','handoff_text':'The source.',
                'approved_text':'The source.','unlabeled_review_diff':'','later_observations':[]}], 'masking':'positive'}

    def inspect_responses(self):
        return [{'version':'0.test'},{'models':[{'name':'qwen3:8b','digest':'a'*64}]},
                {'details':{'quantization_level':'Q4_K_M'},'template':'template','model_info':{'qwen3.context_length':40960}}]

    def test_qwen_below_packet_context_rejected_before_any_call(self):
        wire=Wire();a=OllamaAnnotation(wire,{**self.qconfig(),'num_ctx':4096})
        with self.assertRaises(Hold):a.annotate(self.d,'q',self.packet())
        self.assertEqual(wire.calls,[])

    def test_qwen_digest_quantization_runtime_template_drift(self):
        for index,change in [(0,{'version':'changed'}),(1,{'models':[]}),(2,{'details':{},'template':'changed','model_info':{}})]:
            responses=self.inspect_responses();responses[index]=change
            with self.assertRaises(Hold):OllamaAnnotation(Wire(responses),self.qconfig()).inspect()

    def test_qwen_seal_num_ctx_and_no_regeneration(self):
        from pubharness.annotation_f import VERSION
        content=json.dumps({'schema_version':VERSION,'elements':[{'element_id':'DRILL:one',
            'initial_material_correction':'unknown','category':'unknown','material':'unknown','uncertainty':'yes',
            'source_spans':[{'source_id':'source-1','line_start':1,'line_end':1}],'reason':'Evidence requires review.'}]})
        responses=self.inspect_responses()+[{'model':'qwen3:8b','done':True,'done_reason':'stop','prompt_eval_count':200,
                    'message':{'content':content}},
                    {'models':[{'name':'qwen3:8b','digest':'a'*64,'context_length':32768}]}]
        wire=Wire(responses);a=OllamaAnnotation(wire,self.qconfig())
        sealed=a.annotate(self.d,'q',self.packet())
        self.assertTrue(sealed['sealed'])
        sent=next(c[2] for c in wire.calls if c[1]=='/api/chat')
        self.assertEqual(sent['options']['num_ctx'],32768)
        wire.responses=self.inspect_responses()
        self.assertEqual(a.annotate(self.d,'q',self.packet())['sha256'],sealed['sha256'])
        self.assertEqual(len([c for c in wire.calls if c[1]=='/api/chat']),1)

    def test_qwen_wrong_allocated_context_holds(self):
        responses=self.inspect_responses()+[{'model':'qwen3:8b','done':True,'done_reason':'stop','prompt_eval_count':100,
                  'message':{'content':'{"x":1}'}},{'models':[{'name':'qwen3:8b','digest':'a'*64,'context_length':4096}]}]
        with self.assertRaises(Hold):OllamaAnnotation(Wire(responses),self.qconfig()).annotate(self.d,'q',self.packet())

    def test_qwen_exact_token_measurement_and_runtime_mismatch(self):
        from pubharness.annotation_f import render, VERSION
        messages=render(self.packet())['messages']
        c={**self.qconfig(),'num_ctx':8192,'token_measurements':{digest(messages):{'input_tokens':100,
            'model_digest':'a'*64,'template_sha256':digest(b'template'),'tokenizer_evidence_sha256':'b'*64,'confirmed_by':'Will'}}}
        content=json.dumps({'schema_version':VERSION,'elements':[{'element_id':'DRILL:one',
            'initial_material_correction':'unknown','category':'unknown','material':'unknown','uncertainty':'yes',
            'source_spans':[],'reason':'Evidence requires review.'}]})
        raw={'model':'qwen3:8b','done':True,'done_reason':'stop','prompt_eval_count':99,'message':{'content':content}}
        with self.assertRaises(Hold):OllamaAnnotation(Wire(self.inspect_responses()+[raw]),c).annotate(self.d,'q',self.packet())
        raw['prompt_eval_count']=100
        wire=Wire(self.inspect_responses()+[raw,{'models':[{'name':'qwen3:8b','digest':'a'*64,'context_length':8192}]}])
        self.assertTrue(OllamaAnnotation(wire,c).annotate(self.d/'independent-fixture','q2',self.packet())['sealed'])

    def test_positive_annotation_excludes_all_human_fields(self):
        for key in ('will_labels','categories','rulings','overrides','material'):
            p=self.packet();p[key]='secret judgment'
            with self.assertRaises(Hold):positive_annotation(p)
            p=self.packet();p['elements']=[{'element_id':'x',key:'judgment'}]
            with self.assertRaises(Hold):positive_annotation(p)


class BibliographyTests(Fixture):
    def record(self):
        return {'id':'cited','title':'Title','author':[{'family':'Name','given':'A'}], 'issued':{'date-parts':[[2021]]},'DOI':'10.1234/test','URL':'https://doi.org/10.1234/test','container-title':'Venue'}

    def test_metadata_and_provenance_match_support_schema(self):
        source=self.json('csl.json',[self.record()]);note=self.d/'note.qmd';note.write_text('Cites [@cited].')
        result=import_bibliography(source,note,self.d/'bib.json',self.d/'provenance.json','Will CSL export')
        facts=read_json(self.d/'bib.json')['cited'];provenance=read_json(self.d/'provenance.json')['records'][0]
        self.assertEqual(facts['provenance_sha256'],digest(provenance));self.assertEqual(result['sources'],1)
        self.assertEqual(set(facts),{'title','authors','year','venue','doi','url','provenance_sha256'})

    def test_abstract_fulltext_uncited_duplicate_rejected(self):
        note=self.d/'note.qmd';note.write_text('[@cited]')
        for records in ([{**self.record(),'abstract':'prose'}],[{**self.record(),'full_text':'prose'}],
                        [{**self.record(),'id':'other','DOI':'','URL':''}],[self.record(),self.record()]):
            source=self.json('csl.json',records)
            with self.assertRaises(Hold):import_bibliography(source,note,self.d/'bib.json',self.d/'prov.json','export')


class InboxTests(Fixture):
    def test_private_config_boundary(self):
        with self.assertRaises(Hold):SMTPInbox(self.d,self.d/'public.json',operator='Will',allow_live=True)

    def test_ack_distinct_from_human_and_no_second_send(self):
        # Patch only private-config loader; no actual address/key enters this test.
        config={'host':'smtp.gmail.com','port':587,'username':'test@invalid.example','sender':'test@invalid.example','recipient':'test@invalid.example'}
        sent=[]
        class SMTP:
            def __init__(self,*a,**k):pass
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def ehlo(self):pass
            def starttls(self,**kw):pass
            def login(self,*a):pass
            def send_message(self,msg):sent.append(1);return {}
        with patch('pubharness.inbox_b.read_json',return_value=config), patch.dict(os.environ,{'RGR_SMTP_PASSWORD':'FAKE_TEST_ONLY'}):
            a=SMTPInbox(self.d,ROOT/'local-config/not-read.json',operator='Will',allow_live=True,smtp_factory=SMTP)
            alert={k:[] for k in ('message_kinds','options','published_or_sent','withheld_or_unknown','failed_condition','recovery_attempted','evidence_refs')}
            alert.update(decision='test',reply_by='test',incident='test',observed_at='test')
            result=a.deliver(alert,instant('2026-12-03T16:00:00Z'));a.deliver(alert,instant('2026-12-03T16:00:01Z'))
        self.assertEqual(result['human_receipt'],'unknown');self.assertEqual(result['provider_acknowledgement'],'accepted');self.assertEqual(len(sent),1)

    def test_uncertain_smtp_retains_intent_and_never_automatically_resends(self):
        config={'host':'smtp.gmail.com','port':587,'username':'test@invalid.example','sender':'test@invalid.example','recipient':'test@invalid.example'}
        calls=[]
        class SMTP:
            def __init__(self,*a,**k):calls.append(1);raise __import__('smtplib').SMTPServerDisconnected('test only')
        with patch('pubharness.inbox_b.read_json',return_value=config),patch.dict(os.environ,{'RGR_SMTP_PASSWORD':'FAKE_TEST_ONLY'}):
            a=SMTPInbox(self.d,ROOT/'local-config/not-read.json',operator='Will',allow_live=True,smtp_factory=SMTP)
            alert={k:[] for k in ('message_kinds','options','published_or_sent','withheld_or_unknown','failed_condition','recovery_attempted','evidence_refs')}
            alert.update(decision='test',reply_by='test',incident='test',observed_at='test')
            with self.assertRaises(Hold):a.deliver(alert,instant('2026-12-03T16:00:00Z'))
            with self.assertRaises(Hold):a.deliver(alert,instant('2026-12-03T16:00:01Z'))
        self.assertEqual(len(calls),1)


class ExecutorTests(Fixture):
    def pins(self):
        exe=self.d/'agy.exe';exe.write_bytes(b'fake executable never launched')
        evidence=self.json('isolation.json',{'principal':'Will','boundary':'separate-windows-account','account_sid':'S-1-TEST',
            **{k:True for k in ('publisher_tree_denied','publisher_profile_denied','publisher_config_denied','no_publishing_credentials','executor_no_remote','oauth_separate')}})
        return {'executable':str(exe),'executable_sha256':digest(exe.read_bytes()),'version':'1.5.22','model':'gemini-4-neon-high','effort':'high',
                'mode':'default','account_sid':'S-1-TEST','isolation_evidence':str(evidence),'help_sha256':'b'*64,'models_sha256':'c'*64,
                'auth_home':str(self.d/'auth-home'),'backend_pin_status':'alias-unresolved','effective_permission_mode':'request-review'}

    def test_retired_executor_constructor_and_call_cannot_run(self):
        calls=[]
        with self.assertRaises(Hold):
            AgyExecutor(self.d,{},operator='Will',allow_live=True,runner=lambda *a,**k:calls.append(a))
        with self.assertRaises(Hold):
            AgyExecutor.call(object.__new__(AgyExecutor),'initial',{})
        self.assertEqual(calls,[])

    def test_retired_executor_rejects_old_config_without_reading_files(self):
        with patch('pubharness.executor_b.file_hash',side_effect=AssertionError('must never inspect retired runtime')):
            with self.assertRaises(Hold):AgyExecutor(self.d,self.pins(),operator='Will',allow_live=True)

    def test_live_structured_handoff_retains_trace_and_repair_caps(self):
        m,g,r,s,p=prepare(self.d/'fixture');context=context_from_inputs(m,self.d/'fixture/inputs',s)
        store=ReviewStore(self.d/'review',m['variables']['structured_site_update']['elements'],kind='DEVELOPMENT')
        from pubharness.draft_checks import payload_text
        elements=[{'element_id':e['element_id'],'payload':p[e['type']], 'trace_data':trace_for_text(payload_text(p[e['type']]),context)} for e in m['variables']['structured_site_update']['elements']]
        elements[0]['trace_data'] = {**elements[0]['trace_data'], 'traces': []}
        from pubharness.drafting import model_context, check_store
        h={'elements':elements,'provenance':{'model':'gemini-4-neon-high','executor_family':'Gemini','generation_id':'test',
            'prompt_sha256':'a'*64,'settings':{'effort':'high'},'transport_attempts':[{'attempt':1,'status':'returned'}],
            'input_evidence_sha256':digest(model_context(m,context,context['voice_exemplars']))}}
        import_handoff(m,context,store,h)
        with self.assertRaises(Hold):import_handoff(m,context,store,h)
        ref = next(r for r in check_store(m,store,context) if r['status'] != 'pass')
        from pubharness.executor_b import defect_reference
        defects=[defect_reference(ref)]
        import_handoff(m,context,store,h,repair=True,defect_refs=defects)
        with self.assertRaises(Hold):import_handoff(m,context,store,h,repair=True,defect_refs=['C32:x'])
        saved=store.snapshot(next(iter(store.state().values()))['drafts'][0]['revision'])
        self.assertEqual(saved['provenance']['executor_family'],'Gemini')

    def test_production_store_remains_closed(self):
        m,g,r,s,p=prepare(self.d/'fixture')
        store=ReviewStore(self.d/'review',m['variables']['structured_site_update']['elements'],kind='EVALUATION')
        with self.assertRaises(Hold):store.draft('DRILL:email',{}, {})


class PilotTests(Fixture):
    def test_bundle_complete_preserves_sources_and_leaves_scoring_unknown(self):
        from pubharness.pilot_b import build
        result=build(self.d/'pilot')
        self.assertEqual(result['required_elements'],11);self.assertFalse(result['timed_pilot_allowed'])
        scoring=read_json(self.d/'pilot/scoring-template.json')
        self.assertIsNone(scoring['research_minutes']);self.assertEqual(len(scoring['elements']),11)
        self.assertTrue(all(e['initial_material_correction']=='unknown' for e in scoring['elements']))
        with self.assertRaises(Hold):build(self.d/'pilot')

    def test_confirmations_apply_only_adopted_email_bounds(self):
        from pubharness.profiles_b import confirmed_inventory
        value=confirmed_inventory()
        self.assertEqual(value['profiles']['email:Next']['status'],'adopted')
        self.assertEqual('adopted',value['profiles']['email:subject']['status'])
        self.assertEqual('adopted',value['profiles']['zenodo:related_text']['status'])
        self.assertEqual([],value['unconfirmed'])


class ProbeAndRestartTests(Fixture):
    def probe_config(self,data=b'<h1>exact page</h1>'):
        return {'url':'https://emberwall.net/notes/delegation-assurance/','expected_sha256':digest(data),
                'expected_marker':'exact page','purpose':'pages','issue_identity':''}

    def test_public_probe_exact_identity_redirects_and_status_alone(self):
        from pubharness.probe_b import public_probe
        from contextlib import nullcontext
        class Opener:
            def open(self,*a,**k):return nullcontext(SimpleNamespace(status=200,read=lambda n:b'<h1>exact page</h1>'))
        self.assertEqual(public_probe(self.probe_config(),operator='Will',allow_live=True,opener=Opener())['status'],'pass')
        self.assertEqual(public_probe({**self.probe_config(),'expected_sha256':'0'*64},operator='Will',allow_live=True,opener=Opener())['status'],'hold')
        for url in ('https://evil.example/','https://emberwall.net/?key=x','http://emberwall.net/'):
            with self.assertRaises(Hold):public_probe({**self.probe_config(),'url':url},operator='Will',allow_live=True,opener=Opener())

    def test_actual_child_exit_then_same_id_resume_no_duplicate(self):
        from supervised_b import inspect, resume
        d=self.d/'restart'
        child=subprocess.run([__import__('sys').executable,'-B',str(ROOT/'supervised_b.py'),'--directory',str(d),'crash'],capture_output=True,timeout=30)
        self.assertEqual(child.returncode,23)
        state=inspect(d);self.assertEqual(state['mock_remote']['submissions'],1)
        live=lambda *a,**k:SimpleNamespace(returncode=0,stdout=('"python.exe","'+str(state['pid'])+'"').encode())
        with self.assertRaises(Hold):resume(d,state['pid'],'Will',runner=live)
        gone=lambda *a,**k:SimpleNamespace(returncode=0,stdout=b'INFO: No tasks are running')
        result=resume(d,state['pid'],'Will',runner=gone)
        self.assertEqual(result['submissions'],1)
        self.assertEqual(rows(d/'restart-test.jsonl')[-1]['phase'],'reconciled')
        self.assertTrue(list((d/'lock-archive').glob('*.txt')))
