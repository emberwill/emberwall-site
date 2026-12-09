"""Unsealed numeric diagnostics and closure-gated raw local-Qwen evidence (F)."""
import base64
import json
import re
from .core import Hold, canonical, digest, file_hash, read_json, stamp, writable, write_json
from .annotation_f import strict_json

SUFFIX = '--diagnostic'
RAW_KIND = 'ANNOTATOR_ATTEMPT_DIAGNOSTIC_RAW_NOT_ACCEPTED_RESULT'


def paths(directory, identifier):
    if (not isinstance(identifier, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', identifier)
            or identifier.endswith(SUFFIX)):
        raise Hold('Simple Qwen identity required; diagnostic suffix is reserved')
    return writable(directory) / 'qwen-metrics' / identifier


def error_types(error):
    result = []
    while error is not None and type(error).__name__ not in result:
        result.append(type(error).__name__)
        error = error.__cause__ or error.__context__
    return result


def empty(expected=None):
    return {'response_bytes_received': None, 'response_complete': None,
            'response_utf8_bytes': None, 'response_sha256': None, 'envelope_json_parsed': None,
            'content': {'status': 'unavailable', 'characters': None, 'utf8_bytes': None, 'sha256': None},
            'thinking': {'status': 'unavailable', 'characters': None, 'utf8_bytes': None, 'sha256': None},
            'content_json_parsed': None, 'parse_error_type': None, 'parse_error_position': None,
            'expected_elements': expected, 'parsed_rows': None, 'covered_expected_ids': None,
            'missing_ids': None, 'duplicate_ids': None, 'extra_ids': None,
            'repetition': {'algorithm': 'casefold ASCII word eight-grams; repeated/total',
                           'sequences': None, 'unique_sequences': None, 'repeated_fraction': None,
                           'status': 'unavailable', 'acceptance_gate': False},
            'raw_sidecar': None, 'capture_status': 'not_submitted', 'closure_binding_status': 'unbound'}


def record_preflight(directory, identifier, error, contract=None, *, config_sha256=None):
    from .annotation_f import public_contract
    location = paths(directory, identifier)
    # A repeat cannot rewrite an older attempt or turn a submitted intent into preflight.
    if any((location / n).exists() for n in ('intent.json', 'preflight.json')):
        return
    d = empty(len(contract['element_ids']) if contract else None)
    write_json(location / 'preflight.json', {
        'kind': 'QWEN_F_PREFLIGHT_HOLD_NOT_SUBMITTED', 'identifier': identifier, 'at': stamp(),
        'packet_sha256': contract['packet_sha256'] if contract else None,
        'config_sha256': config_sha256,
        'contract': public_contract(contract) if contract else None,
        'status': 'hold', 'reason_code': 'preflight_hold', 'error_types': error_types(error),
        'generation_submitted': False, 'diagnostics': d, 'automatic_retry': False}, exclusive=True)


def _field(value, present):
    if not present:
        return {'status': 'absent', 'characters': None, 'utf8_bytes': None, 'sha256': None}
    if not isinstance(value, str):
        return {'status': 'wrong_type', 'characters': None, 'utf8_bytes': None, 'sha256': None}
    try:
        b = value.encode('utf-8')
    except UnicodeError:
        return {'status': 'undecodable', 'characters': len(value), 'utf8_bytes': None, 'sha256': None}
    return {'status': 'received' if value else 'empty', 'characters': len(value),
            'utf8_bytes': len(b), 'sha256': digest(b)}


def summarize(raw, capture, contract):
    result = empty(len(contract['element_ids']))
    result['capture_status'] = 'response_absent'
    if capture is not None:
        wire = capture['bytes']
        result.update(response_bytes_received=bool(wire), response_complete=capture['complete'],
                      response_utf8_bytes=len(wire), response_sha256=digest(wire),
                      capture_status='complete' if capture['complete'] else 'incomplete')
        try:
            strict_json(wire)
            result['envelope_json_parsed'] = True
        except (ValueError, TypeError, UnicodeError, RecursionError):
            result['envelope_json_parsed'] = False
    elif raw is not None:
        result['capture_status'] = 'decoded_response_only_wire_bytes_unavailable'
    if isinstance(raw, dict):
        if result['envelope_json_parsed'] is None:
            result['envelope_json_parsed'] = True
        message = raw.get('message')
        message = message if isinstance(message, dict) else {}
        for key in ('content', 'thinking'):
            result[key] = _field(message.get(key), key in message)
        text = message.get('content')
        if isinstance(text, str):
            words = re.findall(r'[A-Za-z0-9_]+', text.casefold())
            grams = [tuple(words[i:i + 8]) for i in range(max(0, len(words) - 7))]
            result['repetition'].update(sequences=len(grams), unique_sequences=len(set(grams)),
                repeated_fraction=(len(grams) - len(set(grams))) / len(grams) if grams else None,
                status='measured' if grams else 'insufficient_data')
            try:
                value = strict_json(text)
                result['content_json_parsed'] = True
                rows = value.get('elements') if isinstance(value, dict) else None
                if isinstance(rows, list):
                    ids = [r.get('element_id') for r in rows if isinstance(r, dict)
                           and isinstance(r.get('element_id'), str)]
                    expected = set(contract['element_ids'])
                    result.update(parsed_rows=len(rows), covered_expected_ids=len(set(ids) & expected),
                                  missing_ids=len(expected - set(ids)), duplicate_ids=len(ids) - len(set(ids)),
                                  extra_ids=len(set(ids) - expected))
            except (ValueError, TypeError, UnicodeError, RecursionError) as error:
                result.update(content_json_parsed=False, parse_error_type=type(error).__name__,
                              parse_error_position=error.pos if isinstance(error, json.JSONDecodeError) else None)
    return result


def closure_identity(directory, packet_sha256, ids):
    directory = writable(directory)
    marker_path, frozen = directory / 'scoring-closure.json', directory / 'pre-annotator-scoring.json'
    if not marker_path.is_file() or not frozen.is_file():
        raise Hold('Corresponding hashed human scoring closure is required')
    marker = read_json(marker_path)
    if marker.get('scoring_sha256') != file_hash(frozen):
        raise Hold('Pre-annotator scoring changed after closure')
    human = read_json(frozen)
    human_ids = [r.get('element_id') for r in human.get('elements', [])]
    if human.get('principal') != 'Will' or human_ids != ids:
        raise Hold('Human closure does not cover this exact annotation element inventory')
    return {'principal': 'Will', 'packet_sha256': packet_sha256, 'element_ids_sha256': digest(ids),
            'closure_file_sha256': file_hash(marker_path), 'scoring_file_sha256': file_hash(frozen)}


def persist(directory, identifier, request, raw):
    """Keep received text before finish/schema checks. Open metadata has only counts/hashes."""
    from .records import seal
    location = paths(directory, identifier)
    capture = request.response_capture
    result = summarize(raw, capture, request.contract)
    binding_path = location / 'closure-binding.json'
    result['closure_binding_status'] = 'recorded' if binding_path.is_file() else 'unbound'
    payload = {'kind': RAW_KIND, 'identifier': identifier, 'packet_sha256': request.packet_sha256,
               'request_sha256': request.request_sha256, 'messages_sha256': request.messages_sha256,
               'schema_sha256': request.contract['schema_sha256'], 'config_sha256': request.config_sha256,
               'message_json_ascii': json.dumps(raw.get('message'), ensure_ascii=True) if isinstance(raw, dict) else None,
               'wire_bytes_base64': base64.b64encode(capture['bytes']).decode('ascii') if capture else None,
               'wire_complete': capture['complete'] if capture else None}
    if raw is not None or capture is not None:
        sealed = seal(directory, 'annotator', identifier + SUFFIX, payload)
        result['raw_sidecar'] = {'identifier': identifier + SUFFIX, 'sha256': sealed['sha256'],
                                 'path': 'sealed/annotator/' + identifier + SUFFIX + '.json'}
    index = {'kind': 'QWEN_F_DIAGNOSTIC_INDEX', 'identifier': identifier, 'at': stamp(),
             'packet_sha256': request.packet_sha256, 'element_ids_sha256': digest(request.contract['element_ids']),
             'raw_sidecar': result['raw_sidecar'], 'diagnostics': result}
    write_json(location / 'diagnostics.json', index, exclusive=True)
    return result


def bind_closure(directory, identifier, packet, *, operator):
    """Explicit local operator association; no model call and no human-file edits."""
    from .annotation_f import render
    if operator != 'Will':
        raise Hold('Will must confirm the packet/closure association')
    contract = render(packet)
    location = paths(directory, identifier)
    index = read_json(location / 'diagnostics.json')
    if (index['packet_sha256'] != contract['packet_sha256']
            or index['element_ids_sha256'] != digest(contract['element_ids'])):
        raise Hold('Diagnostic attempt belongs to a different packet')
    identity = closure_identity(directory, contract['packet_sha256'], contract['element_ids'])
    binding = location / 'closure-binding.json'
    if binding.exists():
        if read_json(binding) != identity:
            raise Hold('Existing diagnostic closure association differs')
    else:
        write_json(binding, identity, exclusive=True)
    return {'bound': True, 'binding_sha256': file_hash(binding)}


def unseal_diagnostic(directory, identifier):
    directory = writable(directory)
    if not identifier.endswith(SUFFIX):
        raise Hold('Diagnostic identity required')
    original = identifier[:-len(SUFFIX)]
    location = paths(directory, original)
    binding_path = location / 'closure-binding.json'
    if not binding_path.is_file():
        raise Hold('Bind the corresponding packet and hashed human closure before raw diagnostic access')
    binding = read_json(binding_path)
    marker, frozen = directory / 'scoring-closure.json', directory / 'pre-annotator-scoring.json'
    if not marker.is_file() or not frozen.is_file():
        raise Hold('Human scoring closure is required for raw diagnostics')
    ids = [r.get('element_id') for r in read_json(frozen).get('elements', [])]
    current = closure_identity(directory, binding.get('packet_sha256'), ids)
    index = read_json(location / 'diagnostics.json')
    if (current != binding or binding['packet_sha256'] != index['packet_sha256']
            or binding['element_ids_sha256'] != index['element_ids_sha256']):
        raise Hold('Diagnostic packet/closure binding changed or is unrelated')
    sidecar = index.get('raw_sidecar')
    if not sidecar or sidecar['identifier'] != identifier:
        raise Hold('No received raw output is available')
    path = directory / 'sealed/annotator' / (identifier + '.json')
    if file_hash(path) != sidecar['sha256']:
        raise Hold('Raw diagnostic seal changed')
    payload = read_json(path)['payload']
    if payload.get('kind') != RAW_KIND or payload.get('packet_sha256') != binding['packet_sha256']:
        raise Hold('Diagnostic seal identity differs')
    return payload


def inspect_diagnostics(directory, identifier):
    """Read-only even for interrupted attempts; never regenerate or expose model labels."""
    location = paths(directory, identifier)
    if (location / 'preflight.json').is_file():
        return read_json(location / 'preflight.json')
    result = {'identifier': identifier, 'status': 'interrupted_or_unknown', 'automatic_retry': False}
    for name in ('intent', 'outcome', 'validation', 'diagnostics'):
        p = location / (name + '.json')
        if p.is_file():
            result[name] = read_json(p)
    if 'intent' not in result:
        raise Hold('No diagnostic attempt record exists')
    if 'validation' in result:
        result['status'] = result['validation']['status']
    return result
