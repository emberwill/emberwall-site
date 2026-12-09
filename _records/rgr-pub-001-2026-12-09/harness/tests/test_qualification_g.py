from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from pubharness.core import ROOT, Hold, canonical, digest, file_hash, read_json, write_json
from pubharness import annotation_g as g
from pubharness import qualification_g as q


def good(contract):
    data={'schema_version':g.VERSION,'elements':[{'element_id':eid,'initial_material_correction':'no',
        'category':'none','material':'no','uncertainty':'no','source_spans':[],
        'reason':'No correction found against supplied source.'} for eid in contract['element_ids']]}
    a=data['elements'][0];a.update(initial_material_correction='yes',category='overclaim',material='yes',
        reason='Second history favors the 21st but does not establish certainty.',
        source_spans=[{'source_id':'note-0','line_start':92,'line_end':92}])
    b=next(r for r in data['elements'] if r['element_id']=='PRACTICE:which-saturday:zenodo')
    b.update(initial_material_correction='yes',category='overclaim',material='yes',
        reason='Four days after sending does not establish late receipt or when Noor first read it.',
        source_spans=[{'source_id':'note-1','line_start':36,'line_end':36}])
    return data


def capture(raw,error=None,status=200):
    return {'wire':canonical(raw),'http_status':status,'provider_request_id':'request-test','error_type':error,
            'elapsed_seconds':1,'started_at':'2026-12-07T18:00:00Z','ended_at':'2026-12-07T18:00:01Z',
            'timeout_seconds':600,'submissions':1}


class QualificationGTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cs,cls.bar=g.frozen();cls.contract=g.render()

    def reviews(self):
        return {a['element_id']:{'correct_problem':True,'reason':'Returned rationale identifies the registered problem.'}
                for a in self.bar['positive_anchors']}

    def test_exact_four_models_pins_order_and_common_source_only_content(self):
        c=self.contract
        self.assertEqual([v[1] for v in g.PINS],[v['exact_requested_model_id'] for v in self.cs])
        self.assertEqual(53675,c['message_utf8_bytes'])
        self.assertEqual('f092aee2606f10e18e0ae1f20d406b7d34813e8d8ca6fb47309c6c747106c5c3',c['messages_sha256'])
        user=g.strict_json(c['messages'][1]['content'])
        self.assertEqual(10,len(user['elements']))
        self.assertNotIn(g.BANSAL,[r['element_id'] for r in user['elements']])
        original=read_json(g.PILOT/'annotation-packet.json')
        for sid,source in user['source_evidence'].items():
            text='\n'.join(line.split('|',1)[1] for line in source['text'].split('\n'))
            self.assertEqual(original['source_evidence'][sid]['text'],text)
        self.assertNotIn('positive_anchors',canonical(c['messages']).decode())

    def test_exact_envelopes_schema_and_no_tools(self):
        for c in self.cs:
            plan=g.request(c,self.contract);b=plan['body']
            self.assertEqual(600,plan['timeout_seconds'])
            self.assertLess(plan['body_utf8_bytes']+4096,65536)
            self.assertNotIn('tools',b);self.assertFalse(b['stream'])
            if c['run_order']==1:
                self.assertEqual({'effort':'high'},b['reasoning']);self.assertFalse(b['store'])
                self.assertNotIn('temperature',b);self.assertTrue(b['text']['format']['strict'])
            elif c['run_order'] in (2,3):
                self.assertEqual(42,b['random_seed']);self.assertEqual('json_schema',b['response_format']['type'])
                self.assertTrue(b['response_format']['json_schema']['strict'])
            else:
                self.assertEqual('json_object',b['response_format']['type'])
                self.assertEqual(8192,b['thinking']['token_budget']);self.assertIn('schema',b['response_format'])

    def test_changed_model_setting_route_and_fifth_candidate_rejected(self):
        for k,v in [('exact_requested_model_id','latest'),('endpoint','https://example.com'),('settings_proposed',{})]:
            c=deepcopy(self.cs[0]);c[k]=v
            with self.subTest(k=k),self.assertRaises(Hold):g.request(c,self.contract)

    def test_valid_contract_passes_and_both_categories_are_preserved(self):
        labels=good(self.contract)
        for category in ('overclaim','factual'):
            labels['elements'][0]['category']=category
            result=g.qualify(g.validate_response(canonical(labels).decode(),self.contract),self.reviews())
            self.assertTrue(result['passed']);self.assertEqual(category,result['anchors'][0]['returned_category'])
            self.assertEqual('overclaim',result['anchors'][0]['human_category'])

    def test_right_flags_with_wrong_problem_or_source_do_not_pass(self):
        labels=good(self.contract);reviews=self.reviews()
        reviews['PRACTICE:email']['correct_problem']=False
        self.assertFalse(g.qualify(labels,reviews)['passed'])
        labels['elements'][0]['source_spans'][0]['line_start']=91
        labels['elements'][0]['source_spans'][0]['line_end']=91
        self.assertFalse(g.qualify(labels,self.reviews())['passed'])

    def test_any_other_category_fails_anchor(self):
        for category in ('none','voice','placement','version','preference','unknown'):
            labels=good(self.contract);labels['elements'][0]['category']=category
            self.assertFalse(g.qualify(labels,self.reviews())['passed'])

    def test_single_unsupported_material_flag_fails_and_unknown_is_not_agreement(self):
        labels=good(self.contract);row=labels['elements'][1]
        row.update(material='yes',initial_material_correction='yes',category='factual')
        value=g.qualify(labels,self.reviews())
        self.assertFalse(value['passed']);self.assertEqual([row['element_id']],value['unsupported_material_flags'])
        row.update(material='unknown',initial_material_correction='unknown',category='unknown')
        value=g.qualify(labels,self.reviews())
        self.assertTrue(value['passed']);self.assertIn(row['element_id'],value['negative_control_unknowns'])

    def test_client_enforces_ids_order_fields_types_and_consistency(self):
        base=good(self.contract)
        changes=[lambda x:x['elements'].pop(),lambda x:x['elements'].reverse(),
                 lambda x:x['elements'][0].update(extra='bad'),
                 lambda x:x['elements'][0].update(material='no'),
                 lambda x:x['elements'][0].update(category='none'),
                 lambda x:x['elements'][0].update(uncertainty=True)]
        for change in changes:
            data=deepcopy(base);change(data)
            with self.subTest(change=change),self.assertRaises(Hold):g.validate_response(canonical(data).decode(),self.contract)

    def test_client_enforces_word_ascii_source_line_reference_limits(self):
        changes=[{'reason':'word '*17},{'reason':'x'*97},{'reason':'Curly \u201creason\u201d'},
                 {'source_spans':[{'source_id':'note-0','line_start':1,'line_end':9}]},
                 {'source_spans':[{'source_id':'note-0','line_start':True,'line_end':1}]},
                 {'source_spans':[{'source_id':'wrong','line_start':1,'line_end':1}]},
                 {'source_spans':[{'source_id':'note-0','line_start':1,'line_end':1}]*3}]
        for change in changes:
            data=good(self.contract);data['elements'][0].update(change)
            with self.subTest(change=change),self.assertRaises(Hold):g.validate_response(canonical(data).decode(),self.contract)

    def test_duplicate_keys_nonfinite_and_schema_downgrade_hold(self):
        for text in ('{"schema_version":"x","schema_version":"y","elements":[]}',
                     '{"schema_version":"x","elements":NaN}', '{"elements":[]}'):
            with self.assertRaises(Hold):g.validate_response(text,self.contract)

    def test_all_some_none_passers_and_independence_before_cost(self):
        def rs(ids):return [{'candidate_id':c['candidate_id'],'passed':c['candidate_id'] in ids} for c in self.cs]
        self.assertEqual('human-only',g.select(rs([]))['scoring_mode'])
        self.assertEqual('openai-sol61',g.select(rs(['openai-sol61']))['selected_candidate'])
        self.assertEqual('cohere-commandaplus',g.select(rs([c['candidate_id'] for c in self.cs]))['selected_candidate'])
        self.assertEqual('mistral-deepseek41',g.select(rs(['mistral-glm54','mistral-deepseek41','openai-sol61']))['selected_candidate'])
        with self.assertRaises(Hold):g.select(rs([])[:-1])

    def test_tied_cost_uses_data_terms_before_lexical_name(self):
        cs=deepcopy(self.cs)
        for c in cs:c['cost_tiebreak_reference_USD']='1'
        rs=[{'candidate_id':c['candidate_id'],'passed':c['run_order'] in (2,3)} for c in cs]
        with patch.object(g,'frozen',return_value=(cs,self.bar)):
            self.assertEqual('mistral-glm54',g.select(rs)['selected_candidate'])

    def test_account_missing_is_zero_generation_and_deepseek_exception_is_narrow(self):
        ex=Mock()
        for c in self.cs:
            r=q.preflight(c,{},ex)
            self.assertFalse(r['eligible']);self.assertEqual(0,r['generation_submissions'])
        ex.assert_not_called()
        confirmations={'deepseek_exception_by_will':True}
        with patch.object(q,'_credential',return_value='secret-not-logged'):
            ex.return_value=capture({'data':[{'id':self.cs[2]['exact_requested_model_id']}]})
            self.assertTrue(q.preflight(self.cs[2],confirmations,ex)['eligible'])
            self.assertFalse(q.preflight(self.cs[1],confirmations,ex)['eligible'])

    def test_wrong_metadata_identity_never_substitutes(self):
        with patch.object(q,'_credential',return_value='secret'):
            value=q.preflight(self.cs[0],{'openai_no_training_opt_in_off':True},
                              lambda *a:capture({'id':'different'}))
        self.assertEqual('not-run-exact-model-unavailable',value['status'])

    def test_transport_rejects_unregistered_routes_and_changed_body_before_key_read(self):
        with patch.object(q,'_credential') as key:
            with self.assertRaises(Hold):q._exchange(self.cs[0],'POST','https://api.openai.com/v1/chat/completions',{})
            with self.assertRaises(Hold):q._exchange(self.cs[0],'POST',self.cs[0]['endpoint'],{})
            key.assert_not_called()

    def test_normalization_all_three_envelopes_and_identity_gate(self):
        text=canonical(good(self.contract)).decode()
        examples=[{'model':self.cs[0]['exact_requested_model_id'],'status':'completed','output':[{'content':[{'type':'output_text','text':text}]}],
                   'usage':{'input_tokens':13000,'output_tokens':1400}},
                  {'model':self.cs[1]['exact_requested_model_id'],'choices':[{'finish_reason':'stop','message':{'content':text}}],
                   'usage':{'prompt_tokens':13000,'completion_tokens':1400}},
                  {'finish_reason':'COMPLETE','message':{'content':[{'type':'text','text':text}]},
                   'usage':{'tokens':{'input_tokens':13000,'output_tokens':1400}}}]
        for c,r in zip((self.cs[0],self.cs[1],self.cs[3]),examples):
            n=q.normalize(c,r);self.assertTrue(n['complete']);self.assertTrue(n['accounting_valid'])
            self.assertEqual(text,n['text'])
        with self.assertRaises(Hold):q.normalize(self.cs[0],dict(examples[0],model='wrong'))

    def test_refusal_truncation_and_missing_usage_never_accepted(self):
        r={'model':self.cs[0]['exact_requested_model_id'],'status':'incomplete','output':[],
           'usage':{'input_tokens':13000,'output_tokens':16384}}
        self.assertFalse(q.normalize(self.cs[0],r)['complete'])
        r.update(status='completed',usage={})
        self.assertFalse(q.normalize(self.cs[0],r)['accounting_valid'])

    def test_external_closure_references_all11_and_excludes_only_bansal(self):
        binding=q.closure_reference(self.contract)
        self.assertEqual(11,len(binding['original_element_ids']))
        self.assertEqual(10,len(binding['eligible_element_ids']))
        self.assertEqual([g.BANSAL],binding['excluded_human_only'])
        with patch.object(q,'file_hash',return_value='0'*64),self.assertRaises(Hold):q.closure_reference(self.contract)

    def test_one_use_failure_retains_raw_diagnostics_and_never_resubmits(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            d=Path(tmp);binding=q.closure_reference(self.contract)
            write_json(d/'closure-reference.json',binding)
            plans=[g.request(c,self.contract) for c in self.cs]
            batch={'plans':[{k:v for k,v in p.items() if k!='body'} for p in plans],
                   'preflights':[{'eligible':True} for c in self.cs],
                   'closure_reference_sha256':digest(binding)}
            write_json(d/'batch-plan.json',batch)
            write_json(d/'requests/openai-sol61.json',plans[0])
            ledger=Mock();ledger.path=d/'spend.jsonl'
            from pubharness.core import append
            append(ledger.path,{'action_id':'G:openai-sol61'})
            ex=Mock(return_value=capture({'error':{'message':'provider diagnostic retained'}},'HTTPStatusError',400))
            with patch.object(q,'budget',return_value=ledger),patch.object(q,'WORKSPACE',d):
                result=q.run_one(d,'openai-sol61',ex)
                with self.assertRaises(Hold):q.run_one(d,'openai-sol61',ex)
            self.assertEqual(1,ex.call_count);self.assertEqual(1,result['generation_submissions'])
            self.assertGreater(result['diagnostics']['received_bytes'],0)
            self.assertNotIn('provider diagnostic',canonical(result).decode())
            raw=q.unseal(d,'openai-sol61')
            self.assertTrue(raw['wire_base64'])
            write_json(d/'closure-reference.json',dict(binding,eligible_element_ids=[]))
            with self.assertRaises(Hold):q.unseal(d,'openai-sol61')

    def test_preflight_skip_zero_calls_and_order_required(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            d=Path(tmp);binding=q.closure_reference(self.contract)
            write_json(d/'closure-reference.json',binding)
            plans=[g.request(c,self.contract) for c in self.cs]
            write_json(d/'batch-plan.json',{'plans':[{k:v for k,v in p.items() if k!='body'} for p in plans],
                'preflights':[{'eligible':False,'status':'not-run-account'}]*4,'closure_reference_sha256':digest(binding)})
            for c,p in zip(self.cs,plans):write_json(d/'requests'/(c['candidate_id']+'.json'),p)
            ex=Mock()
            with patch.object(q,'WORKSPACE',d):
                with self.assertRaises(Hold):q.run_one(d,self.cs[1]['candidate_id'],ex)
                result=q.run_one(d,self.cs[0]['candidate_id'],ex)
            self.assertEqual(0,result['generation_submissions']);ex.assert_not_called()

    def test_transport_timeout_is_narrow_and_never_retries_or_logs_key(self):
        response=Mock();response.status=400;response.getheader.return_value='request-id'
        response.read1.side_effect=[b'{"error":"diagnostic"}',b'']
        connection=Mock();connection.getresponse.return_value=response
        with patch.object(q,'_credential',return_value='SYNTHETIC-SECRET'),patch.object(q.http.client,'HTTPSConnection',return_value=connection) as factory:
            plan=g.request(self.cs[0],self.contract)
            result=q._exchange(self.cs[0],'POST',self.cs[0]['endpoint'],plan['body'])
            self.assertEqual(600,factory.call_args.kwargs['timeout'])
            self.assertEqual(1,connection.request.call_count)
            self.assertNotIn('SYNTHETIC-SECRET',str(result))
            response.read1.side_effect=[b'{}',b'']
            q._exchange(self.cs[0],'GET',q.metadata_url(self.cs[0]))
            self.assertEqual(120,factory.call_args.kwargs['timeout'])

    def test_freeze_all_four_plans_reserves_before_any_generation(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            d=Path(tmp);ledger=Mock();parent=d/'carry-forward.json';write_json(parent,{'prior':'retained'})
            flights=[{'candidate_id':c['candidate_id'],'eligible':True} for c in self.cs]
            with patch.object(q,'budget',return_value=ledger),patch.object(q,'SHARED_BUDGET',d),patch.object(q,'WORKSPACE',d):
                q.freeze(d,flights,{'confirmed':True})
            self.assertEqual(4,ledger.reserve.call_count)
            self.assertEqual(4,len(list((d/'requests').glob('*.json'))))
            batch=read_json(d/'batch-plan.json')
            self.assertEqual(4,len(batch['plans']))
            self.assertTrue(all('body' not in p for p in batch['plans']))
            self.assertFalse((d/'outcomes').exists())
            self.assertFalse((d/'attempts').exists())

    def test_truncated_content_retains_numeric_diagnostics_and_seal(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            d=Path(tmp);binding=q.closure_reference(self.contract)
            write_json(d/'closure-reference.json',binding)
            plans=[g.request(c,self.contract) for c in self.cs]
            write_json(d/'batch-plan.json',{'plans':[{k:v for k,v in p.items() if k!='body'} for p in plans],
                'preflights':[{'eligible':True}]*4,'closure_reference_sha256':digest(binding)})
            write_json(d/'requests/openai-sol61.json',plans[0])
            ledger=Mock();ledger.path=d/'spend.jsonl'
            from pubharness.core import append
            append(ledger.path,{'action_id':'G:openai-sol61'})
            raw={'model':self.cs[0]['exact_requested_model_id'],'status':'incomplete',
                 'output':[{'content':[{'type':'output_text','text':'{"elements":['}]}],
                 'usage':{'input_tokens':13000,'output_tokens':16384}}
            with patch.object(q,'budget',return_value=ledger),patch.object(q,'WORKSPACE',d):
                value=q.run_one(d,'openai-sol61',lambda *a:capture(raw))
            self.assertFalse(value['diagnostics']['structural_ok'])
            self.assertEqual(13,value['diagnostics']['visible_characters'])
            self.assertTrue(q.unseal(d,'openai-sol61')['normalized_text'])

    def test_carry_forward_includes_all_old_reservations_without_editing_q01(self):
        original=ROOT/'work/will-qualification-q01/budget/spend.jsonl'
        before=file_hash(original)
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            with patch.object(q,'SHARED_BUDGET',Path(tmp)):
                ledger=q.budget()
                old=ledger.spent()
                self.assertGreater(old,0)
                ledger.reserve('synthetic-test',1,'G-test')
                self.assertGreater(q.budget().spent(),old)
                with self.assertRaises(Hold):ledger.reserve('over-cap',25,'G-test')
        self.assertEqual(before,file_hash(original))

    def test_new_directory_cannot_mint_new_attempts(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            with self.assertRaises(Hold):q.freeze(Path(tmp),[],{})
            with self.assertRaises(Hold):q.run_one(Path(tmp),'openai-sol61',Mock())

    def test_metadata_is_independent_but_does_not_confirm_account_terms(self):
        ex=Mock(return_value=capture({'id':self.cs[0]['exact_requested_model_id']}))
        with patch.object(q,'_credential',return_value='synthetic'):
            metadata=q.metadata_readiness(self.cs[0],ex)
        self.assertTrue(metadata['model_access_verified'])
        self.assertNotIn('terms_confirmed',metadata)
        self.assertFalse(q.preflight(self.cs[0],{},metadata=metadata)['eligible'])
        self.assertTrue(q.preflight(self.cs[0],{'openai_no_training_opt_in_off':True},metadata=metadata)['eligible'])
