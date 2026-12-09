"""Offline E timeout boundaries, durable metrics, and unchanged holds."""
from contextlib import nullcontext
from copy import deepcopy
import json
from types import SimpleNamespace
import test_phase_b as phase_b_tests
from test_phase_b import Wire
from pubharness.core import Hold, read_json
from pubharness.models_b import OllamaAnnotation
from pubharness.qwen_b import QwenPacketRequest, generate_packet
from pubharness.transport_b import HTTP, Ambiguous, QWEN_GENERATION_TIMEOUT_SECONDS


class QwenETests(phase_b_tests.Fixture):
    qconfig = phase_b_tests.ModelTests.qconfig
    packet = phase_b_tests.ModelTests.packet
    inspect_responses = phase_b_tests.ModelTests.inspect_responses

    def pins(self):
        c = self.qconfig()
        return {**{k: c[k] for k in ('model', 'digest', 'quantization', 'runtime_version', 'num_ctx')},
                'architecture_context': 40960}

    def request(self, **changes):
        return QwenPacketRequest({**self.qconfig(), **changes}, self.packet(), self.pins(), output_limit=1)

    def response(self, **changes):
        return {'model': 'qwen3:8b', 'done': True, 'done_reason': 'stop', 'prompt_eval_count': 200,
                'eval_count': 1, 'load_duration': 2_000_000_000, 'prompt_eval_duration': 3_000_000_000,
                'eval_duration': 4_000_000_000, 'total_duration': 9_000_000_000,
                'message': {'content': '{"audit":"DO_NOT_PERSIST_GENERATED_TEXT"}'}, **changes}

    def placement(self, **changes):
        return {'models': [{'name': 'qwen3:8b', 'digest': 'a' * 64, 'context_length': 32768,
                            'size': 123456, 'size_vram': 0, **changes}]}

    def measured_timeout(self, method, path, data):
        captured = []
        class Opener:
            def open(self, req, **kwargs):
                captured.append(kwargs['timeout'])
                return nullcontext(SimpleNamespace(read=lambda n: b'{}'))
        http = HTTP('http://127.0.0.1:11434', operator='Will', allow_live=True)
        http.opener = Opener()
        http.request(method, path, data)
        return captured

    def test_qualified_packet_only_gets_1800(self):
        request = self.request()
        self.assertEqual(QWEN_GENERATION_TIMEOUT_SECONDS, 1800)
        self.assertEqual(self.measured_timeout('POST', '/api/chat', request), [1800])
        self.assertEqual(self.measured_timeout('POST', '/api/chat', dict(request)), [120])
        self.assertEqual(self.measured_timeout('POST', '/api/chat', {'model': 'other:8b'}), [120])

    def test_local_metadata_and_unsupported_generate_stay_120(self):
        for method, path, data in [('GET', '/api/version', None), ('GET', '/api/tags', None),
                                   ('POST', '/api/show', {'model': 'qwen3:8b'}), ('GET', '/api/ps', None),
                                   ('POST', '/api/generate', {'model': 'qwen3:8b', 'prompt': 'test'})]:
            with self.subTest(path=path):
                self.assertEqual(self.measured_timeout(method, path, data), [120])

    def test_qualified_packet_cannot_change_route_or_host(self):
        for base, method, path in [('https://api.mistral.ai', 'POST', '/v1/chat/completions'),
                                   ('http://127.0.0.1:11434', 'POST', '/api/show'),
                                   ('http://127.0.0.1:11434', 'GET', '/api/chat')]:
            http = HTTP(base, operator='Will', allow_live=True)
            class NoIO:
                def open(self, *args, **kwargs):
                    raise AssertionError('Unexpected transport I/O')
            http.opener = NoIO()
            with self.assertRaises(Hold):
                http.request(method, path, self.request())

    def test_changed_body_holds_before_io(self):
        request = self.request(); request['options']['num_ctx'] = 4096
        with self.assertRaises(Hold):
            self.measured_timeout('POST', '/api/chat', request)

    def test_pin_settings_and_label_guards(self):
        for change in ({'runtime_version': 'drift'}, {'digest': 'b' * 64}, {'model': 'qwen4:8b'},
                       {'temperature': 1}, {'num_ctx': 999999}, {'num_predict': 0}):
            with self.subTest(change=change), self.assertRaises(Hold):
                self.request(**change)
        packet = self.packet(); packet['will_labels'] = 'private'
        with self.assertRaises(Hold):
            QwenPacketRequest(self.qconfig(), packet, self.pins())

    def test_full_reserve_or_one_token_keeps_messages_and_config(self):
        config = self.qconfig(); original = deepcopy(config)
        full = QwenPacketRequest(config, self.packet(), self.pins())
        short = QwenPacketRequest(config, self.packet(), self.pins(), output_limit=1)
        self.assertEqual(full['options']['num_predict'], 4096)
        self.assertEqual(short['options']['num_predict'], 1)
        self.assertEqual(short.messages_sha256, full.messages_sha256)
        self.assertEqual(config, original)
        self.assertNotIn('timeout', config)

    def test_success_metrics_duration_placement_without_text(self):
        wire = Wire([self.response(), self.placement()])
        _, metrics = generate_packet(wire, self.d, 'success', self.request())
        self.assertEqual(metrics['prompt_eval_count'], 200)
        self.assertEqual(metrics['load_duration_seconds'], 2)
        self.assertEqual(metrics['placement']['placement'], 'cpu')
        self.assertEqual(metrics['placement']['context_length'], 32768)
        self.assertGreaterEqual(metrics['request_wall_seconds'], 0)
        self.assertEqual(len(wire.calls), 2)
        for path in (self.d / 'qwen-metrics').rglob('*.json'):
            self.assertNotIn('DO_NOT_PERSIST_GENERATED_TEXT', path.read_text())

    def test_transport_error_records_unknowns_and_one_ps_without_retry(self):
        wire = Wire([Ambiguous('DO_NOT_PERSIST_RAW_ERROR'), self.placement()])
        with self.assertRaises(Ambiguous):
            generate_packet(wire, self.d, 'timeout', self.request())
        result = read_json(self.d / 'qwen-metrics/timeout/outcome.json')
        for key in ('prompt_eval_count', 'eval_count', 'load_duration'):
            self.assertIsNone(result[key])
        self.assertEqual(result['generation_error_types'], ['Ambiguous'])
        self.assertEqual([c[1] for c in wire.calls], ['/api/chat', '/api/ps'])
        self.assertNotIn('DO_NOT_PERSIST_RAW_ERROR', json.dumps(result))
        with self.assertRaises(FileExistsError):
            generate_packet(wire, self.d, 'timeout', self.request())
        self.assertEqual(len(wire.calls), 2)

    def test_ps_error_preserves_counts_but_annotation_holds(self):
        wire = Wire(self.inspect_responses() + [self.response(), Ambiguous('fake ps error')])
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'ps-error', self.packet())
        metrics = read_json(self.d / 'qwen-metrics/ps-error/outcome.json')
        self.assertEqual(metrics['prompt_eval_count'], 200)
        self.assertEqual(metrics['placement_error_types'], ['Ambiguous'])
        self.assertIsNone(metrics['placement']['context_length'])
        self.assertFalse((self.d / 'sealed/annotator/ps-error.json').exists())

    def test_nonstop_and_malformed_results_keep_counts_and_hold(self):
        for identifier, change in [('length', {'done_reason': 'length'}),
                                   ('malformed', {'message': {'content': 'not json'}})]:
            wire = Wire(self.inspect_responses() + [self.response(**change), self.placement()])
            store = self.d / identifier  # Independent negative fixtures, not a recovery attempt.
            with self.assertRaises(Hold):
                OllamaAnnotation(wire, self.qconfig()).annotate(store, identifier, self.packet())
            path = store / 'qwen-metrics' / identifier
            self.assertEqual(read_json(path / 'outcome.json')['prompt_eval_count'], 200)
            self.assertEqual(read_json(path / 'validation.json')['status'], 'hold')
            self.assertEqual(sum(c[1] == '/api/chat' for c in wire.calls), 1)

    def test_missing_counters_remain_unknown(self):
        _, metrics = generate_packet(Wire([{'model': 'qwen3:8b', 'done': True}, self.placement()]),
                                     self.d, 'missing', self.request())
        for key in ('prompt_eval_count', 'eval_count', 'load_duration_seconds'):
            self.assertIsNone(metrics[key])

    def test_wrong_context_never_accepts_annotation(self):
        wire = Wire(self.inspect_responses() + [self.response(), self.placement(context_length=4096)])
        with self.assertRaises(Hold):
            OllamaAnnotation(wire, self.qconfig()).annotate(self.d, 'context', self.packet())
        self.assertEqual(read_json(self.d / 'qwen-metrics/context/validation.json')['status'], 'hold')
        self.assertFalse((self.d / 'sealed/annotator/context.json').exists())
