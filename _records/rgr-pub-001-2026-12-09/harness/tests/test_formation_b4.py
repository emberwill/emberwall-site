"""Offline B4 response retention, review semantics and one-use recovery."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from pubharness.adapters import Ambiguous, formation_review, formation_review_v03
from pubharness.core import ROOT, Hold, digest, file_hash, read_json, rows, stamp, write_json
from pubharness.development_v03 import prepare
from pubharness.ledger import SpendLedger
from pubharness.models_b import (B4_AMENDMENT, B4_ATTEMPTS, B4_ID, FORMATION_SYSTEM,
                                MistralFormation, formation_history)
from pubharness.records import seal, shadow


def finding(kind='omission'):
    return {'kind': kind, 'detail': 'A source or ruling remains unresolved.',
            'request_refs': ['S1'], 'grant_paths': ['/standing']}


def response(value=None, *, finish='stop', model='mistral-small-2603', identifier='generation-new'):
    value = {'review_complete': True, 'findings': [finding()]} if value is None else value
    content = value if isinstance(value, str) else json.dumps(value)
    return {'id': identifier, 'model': model, 'usage': {'prompt_tokens': 100, 'completion_tokens': 50},
            'choices': [{'finish_reason': finish, 'message': {'content': content}}]}


class Wire:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, path, data):
        self.calls.append((method, path, deepcopy(data)))
        if not self.responses: raise AssertionError('Unexpected mock call')
        result = self.responses.pop(0)
        if isinstance(result, Exception): raise result
        return deepcopy(result)


class FormationB4Tests(unittest.TestCase):
    def setUp(self):
        (ROOT/'work/test-temp').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp')
        self.d = Path(self.temp.name)
        self.directory = self.d/'formation'
        self.state = self.d/'state'
        self.config = {'model': 'mistral-small-2603', 'confirmed_by': 'Will',
            'price_observed_at': '2026-12-04T00:00:00Z', 'price_source': 'test fixture',
            'terms_evidence': 'test fixture', 'context_tokens': 262144,
            'input_usd_per_million': 0.1, 'output_usd_per_million': 0.3,
            'max_tokens': 4096, 'temperature': 0, 'random_seed': 42}
        self.request = {'original_request': {'sentences': {'S1': 'Preserve the original request.'}},
                        'pre_review_grant': {'saved': 'pre-review proposal'}}
        self.budget = SpendLedger(self.d/'budget', {'cad_per_usd': 1.47, 'source': 'test FX',
            'observed_at': '2026-12-04T00:00:00Z', 'wallet_currency': 'USD', 'usage_baseline': 'test zero'})

    def tearDown(self): self.temp.cleanup()

    def adapter(self, wire, directory=None):
        return MistralFormation(wire, self.config, self.budget, directory or self.directory,
                                state_directory=self.state)

    def record(self, number=1, directory=None):
        return read_json((directory or self.directory)/'records'/f'formation-{number}-response.json')

    def seed_legacy(self):
        sealed = seal(self.directory, 'shadow', 'formation-1', {'synthetic_original': 'not real sealed evidence'})
        self.budget.reserve('original-attempt', '0.03869655', 'formation_reviewer')
        old = [{'at': '2026-12-04T00:00:00Z', 'request_sha256': digest(self.request),
                'config_sha256': digest(self.config), 'status': 'incomplete',
                'generation_id': 'generation-old', 'sealed': sealed}]
        path = self.directory/'formation-attempts.json'
        write_json(path, old, exclusive=True)
        return path, self.directory/'sealed/shadow/formation-1.json'

    def authorize(self, original):
        rule = {'kind': 'B4_SINGLE_FORMATION_RECOVERY', 'ruling_id': B4_ID, 'principal': 'Will',
            'adoption_words': 'B4 adopted', 'adopted_at': stamp(),
            'amendment_file': B4_AMENDMENT.relative_to(ROOT.parent).as_posix(),
            'amendment_sha256': file_hash(B4_AMENDMENT),
            'attempts_file': original.relative_to(ROOT).as_posix(), 'attempts_sha256': file_hash(original),
            'formation_directory': self.directory.relative_to(ROOT).as_posix(),
            'review_input_sha256': digest(self.request), 'request_sha256': digest(self.request['original_request']),
            'grant_sha256': digest(self.request['pre_review_grant']), 'config_sha256': digest(self.config),
            'authorized_attempts': 1}
        path = self.state/'rulings'/(B4_ID+'.json')
        write_json(path, rule, exclusive=True)
        return path, rule

    def test_complete_review_with_findings_is_not_approval(self):
        wire = Wire([response()])
        result = formation_review(self.adapter(wire), self.request)
        self.assertEqual(result['status'], 'complete')
        self.assertTrue(result['review_complete'])
        self.assertEqual(result['findings'], [finding()])
        self.assertFalse(result['approval'])
        self.assertEqual(len(wire.calls), 1)

    def test_finished_review_with_insufficient_evidence_is_kept(self):
        gaps = [finding('insufficient_evidence')]
        result = formation_review(self.adapter(Wire([response({'review_complete': True, 'findings': gaps})])), self.request)
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['findings'], gaps)
        self.assertEqual(self.record()['parse_result']['findings'], gaps)

    def test_incomplete_review_retains_partial_findings(self):
        result = formation_review(self.adapter(Wire([response({'review_complete': False, 'findings': [finding()]})])), self.request)
        self.assertEqual(result['status'], 'unknown')
        self.assertEqual(result['findings'], [finding()])
        self.assertEqual(self.record()['parse_result']['findings'], [finding()])

    def test_finish_length_keeps_raw_content_parse_and_usage(self):
        raw = response(finish='length')
        result = self.adapter(Wire([raw])).call(self.request)
        self.assertFalse(result['review_complete'])
        record = self.record()
        self.assertEqual(record['raw_response'], raw)
        self.assertEqual(record['parse_result']['findings'], [finding()])
        self.assertEqual(record['diagnostics']['finish_reason'], 'length')
        self.assertEqual(record['diagnostics']['usage'], raw['usage'])

    def test_malformed_json_is_preserved_with_parse_reason(self):
        content = '{not valid JSON'
        result = self.adapter(Wire([response(content)])).call(self.request)
        self.assertFalse(result['review_complete'])
        self.assertEqual(self.record()['raw_content'], content)
        self.assertFalse(self.record()['diagnostics']['parse_success'])
        self.assertIn('JSONDecodeError', self.record()['diagnostics']['parse_error'])

    def test_extra_keys_rejected_without_discarding_parsed_result(self):
        value = {'review_complete': True, 'findings': [finding()], 'approval': True}
        result = self.adapter(Wire([response(value)])).call(self.request)
        self.assertFalse(result['review_complete'])
        self.assertEqual(self.record()['parse_result'], value)
        self.assertTrue(self.record()['diagnostics']['schema_issues'])

    def test_duplicate_keys_and_nonfinite_json_are_rejected_and_retained(self):
        for index, text in enumerate(('{"review_complete":true,"review_complete":false,"findings":[]}',
                                      '{"review_complete":true,"findings":[],"number":NaN}')):
            with self.subTest(index=index):
                directory = self.d/f'malformed-{index}'
                result = self.adapter(Wire([response(text)]), directory).call(self.request)
                self.assertFalse(result['review_complete'])
                self.assertEqual(self.record(directory=directory)['raw_content'], text)
                self.assertFalse(self.record(directory=directory)['diagnostics']['parse_success'])

    def test_typed_finding_shape_and_request_ids_are_validated(self):
        bad = [{**finding(), 'kind': 'approval'}, {**finding(), 'request_refs': ['S999']},
               {**finding(), 'detail': ''}, {'kind': 'omission'}, 'untyped finding']
        for index, item in enumerate(bad):
            with self.subTest(index=index):
                directory = self.d/f'finding-{index}'
                result = self.adapter(Wire([response({'review_complete': True, 'findings': [item]})]), directory).call(self.request)
                self.assertFalse(result['review_complete'])
                self.assertEqual(self.record(directory=directory)['parse_result']['findings'], [item])

    def test_model_mismatch_keeps_response_before_hold(self):
        raw = response(model='mistral-wrong-2603')
        with self.assertRaises(Hold): self.adapter(Wire([raw])).call(self.request)
        self.assertEqual(self.record()['raw_response'], raw)
        self.assertTrue(self.record()['diagnostics']['identity_issues'])

    def test_missing_or_invalid_generation_id_keeps_response_before_hold(self):
        for index, identifier in enumerate((None, '', 0, [])):
            with self.subTest(identifier=identifier):
                directory = self.d/f'id-{index}'
                raw = response(identifier=identifier)
                with self.assertRaises(Hold): self.adapter(Wire([raw]), directory).call(self.request)
                self.assertEqual(self.record(directory=directory)['raw_response'], raw)

    def test_duplicate_generation_id_is_rejected_with_evidence(self):
        wire = Wire([response(finish='length'), response()])
        adapter = self.adapter(wire)
        self.assertFalse(adapter.call(self.request)['review_complete'])
        with self.assertRaises(Hold): adapter.call(self.request)
        self.assertIn('Generation ID already observed', ' '.join(self.record(2)['diagnostics']['identity_issues']))

    def test_diagnostic_metadata_and_raw_content_are_always_unsealed(self):
        raw = response()
        result = self.adapter(Wire([raw])).call(self.request)
        record = read_json(result['formation_record']['path'])
        diagnostics = read_json(result['diagnostics']['path'])
        self.assertEqual(record['raw_content'], raw['choices'][0]['message']['content'])
        for field in ('finish_reason', 'usage', 'model', 'generation_id', 'parse_success', 'accepted', 'rejection_reasons'):
            self.assertIn(field, diagnostics)
        self.assertNotIn('sealed', Path(result['formation_record']['path']).parts)
        self.assertNotIn('sealed', Path(result['diagnostics']['path']).parts)
        self.assertFalse((self.directory/'sealed').exists())
        with self.assertRaises(Hold): self.adapter(Wire([])).call(self.request)
        self.assertEqual(read_json(result['formation_record']['path']), record)

    def test_transport_uncertainty_has_unsealed_absence_diagnostic_and_no_retry(self):
        wire = Wire([Ambiguous('mock private failure detail')])
        adapter = self.adapter(wire)
        with self.assertRaises(Ambiguous): adapter.call(self.request)
        record = self.record()
        self.assertIsNone(record['raw_response'])
        self.assertFalse(record['diagnostics']['response_received'])
        self.assertEqual(record['diagnostics']['transport_error_type'], 'Ambiguous')
        self.assertNotIn('private failure detail', json.dumps(record))
        with self.assertRaises(Hold): adapter.call(self.request)
        self.assertEqual(len(wire.calls), 1)

    def test_shadow_seal_is_preserved_and_only_shadow_stays_sealed(self):
        m, g, request, support, outputs = prepare(self.d/'fixture')
        receipt = shadow(self.d/'control', 'C34', g, request, {}, digest(g))
        path = self.d/'control/sealed/shadow/C34.json'
        old_hash = file_hash(path)
        self.adapter(Wire([response()])).call(self.request)
        self.assertTrue(receipt['sealed'])
        self.assertEqual(file_hash(path), old_hash)
        self.assertFalse((self.directory/'sealed').exists())

    def test_original_attempt_requires_ruling_and_stays_unchanged(self):
        original, old_seal = self.seed_legacy()
        old_hash, seal_hash = file_hash(original), file_hash(old_seal)
        wire = Wire([])
        with self.assertRaises(Hold): self.adapter(wire).call(self.request)
        self.assertEqual(wire.calls, [])
        self.assertEqual(file_hash(original), old_hash)
        self.assertEqual(file_hash(old_seal), seal_hash)

    def test_ruling_permits_exactly_one_new_attempt_and_keeps_old_files(self):
        original, old_seal = self.seed_legacy()
        old_hash, seal_hash = file_hash(original), file_hash(old_seal)
        self.authorize(original)
        wire = Wire([response()])
        adapter = self.adapter(wire)
        result = adapter.call(self.request)
        self.assertTrue(result['review_complete'])
        self.assertEqual(file_hash(original), old_hash)
        self.assertEqual(file_hash(old_seal), seal_hash)
        self.assertTrue((self.directory/B4_ATTEMPTS).is_file())
        with self.assertRaises(Hold): adapter.call(self.request)
        self.assertEqual(len(wire.calls), 1)

    def test_second_incomplete_result_holds_after_one_authorized_recovery(self):
        original, _ = self.seed_legacy()
        self.authorize(original)
        wire = Wire([response({'review_complete': False, 'findings': [finding('insufficient_evidence')]})])
        adapter = self.adapter(wire)
        self.assertFalse(adapter.call(self.request)['review_complete'])
        with self.assertRaises(Hold): adapter.call(self.request)
        self.assertEqual(len(wire.calls), 1)

    def test_ruling_binds_attempt_request_grant_config_and_adopted_amendment_hashes(self):
        original, _ = self.seed_legacy()
        path, rule = self.authorize(original)
        wire = Wire([])
        for field in ('attempts_sha256', 'review_input_sha256', 'request_sha256', 'grant_sha256',
                      'config_sha256', 'amendment_sha256'):
            with self.subTest(field=field):
                write_json(path, {**rule, field: '0'*64})
                with self.assertRaises(Hold): self.adapter(wire).call(self.request)
        self.assertEqual(wire.calls, [])
        self.assertEqual(len(rows(self.budget.path)), 1)

    def test_changed_request_grant_or_config_holds_before_reservation(self):
        original, _ = self.seed_legacy()
        self.authorize(original)
        for key in ('original_request', 'pre_review_grant'):
            with self.subTest(key=key):
                changed = deepcopy(self.request); changed[key]['new'] = 'changed'
                with self.assertRaises(Hold): self.adapter(Wire([])).call(changed)
        self.config = {**self.config, 'max_tokens': 4000}
        with self.assertRaises(Hold): self.adapter(Wire([])).call(self.request)
        self.assertEqual(len(rows(self.budget.path)), 1)

    def test_budget_reservation_and_ruling_use_precede_submission(self):
        original, _ = self.seed_legacy()
        self.authorize(original)
        initial_charge = rows(self.budget.path)[0]
        wire = Wire([response()])
        request = wire.request
        def inspected(method, path, data):
            self.assertEqual(len(rows(self.budget.path)), 2)
            self.assertEqual(rows(self.budget.path)[0], initial_charge)
            self.assertTrue((self.state/'rulings'/(B4_ID+'-used.json')).is_file())
            self.assertEqual(rows(self.directory/B4_ATTEMPTS)[-1]['phase'], 'intent')
            return request(method, path, data)
        wire.request = inspected
        self.adapter(wire).call(self.request)
        self.assertEqual(rows(self.budget.path)[0], initial_charge)

    def test_mistral_config_pin_and_independent_instruction_are_unchanged_in_kind(self):
        config = deepcopy(self.config)
        raw = response()
        wire = Wire([raw])
        self.adapter(wire).call(self.request)
        self.assertEqual(self.config, config)
        self.assertEqual(self.record()['config_sha256'], digest(config))
        sent = wire.calls[0][2]
        self.assertEqual({k: sent[k] for k in ('model', 'temperature', 'random_seed', 'max_tokens')},
                         {k: config[k] for k in ('model', 'temperature', 'random_seed', 'max_tokens')})
        self.assertIn('Never approve or ratify. No tools or external sources.', FORMATION_SYSTEM)
        self.assertIn('insufficient_evidence findings', FORMATION_SYSTEM)
        self.assertNotIn('tools', sent)

    def test_c34_and_exact_saved_snapshot_still_precede_every_call(self):
        m, g, request, support, outputs = prepare(self.d/'fixture')
        wire = Wire([]); adapter = self.adapter(wire)
        with self.assertRaises(Hold): formation_review_v03(adapter, request, g, '0'*64)
        broken = deepcopy(request); broken['structured_constraints']['window_rule'] = 'changed'
        result = formation_review_v03(adapter, broken, g, digest(g))
        self.assertEqual(result['status'], 'hold')
        self.assertEqual(result['model_calls'], 0)
        self.assertEqual(wire.calls, [])
        self.assertEqual(self.budget.spent(), 0)

    def test_operator_retry_flag_is_still_required(self):
        wire = Wire([])
        with self.assertRaises(Hold):
            formation_review(self.adapter(wire), self.request, prior_incomplete=1)
        self.assertEqual(wire.calls, [])

    def test_cli_single_recovery_requires_flag_and_returns_unsealed_record(self):
        from phase_b import parser, run
        m, grant, request, support, outputs = prepare(self.d/'fixture')
        self.request = {'original_request': request, 'pre_review_grant': grant}
        original, _ = self.seed_legacy()
        self.authorize(original)
        request_path, grant_path, config_path = self.d/'request.json', self.d/'grant.json', self.d/'config.json'
        for path, value in ((request_path, request), (grant_path, grant), (config_path, self.config)):
            write_json(path, value, exclusive=True)
        arguments = ['--directory', str(self.d), '--operator', 'Will', '--allow-live', 'formation',
            '--config', str(config_path), '--request', str(request_path), '--grant', str(grant_path),
            '--snapshot-sha256', digest(grant)]
        wire = Wire([response({'review_complete': True, 'findings': []})])
        original_init = MistralFormation.__init__
        def isolated_init(adapter, *args, **kwargs):
            original_init(adapter, *args, state_directory=self.state, **kwargs)
        with patch('phase_b.http_for', return_value=wire), patch.object(MistralFormation, '__init__', isolated_init):
            with self.assertRaises(Hold): run(parser().parse_args(arguments))
            self.assertEqual(wire.calls, [])
            result = run(parser().parse_args(arguments+['--retry-incomplete']))
            self.assertEqual(result['status'], 'complete')
            self.assertEqual(result['admission']['status'], 'pass')
            self.assertFalse(result['approval'])
            self.assertNotIn('sealed', Path(result['formation_record']['path']).parts)
            with self.assertRaises(Hold): run(parser().parse_args(arguments+['--retry-incomplete']))
        self.assertEqual(len(wire.calls), 1)
