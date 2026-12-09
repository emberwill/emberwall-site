"""F regressions: synthetic labels only, no live calls or human evidence edits."""
from contextlib import nullcontext
from copy import deepcopy
import base64
import io
import json
import socket
from types import SimpleNamespace
from unittest.mock import patch
import test_phase_b as phase
from pubharness.core import ROOT, Hold, canonical, digest, file_hash, read_json, stamp, write_json
from pubharness.annotation_f import (VERSION, CALIBRATION_PINS, render, admit, public_contract,
                                     validate_response)
from pubharness.diagnostics_f import (bind_closure, closure_identity, inspect_diagnostics,
                                      unseal_diagnostic)
from pubharness.models_b import OllamaAnnotation
from pubharness.qwen_b import QwenPacketRequest, generate_packet
from pubharness.qwen_authority_f import AMENDMENT_SHA256, predecessors
from pubharness.records import scoring_closure, unseal
from pubharness.transport_b import HTTP, Ambiguous
from phase_b import parser, run


class AnnotationFTests(phase.Fixture):
    qconfig = phase.ModelTests.qconfig
    packet = phase.ModelTests.packet
    inspect_responses = phase.ModelTests.inspect_responses

    def pins(self):
        c = self.qconfig()
        return {**{k: c[k] for k in ('model', 'digest', 'quantization', 'runtime_version', 'num_ctx')},
                'architecture_context': 40960}

    def labels(self, packet=None):
        return {'schema_version': VERSION, 'elements': [{
            'element_id': e['element_id'], 'initial_material_correction': 'unknown',
            'category': 'unknown', 'material': 'unknown', 'uncertainty': 'yes',
            'source_spans': [{'source_id': 'source-1', 'line_start': 1, 'line_end': 2}],
            'reason': 'Synthetic evidence requires review.'} for e in (packet or self.packet())['elements']]}

    def response(self, content=None, **changes):
        return {'model': 'qwen3:8b', 'done': True, 'done_reason': 'stop',
                'prompt_eval_count': 200, 'eval_count': 60,
                'message': {'content': canonical(self.labels()).decode() if content is None else content}, **changes}

    def placement(self):
        return {'models': [{'name': 'qwen3:8b', 'digest': 'a' * 64, 'context_length': 32768,
                            'size': 123456, 'size_vram': 0}]}

    def wire(self, content=None, **changes):
        return phase.Wire(self.inspect_responses() + [self.response(content, **changes), self.placement()])

    def close(self, directory=None, packet=None):
        directory, packet = directory or self.d, packet or self.packet()
        p = directory / 'human-fixture.json'
        write_json(p, {'principal': 'Will', 'research_minutes': 1, 'incidents': {},
                       'closed_at': '2026-12-07T09:00:00+00:00',
                       'elements': [{'element_id': e['element_id']} for e in packet['elements']]})
        return scoring_closure(directory, p, [])

    def ruling(self, identifier, directory=None):
        directory = directory or self.d
        request = QwenPacketRequest(self.qconfig(), self.packet(), self.pins())
        value = {'kind': 'F_SINGLE_ANNOTATION_ATTEMPT', 'principal': 'Will', 'identifier': identifier,
                 'authorized_attempts': 1, 'ruling_words': 'TEST FIXTURE: one prospective attempt, no retry',
                 'observed_at': stamp(), 'amendment_sha256': AMENDMENT_SHA256,
                 'predecessors': predecessors(directory, identifier, request.packet_sha256),
                 'closure': closure_identity(directory, request.packet_sha256, request.contract['element_ids']),
                 'packet_sha256': request.packet_sha256, 'request_sha256': request.request_sha256,
                 'messages_sha256': request.messages_sha256, 'schema_sha256': request.contract['schema_sha256'],
                 'config_sha256': request.config_sha256, 'pins_sha256': digest(request.pins),
                 'budget_sha256': digest({'contract': public_contract(request.contract), 'admission': request.admission})}
        write_json(directory / 'qwen-rulings' / (identifier + '.json'), value, exclusive=True)
        return value

    def test_valid_response_and_shared_schema_messages_preserve_all_inputs(self):
        packet = self.packet(); before = deepcopy(packet)
        wire = self.wire()
        result = OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'valid', packet)
        self.assertTrue(result['sealed'])
        sent = next(c[2] for c in wire.calls if c[1] == '/api/chat')
        contract = render(packet)
        self.assertEqual(sent['format'], contract['schema'])
        self.assertEqual(sent['messages'], contract['messages'])
        self.assertFalse(sent['stream']); self.assertFalse(sent['think'])
        self.assertEqual(packet, before)
        stored = read_json(self.d / 'sealed/annotator/valid.json')['payload']
        self.assertEqual(stored['labels'], self.labels())
        self.assertEqual(stored['source_catalog_sha256'], contract['source_catalog_sha256'])
        meta = inspect_diagnostics(self.d, 'valid')
        self.assertEqual(meta['status'], 'pass')
        self.assertEqual(meta['diagnostics']['diagnostics']['covered_expected_ids'], 1)

    def test_current_pilot_matches_adopted_proposal_and_context_arithmetic(self):
        proposal = ROOT / 'records/phase-b2/annotation-schema-20261207'
        b = read_json(proposal / 'budget-proposal.json')
        packet = read_json(ROOT / 'work/will-scoring-pilot-20261207-s01/annotation-packet.json')
        c = render(packet)
        self.assertEqual(c['schema'], read_json(proposal / 'schema-pilot.proposed.json'))
        self.assertEqual(c['messages_sha256'], b['proposed_messages_sha256'])
        self.assertEqual(c['source_catalog'], read_json(proposal / 'source-catalog.proposed.json'))
        self.assertEqual(c['input_token_upper_bound'], 58248)
        self.assertEqual(c['maximum_compact_response_bytes'], 4440)
        self.assertEqual(c['required_output_reserve'], 5120)
        self.assertEqual(58248 + 5120, 63368)
        admission = admit(c, {**self.qconfig(), **CALIBRATION_PINS, 'num_predict': 5120})
        self.assertAlmostEqual(admission['planning_seconds'], 1477.8282483333332)

    def test_missing_duplicate_extra_and_reordered_elements_fail(self):
        p = self.packet()
        p['elements'].append({**p['elements'][0], 'element_id': 'DRILL:two'})
        c, good = render(p), self.labels(p)
        cases = []
        v = deepcopy(good); v['elements'].pop(); cases.append(v)
        v = deepcopy(good); v['elements'][1]['element_id'] = 'DRILL:one'; cases.append(v)
        v = deepcopy(good); v['elements'][1]['element_id'] = 'DRILL:extra'; cases.append(v)
        v = deepcopy(good); v['elements'].reverse(); cases.append(v)
        v = deepcopy(good); v['elements'].append(deepcopy(v['elements'][0])); cases.append(v)
        for value in cases:
            with self.subTest(value=value), self.assertRaises(Hold):
                validate_response(canonical(value).decode(), c)
        self.assertEqual(validate_response(canonical(good).decode(), c), good)

    def test_reference_shape_quotes_source_ids_ranges_and_maximum_enforced(self):
        refs = [
            ['quoted source passage'],
            [{'source_id': 'source-1', 'line_start': 1, 'line_end': 1, 'quote': 'The source.'}],
            [{'source_id': 'invented', 'line_start': 1, 'line_end': 1}],
            [{'source_id': 'source-1', 'line_start': 2, 'line_end': 1}],
            [{'source_id': 'source-1', 'line_start': 1, 'line_end': 4}],
            [{'source_id': 'source-1', 'line_start': True, 'line_end': 1}],
            [{'source_id': 'source-1', 'line_start': 1, 'line_end': 1}] * 3]
        for ref in refs:
            value = self.labels(); value['elements'][0]['source_spans'] = ref
            with self.subTest(ref=ref), self.assertRaises(Hold):
                validate_response(canonical(value).decode(), render(self.packet()))

    def test_reason_word_character_charset_and_blank_bounds(self):
        for reason in ('a ' * 16 + 'a', 'x' * 97, ' ', '"The source."', 'a\\b', 'caf\u00e9', 'a\nb'):
            value = self.labels(); value['elements'][0]['reason'] = reason
            with self.subTest(reason=reason), self.assertRaises(Hold):
                validate_response(canonical(value).decode(), render(self.packet()))
        value = self.labels(); value['elements'][0]['reason'] = 'x' * 96
        self.assertEqual(validate_response(canonical(value).decode(), render(self.packet())), value)

    def test_duplicate_keys_extra_fields_wrong_enums_types_and_nonfinite_fail(self):
        cases = ['{"schema_version":"a","schema_version":"b","elements":[]}',
                 '{"schema_version":NaN,"elements":[]}', '[]', '{}']
        for key, value in [('extra', 'source quotation'), ('material', True), ('category', 'unscored'),
                           ('source_spans', {}), ('reason', None)]:
            labels = self.labels(); labels['elements'][0][key] = value
            cases.append(canonical(labels).decode())
        for text in cases:
            with self.subTest(text=text), self.assertRaises(Hold):
                validate_response(text, render(self.packet()))

    def test_numbered_sources_reconstruct_every_line_and_versions_are_retained(self):
        p = self.packet(); p['source_evidence']['source-1']['text'] = 'a|b\r\n\nlast\n'
        p['elements'][0].update(handoff_text='changed', approved_text='approved',
                               later_observations=[{'text': 'observed', 'coverage': 'unknown'}])
        c = render(p); rendered = json.loads(c['messages'][1]['content'])
        numbered = rendered['source_evidence']['source-1']['text']
        self.assertEqual('\n'.join(x.split('|', 1)[1] for x in numbered.split('\n')), 'a|b\r\n\nlast\n')
        self.assertEqual(rendered['elements'], p['elements'])
        self.assertEqual(rendered['voice_exemplars'], p['voice_exemplars'])

    def test_over_budget_complete_packet_preflight_has_metadata_and_no_io(self):
        p = self.packet(); p['elements'] = [{**p['elements'][0], 'element_id': f'DRILL:{i}'} for i in range(50)]
        wire = phase.Wire()
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, {**self.qconfig(), 'num_predict': 5120}).annotate(self.d, 'large', p)
        self.assertEqual(wire.calls, [])
        d = read_json(self.d / 'qwen-metrics/large/preflight.json')
        self.assertFalse(d['generation_submitted']); self.assertEqual(d['diagnostics']['expected_elements'], 50)
        self.assertIsNone(d['diagnostics']['covered_expected_ids'])

    def test_unknown_large_input_time_and_small_context_hold_before_io(self):
        p = self.packet(); p['source_evidence']['source-1']['text'] = 'z' * 60000
        for name, packet, config in [('time', p, {**self.qconfig(), 'num_ctx': 131072}),
                                     ('context', self.packet(), {**self.qconfig(), 'num_ctx': 4096})]:
            wire = phase.Wire()
            with self.subTest(name=name), self.assertRaises(Hold):
                OllamaAnnotation(wire, config).annotate(self.d / name, name, packet)
            self.assertEqual(wire.calls, [])

    def test_json_whitespace_above_wire_byte_cap_holds_without_normalization(self):
        c = render(self.packet())
        text = canonical(self.labels()).decode() + ' ' * c['content_byte_limit']
        wire = self.wire(text)
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'spaces', self.packet())
        d = read_json(self.d / 'qwen-metrics/spaces/diagnostics.json')['diagnostics']
        self.assertTrue(d['content_json_parsed']); self.assertGreater(d['content']['utf8_bytes'], c['content_byte_limit'])
        self.assertFalse((self.d / 'sealed/annotator/spaces.json').exists())

    def test_length_finish_keeps_readable_coverage_counts_and_sealed_raw(self):
        text = canonical(self.labels()).decode()
        wire = self.wire(text, done_reason='length')
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'length', self.packet())
        d = read_json(self.d / 'qwen-metrics/length/diagnostics.json')['diagnostics']
        self.assertEqual(d['content']['characters'], len(text)); self.assertTrue(d['content_json_parsed'])
        self.assertEqual(d['covered_expected_ids'], 1); self.assertEqual(d['missing_ids'], 0)
        self.assertIsNotNone(d['raw_sidecar']); self.assertFalse((self.d / 'sealed/annotator/length.json').exists())
        for path in (self.d / 'qwen-metrics').rglob('*.json'):
            self.assertNotIn('Synthetic evidence requires review.', path.read_text())

    def test_malformed_content_repetition_is_numeric_and_coverage_unknown(self):
        text = 'word ' * 30
        wire = self.wire(text)
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'repeat', self.packet())
        d = read_json(self.d / 'qwen-metrics/repeat/diagnostics.json')['diagnostics']
        self.assertFalse(d['content_json_parsed']); self.assertIsNone(d['covered_expected_ids'])
        self.assertEqual(d['repetition']['sequences'], 23)
        self.assertEqual(d['repetition']['unique_sequences'], 1)
        self.assertAlmostEqual(d['repetition']['repeated_fraction'], 22 / 23)

    def test_held_parsed_duplicate_coverage_is_counted_without_labels(self):
        p = self.packet(); p['elements'].append({**p['elements'][0], 'element_id': 'DRILL:two'})
        value = self.labels(p); value['elements'][1]['element_id'] = 'DRILL:one'
        wire = self.wire(canonical(value).decode())
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'duplicate', p)
        d = read_json(self.d / 'qwen-metrics/duplicate/diagnostics.json')['diagnostics']
        self.assertEqual((d['covered_expected_ids'], d['missing_ids'], d['duplicate_ids']), (1, 1, 1))

    def local_http(self, generation_reader):
        calls = []
        class Opener:
            def open(inner, req, **kwargs):
                calls.append((req.full_url, kwargs['timeout']))
                reader = io.BytesIO(canonical(self.placement())) if req.full_url.endswith('/api/ps') else generation_reader
                return nullcontext(reader)
        http = HTTP('http://127.0.0.1:11434', operator='Will', allow_live=True)
        http.opener = Opener()
        return http, calls

    def test_malformed_wire_envelope_is_sealed_before_transport_decode_hold(self):
        body = b'{"message":{"content":"INCOMPLETE'
        http, calls = self.local_http(io.BytesIO(body))
        request = QwenPacketRequest(self.qconfig(), self.packet(), self.pins())
        with self.assertRaises(Ambiguous):
            generate_packet(http, self.d, 'wire', request)
        d = read_json(self.d / 'qwen-metrics/wire/diagnostics.json')['diagnostics']
        self.assertFalse(d['envelope_json_parsed']); self.assertEqual(d['response_utf8_bytes'], len(body))
        self.assertEqual([c[1] for c in calls], [1800, 120])
        self.close(); bind_closure(self.d, 'wire', self.packet(), operator='Will')
        raw = unseal_diagnostic(self.d, 'wire--diagnostic')
        self.assertEqual(base64.b64decode(raw['wire_bytes_base64']), body)

    def test_partial_read_timeout_preserves_received_prefix_and_one_ps(self):
        class Interrupted:
            n = 0
            def read1(inner, n):
                inner.n += 1
                if inner.n == 1:
                    return b'{"message":'
                raise socket.timeout('DO_NOT_LOG_ERROR_BODY')
        http, calls = self.local_http(Interrupted())
        with self.assertRaises(Ambiguous):
            generate_packet(http, self.d, 'partial', QwenPacketRequest(self.qconfig(), self.packet(), self.pins()))
        d = read_json(self.d / 'qwen-metrics/partial/diagnostics.json')['diagnostics']
        self.assertEqual(d['capture_status'], 'incomplete'); self.assertFalse(d['response_complete'])
        self.assertEqual(d['response_utf8_bytes'], len(b'{"message":'))
        self.assertEqual(len(calls), 2)
        self.assertNotIn('DO_NOT_LOG_ERROR_BODY', json.dumps(inspect_diagnostics(self.d, 'partial')))

    def test_transport_absence_keeps_unknown_text_counts_without_retry(self):
        wire = phase.Wire([Ambiguous('private error text'), self.placement()])
        with self.assertRaises(Ambiguous):
            generate_packet(wire, self.d, 'absent', QwenPacketRequest(self.qconfig(), self.packet(), self.pins()))
        d = read_json(self.d / 'qwen-metrics/absent/diagnostics.json')['diagnostics']
        self.assertEqual(d['capture_status'], 'response_absent'); self.assertIsNone(d['content']['characters'])
        self.assertIsNone(d['covered_expected_ids']); self.assertIsNone(d['raw_sidecar'])
        self.assertEqual([c[1] for c in wire.calls], ['/api/chat', '/api/ps'])

    def test_raw_gate_requires_explicit_matching_closure_and_checks_hashes(self):
        with self.assertRaises(Hold):
            OllamaAnnotation(self.wire(done_reason='length'), self.qconfig()).annotate(self.d, 'gate', self.packet())
        with self.assertRaises(Hold): unseal(self.d, 'annotator', 'gate--diagnostic')
        self.close()
        with self.assertRaises(Hold): unseal(self.d, 'annotator', 'gate--diagnostic')
        other = self.packet(); other['elements'][0]['initial_text'] = 'Different packet, same IDs'
        with self.assertRaises(Hold): bind_closure(self.d, 'gate', other, operator='Will')
        with self.assertRaises(Hold): bind_closure(self.d, 'gate', self.packet(), operator=None)
        bind_closure(self.d, 'gate', self.packet(), operator='Will')
        raw = unseal(self.d, 'annotator', 'gate--diagnostic')
        self.assertEqual(json.loads(raw['message_json_ascii'])['content'], canonical(self.labels()).decode())
        frozen = self.d / 'pre-annotator-scoring.json'
        value = read_json(frozen); value['research_minutes'] = 2; write_json(frozen, value)
        with self.assertRaises(Hold): unseal(self.d, 'annotator', 'gate--diagnostic')

    def test_unrelated_human_inventory_cannot_bind_raw_diagnostics(self):
        with self.assertRaises(Hold):
            OllamaAnnotation(self.wire(done_reason='length'), self.qconfig()).annotate(self.d, 'unrelated', self.packet())
        wrong = self.packet(); wrong['elements'][0]['element_id'] = 'DRILL:unrelated'
        self.close(packet=wrong)
        with self.assertRaises(Hold): bind_closure(self.d, 'unrelated', self.packet(), operator='Will')

    def test_diagnostic_sidecar_does_not_reconcile_as_accepted_or_regenerate(self):
        wire = self.wire(done_reason='length'); adapter = OllamaAnnotation(wire, self.qconfig())
        with self.assertRaises(Hold): adapter.annotate(self.d, 'no-retry', self.packet())
        wire.responses = self.inspect_responses()
        with self.assertRaises(Hold): adapter.annotate(self.d, 'no-retry', self.packet())
        self.assertEqual(sum(c[1] == '/api/chat' for c in wire.calls), 1)
        self.assertTrue((self.d / 'sealed/annotator/no-retry--diagnostic.json').exists())
        self.assertFalse((self.d / 'sealed/annotator/no-retry.json').exists())

    def test_fresh_id_after_hold_requires_one_use_and_preserves_predecessor(self):
        self.close()
        with self.assertRaises(Hold):
            OllamaAnnotation(self.wire(done_reason='length'), self.qconfig()).annotate(self.d, 'old', self.packet())
        old = file_hash(self.d / 'qwen-metrics/old/outcome.json')
        wire = phase.Wire(self.inspect_responses())
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'unauthorized', self.packet())
        self.assertEqual(sum(c[1] == '/api/chat' for c in wire.calls), 0)
        self.ruling('authorized')
        wire = self.wire()
        self.assertTrue(OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'authorized', self.packet())['sealed'])
        self.assertTrue((self.d / 'qwen-rulings/authorized-used.json').is_file())
        self.assertEqual(file_hash(self.d / 'qwen-metrics/old/outcome.json'), old)
        self.assertEqual(sum(c[1] == '/api/chat' for c in wire.calls), 1)
        self.assertIn('message_json_ascii', unseal(self.d, 'annotator', 'authorized--diagnostic'))

    def test_one_use_is_exhausted_by_a_hold_and_cannot_authorize_new_id(self):
        self.close()
        with self.assertRaises(Hold):
            OllamaAnnotation(self.wire(done_reason='length'), self.qconfig()).annotate(self.d, 'old', self.packet())
        self.ruling('once')
        wire = self.wire(done_reason='length'); adapter = OllamaAnnotation(wire, self.qconfig())
        with self.assertRaises(Hold): adapter.annotate(self.d, 'once', self.packet())
        self.assertTrue((self.d / 'qwen-rulings/once-used.json').is_file())
        wire.responses = self.inspect_responses()
        with self.assertRaises(Hold): adapter.annotate(self.d, 'once', self.packet())
        wire.responses = self.inspect_responses()
        with self.assertRaises(Hold): adapter.annotate(self.d, 'another', self.packet())
        self.assertEqual(sum(c[1] == '/api/chat' for c in wire.calls), 1)

    def test_diagnostic_persistence_error_holds_without_exposing_exception_text(self):
        wire = self.wire()
        with patch('pubharness.qwen_b.persist', side_effect=OSError('private diagnostic failure')):
            with self.assertRaises(Hold):
                OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'disk', self.packet())
        d = read_json(self.d / 'qwen-metrics/disk/outcome.json')
        self.assertEqual(d['diagnostics']['capture_status'], 'persistence_failed')
        self.assertNotIn('private diagnostic failure', json.dumps(d))
        self.assertFalse((self.d / 'sealed/annotator/disk.json').exists())

    def test_metadata_cli_is_local_and_interrupted_intent_stays_unknown(self):
        contract = render(self.packet())
        write_json(self.d / 'scoring/qwen-metrics/interrupted/intent.json',
                   {'identifier': 'interrupted', 'contract': public_contract(contract)})
        args = parser().parse_args(['--directory', str(self.d), 'qwen-diagnostics', '--id', 'interrupted'])
        with patch('phase_b.http_for', side_effect=AssertionError('No HTTP permitted')):
            result = run(args)
        self.assertEqual(result['status'], 'interrupted_or_unknown'); self.assertEqual(result['live_calls'], 0)

    def test_human_labels_and_reserved_suffix_fail_without_model_io(self):
        p = self.packet(); p['elements'][0]['material'] = 'PRIVATE_HUMAN_JUDGMENT'
        wire = phase.Wire()
        with self.assertRaises(Hold): OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'human', p)
        self.assertNotIn('PRIVATE_HUMAN_JUDGMENT', json.dumps(inspect_diagnostics(self.d, 'human')))
        with self.assertRaises(Hold): OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'x--diagnostic', self.packet())
        self.assertEqual(wire.calls, [])
