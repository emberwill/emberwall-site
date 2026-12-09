from copy import deepcopy
from pathlib import Path
import unittest

from test_b2 import B2Fixture
from pubharness.checks import evaluate
from pubharness.core import ROOT, Hold, digest, file_hash, read_json, write_json
from pubharness.draft_checks import (B5_IDS, B5_VERSION, CLASSIFICATION_CONTRACT,
    CONNECTIVES, RUBRIC_ID, VERSION_GRAMMAR, payload_text, prefixed_versions, trace_check)
from pubharness.drafting import context_from_inputs, model_context, source_record, trace_for_text
from pubharness.exemplars import filter_exemplars
from pubharness.gemini_b2 import build_request, safe_context
from pubharness.pilot_b import build as build_pilot
from pubharness.profiles import EMAIL_FORMAT, email_marker_failures, email_sections
from pubharness.v03_schema import RULE_V03


class Step11Tests(B2Fixture):
    def classification(self, payload):
        return evaluate('C31', {'proposal':payload, 'evidence':self.context['rubric_evidence'],
            'source_format':self.context['source_format']})

    def version_data(self, text='v0.1', source='0.1', traces=None):
        return {'text':text, 'sources':{'manifest':source_record(source,'manifest')},
            'traces':traces if traces is not None else [{'start':1,'end':len(text),
                'source_id':'manifest','source_start':0,'source_end':len(source),'kind':'fact'}],
            'manifest_links':[], 'person_forms':[], 'identity_restrictions':{}, 'person_quote_authority':False}

    def email(self, text):
        payload = {**self.payloads['email'], 'text':text}
        return evaluate('C28', {'payload':payload,'context':self.context,'kind':'DRILL',
            'trace_data':trace_for_text(payload_text(payload),self.context),'element_type':'email'})

    def candidate(self, text, name='renamed.md'):
        return {'path':name,'text':text,'sha256':digest(text.encode())}

    def test_classification_exact_contract_and_missing_rubric_failure(self):
        payload = deepcopy(self.payloads['classification'])
        self.assertEqual('pass',self.classification(payload)['status'])
        del payload['rubric_id']
        result = self.classification(payload)
        self.assertEqual('fail',result['status'])
        self.assertEqual('Missing rubric_id',result['observed']['reason'])
        self.assertEqual(CLASSIFICATION_CONTRACT,result['observed']['classification_contract'])

    def test_wrong_rubric_rule_pair_extra_field_and_numeric_prefix_fail(self):
        for change in ({'rubric_id':'wrong'}, {'rule_id':RUBRIC_ID}, {'leaf':'R2_REVISION'},
                {'deposit_action':'new_version'}, {'version':'v0.1'}, {'extra':'field'}):
            with self.subTest(change=change):
                self.assertEqual('fail',self.classification({**self.payloads['classification'],**change})['status'])

    def test_wire_schema_describes_and_pins_classification_fields(self):
        body,schema,safe = build_request(self.projected,self.config())
        wire = body['generationConfig']['responseSchema']['properties']['elements']['properties']['DRILL:classification']['properties']['payload']
        self.assertEqual(set(self.payloads['classification']),set(wire['required']))
        self.assertEqual([RUBRIC_ID],wire['properties']['rubric_id']['enum'])
        self.assertIn('R1_INITIAL',wire['properties']['rule_id']['enum'])
        self.assertTrue(all(field.get('description') for field in wire['properties'].values()))

    def test_saved_numeric_core_trace_and_complete_prefixed_trace_pass(self):
        self.assertTrue(trace_check(self.version_data())[0])
        data=self.version_data(source='v0.1')
        data['traces'][0].update(start=0,source_end=4)
        self.assertTrue(trace_check(data)[0])
        data=self.version_data('v1.2.3','1.2.3')
        self.assertTrue(trace_check(data)[0])
        self.assertEqual(VERSION_GRAMMAR,trace_check(data)[1]['version_grammar'])

    def test_wrong_prefixed_version_fails_with_or_without_fabricated_trace(self):
        for traces in (None, []):
            data=self.version_data('v0.2','0.1',traces)
            self.assertFalse(trace_check(data)[0])

    def test_permitted_version_without_trace_stays_unknown(self):
        self.assertIsNone(trace_check(self.version_data(traces=[]))[0])

    def test_partial_version_source_and_partial_output_trace_fail(self):
        data=self.version_data(source='0.1.2')
        data['traces'][0]['source_end']=3
        self.assertFalse(trace_check(data)[0])
        data=self.version_data()
        data['traces'][0].update(start=1,end=2,source_end=1)
        self.assertFalse(trace_check(data)[0])

    def test_version_trace_changed_source_hash_or_role_fails(self):
        data=self.version_data()
        data['sources']['manifest']['sha256']='0'*64
        self.assertFalse(trace_check(data)[0])
        data=self.version_data()
        data['sources']['manifest']['role']='exemplar'
        self.assertFalse(trace_check(data)[0])

    def test_invalid_fragments_identifiers_urls_and_dois_get_no_version_exemption(self):
        for text in ('v0','v0.1.2.3','v0.1x','item_v0.1','av0.1',
                'https://example.invalid/v0.1','10.5281/v0.1'):
            with self.subTest(text=text):
                self.assertEqual([],prefixed_versions(text))
        self.assertEqual(['v0.1'],[m.group() for m in prefixed_versions('version v0.1.')])
        self.assertIsNone(trace_check(self.version_data('v0','0.1',[]))[0])

    def test_connective_inventory_matches_pre_b5_hash(self):
        old=read_json(ROOT/'records/phase-b2/step11-checks-20261204/original-context-audit.json')
        hashes=[r['observed']['lexicon_sha256'] for r in old['original_check_summary'] if r['check_id']=='C32']
        self.assertTrue(hashes)
        self.assertTrue(all(value==digest(sorted(CONNECTIVES)) for value in hashes))
        self.assertNotIn('v0',CONNECTIVES)

    def test_plain_email_keeps_passing_and_heading_has_specific_failure(self):
        text=self.payloads['email']['text']
        self.assertEqual('pass',self.email(text)['status'])
        heading=text.replace('New this week: **Assuring the Reading**','## New this week\n\nAssuring the Reading')
        result=self.email(heading)
        self.assertEqual('fail',result['status'])
        self.assertIn("section marker format differs from exemplar: '## New this week'",result['observed']['failures'])

    def test_decorated_marker_alongside_valid_marker_and_missing_section_fail(self):
        text=self.payloads['email']['text']
        for marker in ('## New this week','**Updated:** title','> Earlier notes: text','  Next, planned for a date',
                'New this week','New this week, **Assuring the Reading**','Updated: **Title**'):
            with self.subTest(marker=marker):
                self.assertTrue(email_marker_failures(marker))
                self.assertEqual('fail',self.email(text+'\n'+marker)['status'])
        self.assertEqual('fail',self.email(text.replace('New this week:','New:'))['status'])
        self.assertRaises(ValueError,email_sections,text+'\nNew this week: duplicate')

    def test_exact_email_format_reaches_wire_without_email_voice_example(self):
        body,_,safe=build_request(self.projected,self.config())
        self.assertEqual(EMAIL_FORMAT,safe['approved_structure']['email_section_format'])
        self.assertIn('New this week: **<approved title>**',body['contents'][0]['parts'][0]['text'])
        self.assertTrue(all('New this week:' not in e['text'] for e in safe['voice_exemplars']))

    def test_fixture_excludes_same_work_and_keeps_confirmed_other_works(self):
        manifest=self.m['variables']['finalized_artifact']['support_manifest']
        paths=[entry['path'] for entry in manifest if entry['role']=='exemplar']
        self.assertTrue(paths)
        self.assertFalse(any('email-run0' in path or 'zenodo-assuring-the-reading' in path for path in paths))
        self.assertTrue(any('zenodo-what-the-grant-left-out' in path for path in paths))
        provenance=read_json(self.d/'fixture/fixture-v03-provenance.json')
        self.assertEqual(2,len(provenance['voice_exemplar_exclusions']))

    def test_identity_exclusion_survives_rename_versions_combined_email_and_predecessor(self):
        candidates=[self.candidate('---\nnote: Assuring the Reading v0.9\n---\nold description'),
            self.candidate('---\nnote: A combined issue\n---\n[Note](/notes/assuring-the-reading/)'),
            self.candidate('---\nwork_id: previous-work\n---\nold description'),
            self.candidate('---\nconcept_doi: 10.5281/zenodo.12345\n---\nold description'),
            self.candidate('---\nnote: What the Grant Left Out\n---\nother work')]
        kept,excluded=filter_exemplars(candidates,['Assuring the Reading','assuring-the-reading','previous-work','10.5281/zenodo.12345'])
        self.assertEqual([candidates[-1]],kept)
        self.assertEqual(4,len(excluded))

    def test_occurrence_context_excludes_same_work_support_and_records_reason(self):
        path=self.d/'fixture/inputs/renamed.md'
        path.write_text('---\nnote: Assuring the Reading v0.0\n---\nold approved output',encoding='utf-8')
        manifest=deepcopy(self.m)
        manifest['variables']['finalized_artifact']['support_manifest'].append({
            'path':'renamed.md','sha256':file_hash(path),'role':'exemplar','model_context':True})
        context=context_from_inputs(manifest,self.d/'fixture/inputs',self.support)
        self.assertFalse(any(e['path']=='renamed.md' for e in context['voice_exemplars']))
        self.assertEqual('same-work approved output excluded',context['exemplar_exclusions'][0]['reason'])

    def test_unidentified_exemplar_excluded_and_projection_reinsertion_held(self):
        candidate=self.candidate('unidentified approved output')
        self.assertEqual([],filter_exemplars([candidate],['Assuring the Reading'])[0])
        candidate=self.candidate('---\nnote: Assuring the Reading\n---\nold approved output')
        context=deepcopy(self.context)
        context['voice_exemplars']=[candidate]
        self.assertRaises(Hold,model_context,self.m,context,[candidate])
        projected=deepcopy(self.projected)
        projected['voice_exemplars']=[candidate]
        self.assertRaises(Hold,safe_context,projected)

    def test_pilot_packet_excludes_both_current_works_and_logs_all_exclusions(self):
        value=build_pilot(self.d/'pilot')
        packet=read_json(self.d/'pilot/annotation-packet.json')
        self.assertEqual([],packet['voice_exemplars'])
        self.assertEqual(3,len(value['voice_exemplar_exclusions']))

    def test_only_revised_checks_receive_b5_receipt_version(self):
        from pubharness.email_subject import B6_VERSION
        for number in range(28,35):
            cid='C'+str(number)
            receipt=evaluate(cid,None)
            self.assertEqual(B6_VERSION if cid == 'C28' else B5_VERSION if cid in B5_IDS else RULE_V03,receipt['rule_version'])


if __name__=='__main__':
    unittest.main()
