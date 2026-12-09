"""Bound local Qwen packet requests (E) and structured/diagnostic contract (F)."""
import re
import time
from copy import deepcopy
from .core import Hold, canonical, digest, stamp, writable, write_json
from .annotation_f import render, admit, public_contract
from .diagnostics_f import paths as _paths, error_types as _error_types, empty, persist


class QwenPacketRequest(dict):
    """Explicit packet scope; JSON bytes contain only the existing Ollama body."""
    def __init__(self, config, packet, pins, *, output_limit=None):
        from .models_b import positive_annotation
        c = config
        packet = positive_annotation(packet)
        if (not isinstance(c['model'], str) or not c['model'].lower().startswith('qwen3')
                or ':' not in c['model'] or c['model'].endswith(':latest')):
            raise Hold('Explicit Qwen3 packet model required')
        for key in ('model', 'digest', 'quantization', 'runtime_version', 'num_ctx'):
            if pins.get(key) != c[key]:
                raise Hold('Qwen packet request differs from inspected pins')
        if (type(c['num_ctx']) is not int or not 0 < c['num_ctx'] <= pins['architecture_context']
                or not re.fullmatch(r'(sha256:)?[0-9a-f]{64}', c['digest'])
                or not re.fullmatch(r'[0-9a-f]{64}', c['template_sha256'])):
            raise Hold('Exact Qwen context/digest/template binding required')
        limit = c['num_predict'] if output_limit is None else output_limit
        if (type(c['num_predict']) is not int or not 1 <= c['num_predict'] <= 8192
                or type(limit) is not int or not 1 <= limit <= c['num_predict']
                or c['temperature'] != 0 or type(c['seed']) is not int or type(c['think']) is not bool):
            raise Hold('Bounded pinned Qwen packet settings required')
        self.contract = render(packet)
        self.admission = admit(self.contract, c)
        messages = self.contract['messages']
        super().__init__(model=c['model'], messages=messages, format=deepcopy(self.contract['schema']), stream=False,
                         think=c['think'], options={'num_ctx': c['num_ctx'], 'num_predict': limit,
                                                   'temperature': c['temperature'], 'seed': c['seed']})
        self.request_sha256 = digest(self)
        self.config_sha256 = digest(c)
        self.packet_sha256 = digest(packet)
        self.messages_sha256 = digest(messages)
        self.input_token_upper_bound = self.admission['effective_input_bound']
        self.standing_output_reserve = c['num_predict']
        self.pins = {key: deepcopy(pins[key]) for key in
                     ('model', 'digest', 'quantization', 'runtime_version', 'num_ctx', 'architecture_context')}
        self.pins['template_sha256'] = c['template_sha256']
        self.response_capture = None
        self._contract_sha256 = digest(self.contract)
        self._admission_sha256 = digest(self.admission)

    def assert_bound(self):
        if (digest(self) != self.request_sha256 or digest(self.contract) != self._contract_sha256
                or digest(self.admission) != self._admission_sha256):
            raise Hold('Qualified Qwen packet request changed before submission')

    def capture_received(self, value, *, complete):
        # Only transport's typed local-Qwen route calls this. Never part of request JSON.
        self.response_capture = {'bytes': bytes(value), 'complete': bool(complete)}


def _integer(value):
    return value if type(value) is int and value >= 0 else None


def record_validation(directory, identifier, status, error=None):
    write_json(_paths(directory, identifier) / 'validation.json',
               {'at': stamp(), 'status': status, 'reason_code': 'accepted' if status == 'pass' else 'held',
                'error_types': _error_types(error) if error else []},
               exclusive=True)


def generate_packet(http, directory, identifier, request):
    """One generation and one placement observation; persist metadata even on error.

    The caller owns authority and acceptance. Metadata is readable without closure;
    received raw local-model output is sealed separately before validation (F).
    """
    from .transport_b import QWEN_GENERATION_TIMEOUT_SECONDS
    if not isinstance(request, QwenPacketRequest):
        raise Hold('Qualified Qwen packet request required')
    request.assert_bound()
    location = _paths(directory, identifier)
    started = stamp()
    intent = {'kind': 'QWEN_F_ATTEMPT_METRICS', 'identifier': identifier, 'started_at': started,
              'timeout_seconds': QWEN_GENERATION_TIMEOUT_SECONDS,
              'request_sha256': request.request_sha256, 'config_sha256': request.config_sha256,
              'packet_sha256': request.packet_sha256, 'messages_sha256': request.messages_sha256,
              'pins': request.pins, 'requested_output_limit': request['options']['num_predict'],
              'standing_output_reserve': request.standing_output_reserve,
              'input_token_upper_bound': request.input_token_upper_bound,
              'already_loaded_before_call': None, 'automatic_retry': False,
              'generated_text_retained': None, 'contract': public_contract(request.contract),
              'admission': request.admission, 'diagnostics': empty(len(request.contract['element_ids']))}
    # Exclusive pre-submit record prevents this metrics identity from submitting twice.
    write_json(location / 'intent.json', intent, exclusive=True)
    metrics = {**intent, 'generation_error_types': [], 'placement_error_types': []}
    raw = None
    generation_error = None
    begin = time.monotonic()
    try:
        raw = http.request('POST', '/api/chat', request)
    except Exception as error:
        generation_error = error
        metrics['generation_error_types'] = _error_types(error)
    metrics['request_wall_seconds'] = time.monotonic() - begin
    metrics['completed_or_error_at'] = stamp()
    diagnostic_error = None
    try:
        metrics['diagnostics'] = persist(directory, identifier, request, raw)
        metrics['generated_text_retained'] = metrics['diagnostics']['raw_sidecar'] is not None
    except Exception as error:
        diagnostic_error = error
        metrics['diagnostic_error_types'] = _error_types(error)
        metrics['diagnostics']['capture_status'] = 'persistence_failed'
        metrics['generated_text_retained'] = None
    response = raw if isinstance(raw, dict) else {}
    metrics['response_received'] = generation_error is None
    metrics['model_matches_pin'] = response.get('model') == request['model'] if response else None
    metrics['done'] = response.get('done') is True if response else None
    finish = response.get('done_reason')
    metrics['done_reason'] = finish if finish in ('stop', 'length', 'load', 'unload') else None
    for key in ('prompt_eval_count', 'eval_count', 'load_duration', 'prompt_eval_duration',
                'eval_duration', 'total_duration'):
        value = _integer(response.get(key))
        metrics[key] = value
        if key.endswith('_duration'):
            metrics[key + '_seconds'] = value / 1e9 if value is not None else None
    metrics['unavailable_metrics'] = {key: ('response_absent' if generation_error is not None
                                          else 'missing_or_invalid_response_field')
                                      for key in ('prompt_eval_count', 'eval_count', 'load_duration',
                                                  'prompt_eval_duration', 'eval_duration', 'total_duration')
                                      if metrics[key] is None}
    metrics['duration_unit'] = 'Ollama nanoseconds; derived seconds stored separately'
    placement = {'observed_at': stamp(), 'matching_models': None, 'context_length': None,
                 'size': None, 'size_vram': None, 'placement': 'unknown',
                 'basis': 'Ollama /api/ps allocation, not peak process RAM', 'timeout_seconds': 120}
    placement_begin = time.monotonic()
    try:
        ps = http.request('GET', '/api/ps')
        loaded = [entry for entry in ps['models'] if entry.get('name') == request['model']
                  and entry.get('digest') == request.pins['digest']]
        placement['matching_models'] = len(loaded)
        if len(loaded) == 1:
            for key in ('context_length', 'size', 'size_vram'):
                placement[key] = _integer(loaded[0].get(key))
            vram = placement['size_vram']
            placement['placement'] = 'cpu' if vram == 0 else 'gpu_or_mixed' if vram is not None else 'unknown'
    except Exception as error:
        metrics['placement_error_types'] = _error_types(error)
    placement['wall_seconds'] = time.monotonic() - placement_begin
    metrics['placement'] = placement
    metrics['validation_disposition'] = 'transport_error' if generation_error else 'pending_caller_validation'
    write_json(location / 'outcome.json', metrics, exclusive=True)
    if diagnostic_error is not None:
        raise Hold('Qwen diagnostic persistence failed; annotation held') from None
    if generation_error is not None:
        raise generation_error
    return raw, metrics
