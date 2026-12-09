"""Offline H authorization/transport regressions; every network boundary is mocked."""
from copy import deepcopy
from pathlib import Path
import os
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch
from pubharness.core import ROOT, Hold, canonical, digest, file_hash, read_json, rows, write_json
from pubharness import annotation_g as g
from pubharness import qualification_g as q
from pubharness import qualification_j as h
from test_qualification_g import good, capture


class QualificationJTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp')
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)/'h-slot'
        shared = Path(self.tmp.name)/'shared-budget'; shared.mkdir()
        for name in ('spend.jsonl', 'exchange-basis.json', 'carry-forward.json'):
            shutil.copyfile(q.SHARED_BUDGET/name, shared/name)
        # Tests remain repeatable after the real H reservation: use the frozen G prefix.
        source = h.WORKSPACE/'budget-source.jsonl'
        if source.exists(): shutil.copyfile(source, shared/'spend.jsonl')
        self.enterContext(patch.object(h, 'WORKSPACE', self.d))
        self.enterContext(patch.object(q, 'SHARED_BUDGET', shared))
        self.enterContext(patch.object(h, 'verified'))
        self.key = self.enterContext(patch.object(h, 'persisted_credential', return_value='SYNTHETIC-PERSISTED'))
        self.public = self.enterContext(patch.object(h, 'eligibility', return_value={
            'model': 'gpt-6.1-sol', 'context_tokens': 128000, 'schema_supported': True,
            'high_reasoning_supported': True, 'input_usd_per_million': '2', 'output_usd_per_million': '10',
            'frozen_maximum_bounds_applicable_charges': True}))
        self.candidate, self.contract, self.plan, self.closure, self.originals = h.authority()

    def frozen(self):
        return h.freeze(self.d)

    def raw(self, labels=None, **changes):
        value = {'model': 'gpt-6.1-sol', 'status': 'completed',
            'output': [{'content': [{'type': 'output_text', 'text': canonical(labels or good(self.contract)).decode()}]}],
            'usage': {'input_tokens': 13000, 'output_tokens': 1400, 'output_tokens_details': {'reasoning_tokens': 200}}}
        value.update(changes); return value

    def exchange(self, raw=None):
        return Mock(side_effect=[capture({'id': 'gpt-6.1-sol'}), capture(raw or self.raw())])

    def reviews(self):
        return {a['element_id']: {'correct_problem': True, 'reason': 'Synthetic fixture identifies registered problem.'}
                for a in g.frozen()[1]['positive_anchors']}

    def test_original_401_is_zero_submission_non_judgment_and_other_three_terminal(self):
        self.assertEqual([0, 1, 1, 1], [r['generation_submissions'] for r in self.originals])
        self.assertTrue(all(r['passed'] is False for r in self.originals))
        self.assertEqual(401, read_json(q.WORKSPACE/'metadata-readiness.json')[0]['http_status'])
        self.assertIsNone(read_json(h.EVIDENCE/'frozen-sol-bindings.json')['old_Sol_model_judgment'])

    def test_exact_body_messages_schema_pass_bar_and_11_to_10_closure(self):
        frozen = self.frozen()
        self.assertEqual(h.BODY_SHA256, digest(self.plan['body']))
        self.assertEqual(55317, len(canonical(self.plan['body'])))
        self.assertEqual(self.plan, read_json(self.d/'request.json'))
        self.assertEqual(self.closure, read_json(self.d/'closure-reference.json'))
        self.assertEqual(11, len(self.closure['original_element_ids']))
        self.assertEqual(10, len(self.closure['eligible_element_ids']))
        self.assertEqual([g.BANSAL], self.closure['excluded_human_only'])
        self.assertEqual([], frozen['other_candidate_slots_restored'])
        self.assertEqual(file_hash(g.EVIDENCE/'pass-bar.proposed.json'), frozen['pass_bar_sha256'])

    def test_only_fixed_workspace_and_no_second_freeze(self):
        with self.assertRaises(Hold): h.freeze(self.d.parent/'another')
        with self.assertRaises(Hold): h.execute(self.d.parent/'another', Mock())
        self.frozen()
        with self.assertRaises(Hold): h.freeze(self.d)

    def test_changed_request_closure_or_other_candidate_authority_holds_without_network(self):
        self.frozen(); original = read_json(self.d/'frozen-plan.json')
        for field, value in [('candidate_id', 'mistral-glm54'), ('other_candidate_slots_restored', ['cohere-commandaplus']),
                             ('maximum_total_Sol_generation_posts_G_plus_H_plus_J', 2), ('pass_bar_sha256', 'changed')]:
            write_json(self.d/'frozen-plan.json', dict(original, **{field:value}))
            ex = Mock()
            with self.assertRaises(Hold): h.execute(self.d, ex)
            ex.assert_not_called()
        write_json(self.d/'frozen-plan.json', original)
        write_json(self.d/'closure-reference.json', dict(self.closure, eligible_element_ids=[]))
        with self.assertRaises(Hold): h.execute(self.d, Mock())

    def test_adopted_hash_and_original_evidence_cannot_be_rebased(self):
        real = h.file_hash
        for bad in (h.AMENDMENT, q.WORKSPACE/'requests/openai-sol61.json'):
            with patch.object(h, 'file_hash', side_effect=lambda p: '0'*64 if Path(p)==bad else real(p)):
                with self.assertRaises(Hold): h.authority()

    def test_persisted_user_key_overrides_stale_inherited_without_logging_or_hashing(self):
        import winreg
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'SYNTHETIC-STALE'}), \
                patch.object(winreg, 'OpenKey'), \
                patch.object(winreg, 'QueryValueEx', return_value=('SYNTHETIC-FRESH', winreg.REG_SZ)) as query:
            # Invoke the original function rather than this fixture's key mock.
            from importlib.util import spec_from_file_location, module_from_spec
            spec = spec_from_file_location('pubharness.h_credential_fixture', ROOT/'pubharness/qualification_j.py')
            module = module_from_spec(spec); spec.loader.exec_module(module)
            self.assertEqual('SYNTHETIC-FRESH', module.persisted_credential())
            self.assertEqual('OPENAI_API_KEY', query.call_args.args[1])
            with patch.object(winreg, 'QueryValueEx', side_effect=OSError('SYNTHETIC-FRESH')):
                with self.assertRaises(Hold) as caught: module.persisted_credential()
                self.assertNotIn('SYNTHETIC', str(caught.exception))

    def test_credential_fault_consumes_exercise_without_inherited_fallback(self):
        self.frozen(); self.key.side_effect = Hold('unavailable'); ex = Mock()
        result = h.execute(self.d, ex)
        self.assertEqual(0, result['generation_submissions']); self.assertIsNone(result['model_judgment'])
        self.assertEqual(0, result['diagnostics']['metadata_calls']); ex.assert_not_called()
        with self.assertRaises(Hold): h.execute(self.d, ex)

    def test_metadata_401_wrong_identity_and_ambiguity_are_terminal_zero_generation(self):
        for response in (capture({'error': 'fixture'}, 'HTTPStatusError', 401),
                         capture({'id': 'different'}), TimeoutError('secret')):
            with self.subTest(response=type(response).__name__):
                # Each synthetic exercise uses its own isolated, fixed workspace binding.
                self.d = self.d.parent/(self.d.name+'x')
                with patch.object(h, 'WORKSPACE', self.d):
                    self.frozen(); ex = Mock(side_effect=[response])
                    result = h.execute(self.d, ex)
                    self.assertEqual(0, result['generation_submissions']); self.assertIsNone(result['model_judgment'])
                    self.assertEqual(1, ex.call_count)
                    with self.assertRaises(Hold): h.execute(self.d, ex)
                    self.assertNotIn('secret', canonical(result).decode())

    def test_durable_exercise_and_attempt_exist_before_each_network_boundary(self):
        self.frozen(); calls = []
        def ex(method, body, key):
            self.assertTrue((self.d/'exercise.json').exists()); calls.append(method)
            self.assertEqual('SYNTHETIC-PERSISTED', key)
            if method == 'GET':
                self.assertIsNone(body); self.assertFalse((self.d/'attempts/openai-sol61.json').exists())
                return capture({'id': 'gpt-6.1-sol'})
            self.assertTrue((self.d/'attempts/openai-sol61.json').exists())
            self.assertEqual(canonical(self.plan['body']), canonical(body))
            return capture(self.raw())
        result = h.execute(self.d, ex)
        self.assertEqual(['GET', 'POST'], calls); self.assertTrue(result['diagnostics']['structural_ok'])
        with self.assertRaises(Hold): h.execute(self.d, ex)
        self.assertEqual(['GET', 'POST'], calls)

    def test_post_transport_ambiguity_is_consumed_no_retry_and_has_failure_seal(self):
        self.frozen(); ex = Mock(side_effect=[capture({'id':'gpt-6.1-sol'}), TimeoutError('SYNTHETIC-SECRET')])
        result = h.execute(self.d, ex)
        self.assertEqual(1, result['generation_submissions']); self.assertEqual(2, ex.call_count)
        self.assertEqual('TimeoutError', result['diagnostics']['error_type'])
        self.assertEqual('', h.unseal(self.d)['wire_base64'])
        self.assertNotIn('SYNTHETIC-SECRET', canonical(result).decode())
        with self.assertRaises(Hold): h.execute(self.d, ex)

    def test_failure_retains_diagnostics_before_completion_identity_and_schema_checks(self):
        for raw in (self.raw(status='incomplete'), self.raw(model='wrong'), self.raw(usage={}),
                    self.raw(output=[{'content':[{'type':'output_text', 'text':'{"elements":['}]}])):
            self.d = self.d.parent/(self.d.name+'x')
            with patch.object(h, 'WORKSPACE', self.d):
                self.frozen(); result = h.execute(self.d, self.exchange(raw))
                self.assertFalse(result['diagnostics']['structural_ok'])
                self.assertGreater(result['diagnostics']['visible_characters'], 0)
                self.assertGreater(result['diagnostics']['received_bytes'], 0)
                self.assertTrue(h.unseal(self.d)['normalized_text'])
            # Each mock exercise reserves its own synthetic Sol action, never the real ledger.
            ledger = q.SHARED_BUDGET/'spend.jsonl'
            ledger.write_bytes((self.d/'budget-source.jsonl').read_bytes())

    def test_schema_rejection_raw_error_retained_only_in_seal(self):
        self.frozen(); ex = Mock(side_effect=[capture({'id':'gpt-6.1-sol'}),
            capture({'error':{'message':'fixture-provider-diagnostic'}}, 'HTTPStatusError', 400)])
        result = h.execute(self.d, ex)
        self.assertFalse(result['diagnostics']['structural_ok'])
        self.assertGreater(result['diagnostics']['received_bytes'], 0)
        self.assertNotIn('fixture-provider-diagnostic', canonical(result).decode())
        self.assertTrue(h.unseal(self.d)['wire_base64'])

    def test_raw_access_requires_original_external_closure_and_exact_exclusion(self):
        self.frozen(); h.execute(self.d, self.exchange())
        write_json(self.d/'closure-reference.json', dict(self.closure, excluded_human_only=[]))
        with self.assertRaises(Hold): h.unseal(self.d)

    def test_shared_cap_keeps_G_prefix_and_exact_FX_and_one_reference_reservation(self):
        self.frozen(); before = (q.SHARED_BUDGET/'spend.jsonl').read_bytes()
        h.execute(self.d, self.exchange()); after = (q.SHARED_BUDGET/'spend.jsonl').read_bytes()
        self.assertTrue(after.startswith(before))
        value = h.budget(self.d)
        self.assertEqual('4.6184768700', value['reserved_cad'])
        self.assertEqual('0.5880', value['Sol_reserved_cad'])
        with self.assertRaises(Hold): h.budget(self.d, reserve=True)
        fx = read_json(q.SHARED_BUDGET/'exchange-basis.json'); fx['cad_per_usd'] = 1
        write_json(q.SHARED_BUDGET/'exchange-basis.json', fx)
        with self.assertRaises(Hold): h.budget(self.d)

    def test_cap_or_unbounded_tariff_fault_does_not_post_or_refund(self):
        self.frozen(); self.public.side_effect = Hold('unbounded applicable tariff')
        ex = self.exchange(); before = file_hash(q.SHARED_BUDGET/'spend.jsonl')
        result = h.execute(self.d, ex)
        self.assertEqual(0, result['generation_submissions']); self.assertEqual(1, ex.call_count)
        self.assertEqual(before, file_hash(q.SHARED_BUDGET/'spend.jsonl'))
        self.assertEqual('feasibility-precondition-fault', h.branch(result)['reason'])

    def test_default_cache_write_price_cannot_be_hidden_by_ordinary_input_rate(self):
        from importlib.util import spec_from_file_location, module_from_spec
        spec = spec_from_file_location('pubharness.h_tariff_fixture', ROOT/'pubharness/qualification_j.py')
        module = module_from_spec(spec); spec.loader.exec_module(module)
        evidence = deepcopy(self.public.return_value)
        evidence['cache_write_usd_per_million'] = '2.50'
        with patch.object(module, 'read_json', return_value=evidence):
            self.assertEqual(evidence, module.eligibility())
            evidence['cache_write_usd_per_million'] = '5'
            with self.assertRaises(Hold): module.eligibility()
            evidence['cache_write_usd_per_million'] = '2'
            self.assertEqual(evidence, module.eligibility())

    def test_bound_charges_cannot_exceed_shared_CAD25(self):
        self.frozen()
        from pubharness.core import append
        append(q.SHARED_BUDGET/'spend.jsonl', {'action_id':'synthetic-other-cost', 'reserved_cad':'20.8'})
        ex = self.exchange(); result = h.execute(self.d, ex)
        self.assertEqual(0, result['generation_submissions']); self.assertEqual(1, ex.call_count)
        self.assertFalse(any(r['action_id']=='J:'+h.CID for r in rows(q.SHARED_BUDGET/'spend.jsonl')))

    def test_exact_transport_body_timeouts_and_no_HTTP_or_redirect_retry(self):
        response = Mock(); response.status = 302; response.getheader.return_value = 'request-fixture'
        response.read1.side_effect = [b'{}', b'']
        conn = Mock(); conn.getresponse.return_value = response
        with patch.object(h.http.client, 'HTTPSConnection', return_value=conn) as factory:
            result = h._exchange('POST', self.plan['body'], 'SYNTHETIC-SECRET')
            self.assertEqual(600, factory.call_args.kwargs['timeout'])
            self.assertEqual(1, conn.request.call_count)
            self.assertEqual(canonical(self.plan['body']), conn.request.call_args.kwargs['body'])
            self.assertEqual('HTTPStatusError', result['error_type'])
            self.assertNotIn('SYNTHETIC-SECRET', str(result))
            conn.reset_mock(); response.read1.side_effect = [b'{}', b'']
            h._exchange('GET', None, 'SYNTHETIC-SECRET')
            self.assertEqual(120, factory.call_args.kwargs['timeout'])
            self.assertEqual(('GET', '/v1/models/gpt-6.1-sol'), conn.request.call_args.args)
            with self.assertRaises(Hold): h._exchange('POST', {}, 'synthetic')
            with self.assertRaises(Hold): h._exchange('PATCH', {}, 'synthetic')

    def test_success_report_preserves_all_G_rows_and_category_disagreement_unknowns(self):
        self.frozen(); labels = good(self.contract)
        labels['elements'][0]['category'] = 'factual'
        labels['elements'][1].update(category='unknown', material='unknown', initial_material_correction='unknown')
        h.execute(self.d, self.exchange(self.raw(labels)))
        reviews = self.d/'semantic-reviews.json'; write_json(reviews, self.reviews())
        result = h.report(self.d, reviews)
        self.assertTrue(result['J_result']['passed']); self.assertEqual(self.originals, result['original_G_results'])
        assessment = result['J_result']['qualification']
        self.assertEqual('factual', assessment['anchors'][0]['returned_category'])
        self.assertEqual('overclaim', assessment['anchors'][0]['human_category'])
        self.assertTrue(assessment['negative_control_unknowns'])
        self.assertEqual(h.CID, result['branch']['selected_candidate'])
        self.assertIsNone(result['evaluated_occurrence_agreement_statistic'])

    def test_semantic_failure_commits_scope_proposal_never_human_only_or_automatic_removal(self):
        self.frozen(); labels = good(self.contract)
        labels['elements'][1].update(category='factual', material='yes', initial_material_correction='yes')
        h.execute(self.d, self.exchange(self.raw(labels)))
        reviews = self.d/'semantic-reviews.json'; write_json(reviews, self.reviews())
        result = h.report(self.d, reviews)
        self.assertFalse(result['J_result']['passed']); branch = result['branch']
        self.assertEqual('adopt-I-remove-source-audit', branch['action'])
        self.assertFalse(branch['human_only_rollover']); self.assertTrue(branch['no_third_rescue']); self.assertEqual('adopted-by-J-condition', branch['I_status'])
        self.assertEqual('untested', branch['slipped_error_measures_if_removal_adopted'])

    def test_pending_semantic_review_is_not_a_pass(self):
        self.frozen(); h.execute(self.d, self.exchange())
        outcome = read_json(self.d/'outcomes/openai-sol61.json')
        self.assertFalse(outcome['passed']); self.assertIsNone(h.branch(outcome)['selected_candidate'])

    def test_all_original_validators_runners_and_test_bytes_preserved(self):
        before = read_json(h.EVIDENCE/'pre-implementation-manifest.json')
        for name, sha in before.items():
            if name == 'verify_phase_b2.py': continue
            self.assertEqual(sha, file_hash(ROOT/name), name)
        self.assertEqual('1e9524bc03588332d24f05829a1d01d0a65eaf20458b6b8f3578b66233f98ee1', file_hash(ROOT/'pubharness/qualification_g.py'))

if __name__ == '__main__': unittest.main()
