"""F's bounded local annotation contract. Pure rendering/validation; no I/O."""
from copy import deepcopy
import json
import math
import re
from .core import Hold, canonical, digest

VERSION = 'RGR-PUB/annotation/F/1'
OUTPUT_ENVELOPE = 5120
FORMAT_MARGIN = 512
SPECIAL_MARGIN = 32
REASON_WORDS = 16
REASON_CHARACTERS = 96
REASON_PATTERN = r"[A-Za-z0-9 .,;:!?()'/-]+"
PILOT_PACKET_SHA256 = '30690bbf5090d909d926253477231c12ef98cf3fcd117b294a6ace5ef4310ac1'
PILOT_OLD_MESSAGE_BYTES = 50171
SLOW_OUTPUT_RATE = 6144 / 1285.513898
CALIBRATION_PINS = {'model': 'qwen3:30B-a3b',
                    'digest': 'ad815644918f0eaab341c12b67837cc6dd4562342cdaf118f83d5d554cb37226',
                    'quantization': 'Q4_K_M', 'runtime_version': '0.40.21',
                    'template_sha256': '2d54db2b9bb29ce7db54fea63a891f5859603813c555b1f88b5e0994652897f9',
                    'num_ctx': 65536}
INSTRUCTION = (
    'Audit every supplied element against the complete sources, including accepted-as-is outputs. '
    'Do not infer human ratings. No tools or external sources. You propose labels, not adjudications. '
    'Return only one compact JSON object matching the supplied schema, with every packet element_id '
    'exactly once in packet order. No extra fields or source quotations. '
    'initial_material_correction and material are yes/no/unknown; category uses the schema vocabulary. '
    'uncertainty is yes if evidence or judgment is unresolved, no if resolved, or unknown if not assessed. '
    'Cite source_spans only by source_id and inclusive 1-based line_start/line_end from the numbered '
    'source views; at most two references per element. Reference only supplied sources. '
    'The saved source sha256 identifies the original source, before display line prefixes. '
    'If evidence is insufficient use unknown and explain briefly. reason is your own plain ASCII '
    'paraphrase, at most 16 whitespace-delimited words and 96 characters; no quotes or backslashes. '
    'Keep the semantic rubric unchanged. Do not copy source passages or the input into the response. '
    'Do not emit formatting or commentary outside JSON.')


def strict_json(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key')
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite JSON')))


def render(packet):
    """All sizing and generation use these exact schema/messages, never human scores."""
    from .models_b import positive_annotation, input_bound
    packet = positive_annotation(packet)
    if not isinstance(packet['elements'], list) or not packet['elements']:
        raise Hold('Annotation requires a nonempty complete element inventory')
    ids = [e.get('element_id') for e in packet['elements']]
    if (any(not isinstance(v, str) or not re.fullmatch(r'[A-Za-z0-9:_-]+', v) for v in ids)
            or len(set(ids)) != len(ids)):
        raise Hold('Annotation requires distinct exact element IDs')
    sources = packet['source_evidence']
    if not isinstance(sources, dict) or not sources:
        raise Hold('Annotation requires full source texts and source IDs')
    view, catalog = deepcopy(packet), {}
    for key, source in sources.items():
        if not isinstance(key, str) or not key or not isinstance(source, dict) or not isinstance(source.get('text'), str):
            raise Hold('Annotation source catalog requires text')
        original = source['text']
        numbered = '\n'.join(f'{i}|{line}' for i, line in enumerate(original.split('\n'), 1))
        if '\n'.join(line.split('|', 1)[1] for line in numbered.split('\n')) != original:
            raise Hold('Source line rendering did not round-trip')
        view['source_evidence'][key]['text'] = numbered
        catalog[key] = {
            'line_count': len(original.split('\n')), 'characters': len(original),
            'utf8_bytes': len(original.encode()), 'source_role': source.get('role'),
            'declared_source_sha256': source.get('sha256'),
            'original_text_sha256': digest(original.encode()), 'numbered_view_sha256': digest(numbered.encode()),
            'indexing': 'split literal LF, preserve empty/trailing lines; prefix decimal 1-based line + |',
            'round_trip_exact': True}
    maximum_line = max(v['line_count'] for v in catalog.values())
    reference = {'type': 'object', 'properties': {
        'source_id': {'type': 'string', 'enum': list(catalog)},
        'line_start': {'type': 'integer', 'minimum': 1, 'maximum': maximum_line},
        'line_end': {'type': 'integer', 'minimum': 1, 'maximum': maximum_line}},
        'required': ['source_id', 'line_start', 'line_end'], 'additionalProperties': False}
    ynu = {'type': 'string', 'enum': ['yes', 'no', 'unknown']}
    fields = {
        'element_id': {'type': 'string', 'enum': ids},
        'initial_material_correction': ynu,
        'category': {'type': 'string', 'enum': ['none', 'factual', 'overclaim', 'voice', 'placement',
                                              'version', 'preference', 'unknown']},
        'material': ynu, 'uncertainty': ynu,
        'source_spans': {'type': 'array', 'items': reference, 'maxItems': 2},
        'reason': {'type': 'string', 'minLength': 1, 'maxLength': REASON_CHARACTERS,
                   'pattern': '^' + REASON_PATTERN + '$'}}
    schema = {'type': 'object', 'properties': {
        'schema_version': {'type': 'string', 'const': VERSION},
        'elements': {'type': 'array', 'minItems': len(ids), 'maxItems': len(ids), 'items': {
            'type': 'object', 'properties': fields, 'required': list(fields), 'additionalProperties': False}}},
        'required': ['schema_version', 'elements'], 'additionalProperties': False}
    system = (INSTRUCTION + '\nSource line counts: ' +
              canonical({k: v['line_count'] for k, v in catalog.items()}).decode() +
              '\nResponse schema: ' + canonical(schema).decode())
    messages = [{'role': 'system', 'content': system}, {'role': 'user', 'content': canonical(view).decode()}]
    # Choose the widest valid reference, accounting for the particular source's line maximum.
    widest_ref = max(({'source_id': k, 'line_start': v['line_count'], 'line_end': v['line_count']}
                      for k, v in catalog.items()), key=lambda v: len(canonical(v)))
    widest = {'schema_version': VERSION, 'elements': [{
        'element_id': eid, 'initial_material_correction': 'unknown', 'category': 'preference',
        'material': 'unknown', 'uncertainty': 'unknown', 'source_spans': [widest_ref, widest_ref],
        'reason': 'x' * REASON_CHARACTERS} for eid in ids]}
    width = len(canonical(widest))
    reserve = math.ceil((width + FORMAT_MARGIN + SPECIAL_MARGIN) / 256) * 256
    return {'packet_sha256': digest(packet), 'numbered_view_sha256': digest(view),
            'element_ids': ids, 'source_catalog': catalog, 'source_catalog_sha256': digest(catalog),
            'schema': schema, 'schema_sha256': digest(schema), 'instruction_sha256': digest(INSTRUCTION.encode()),
            'messages': messages, 'messages_sha256': digest(messages),
            'input_token_upper_bound': input_bound(messages), 'message_utf8_bytes': len(canonical(messages)),
            'maximum_compact_response_bytes': width, 'content_byte_limit': width + FORMAT_MARGIN,
            'required_output_reserve': reserve, 'output_envelope': OUTPUT_ENVELOPE,
            'largest_study_packet_qualification': 'pending; manifest has no global maximum'}


def public_contract(contract):
    return {k: v for k, v in contract.items() if k not in ('messages', 'schema', 'source_catalog')}


def admit(contract, config):
    """Pre-I/O budget/context/time guards. Exact tokenizer evidence is hash-bound."""
    reserve = config['num_predict']
    if (type(reserve) is not int or not contract['required_output_reserve'] <= reserve <= OUTPUT_ENVELOPE
            or config['think'] is not False):
        raise Hold('F output envelope/reserve or non-thinking configuration not qualified')
    bound = contract['input_token_upper_bound']
    exact = config.get('token_measurements', {}).get(contract['messages_sha256'])
    if exact is not None:
        if (not isinstance(exact, dict) or set(exact) != {
                'input_tokens', 'model_digest', 'template_sha256', 'tokenizer_evidence_sha256', 'confirmed_by'}
                or exact['confirmed_by'] != 'Will' or exact['model_digest'] != config['digest']
                or exact['template_sha256'] != config['template_sha256']
                or not isinstance(exact['tokenizer_evidence_sha256'], str)
                or not re.fullmatch('[0-9a-f]{64}', exact['tokenizer_evidence_sha256'])
                or type(exact['input_tokens']) is not int or not 0 < exact['input_tokens'] <= bound):
            raise Hold('Exact-token measurement must bind this message/template/model and tokenizer evidence')
        bound = exact['input_tokens']
    if type(config['num_ctx']) is not int or config['num_ctx'] < bound + reserve:
        raise Hold('Configured num_ctx below complete packet bound plus output; no call made')
    if exact:
        planned_input, timing_basis = bound, 'exact-pinned-message-token-measurement'
    elif (contract['packet_sha256'] == PILOT_PACKET_SHA256 and contract['message_utf8_bytes'] <= 54152
          and all(config.get(k) == v for k, v in CALIBRATION_PINS.items())):
        planned_input = 12717 + max(0, contract['message_utf8_bytes'] - PILOT_OLD_MESSAGE_BYTES) + 4096
        timing_basis = 'same-pilot-source forecast: previous tokens + added bytes + 4096 contingency'
    else:
        planned_input, timing_basis = bound, 'conservative byte-bound; larger input requires qualification'
    seconds = planned_input / 60 + reserve / SLOW_OUTPUT_RATE + 60
    if seconds >= 1800:
        raise Hold('F packet timing not qualified within E; prospective measurement/ruling required')
    return {'effective_input_bound': bound, 'exact_measurement': exact,
            'measurement': 'exact-pinned-tokenizer' if exact else 'conservative-UTF8-bound',
            'timing_basis': timing_basis, 'planning_input_tokens': planned_input,
            'planning_seconds': seconds, 'timing_is_forecast': True}


def validate_response(text, contract):
    """Independent strict checks, including constraints absent from the old subset validator."""
    try:
        if not isinstance(text, str) or len(text.encode()) > contract['content_byte_limit']:
            raise ValueError()
        value = strict_json(text)
        if (not isinstance(value, dict) or set(value) != {'schema_version', 'elements'}
                or value['schema_version'] != VERSION or not isinstance(value['elements'], list)
                or len(value['elements']) != len(contract['element_ids'])):
            raise ValueError()
        fields = contract['schema']['properties']['elements']['items']['properties']
        for row, eid in zip(value['elements'], contract['element_ids']):
            if not isinstance(row, dict) or set(row) != set(fields) or row['element_id'] != eid:
                raise ValueError()
            for key in ('initial_material_correction', 'category', 'material', 'uncertainty'):
                if not isinstance(row[key], str) or row[key] not in fields[key]['enum']:
                    raise ValueError()
            reason = row['reason']
            if (not isinstance(reason, str) or not reason.strip() or len(reason) > REASON_CHARACTERS
                    or len(reason.split()) > REASON_WORDS or not re.fullmatch(REASON_PATTERN, reason)):
                raise ValueError()
            refs = row['source_spans']
            if not isinstance(refs, list) or len(refs) > 2:
                raise ValueError()
            for ref in refs:
                if (not isinstance(ref, dict) or set(ref) != {'source_id', 'line_start', 'line_end'}
                        or not isinstance(ref['source_id'], str)
                        or ref['source_id'] not in contract['source_catalog']
                        or type(ref['line_start']) is not int or type(ref['line_end']) is not int
                        or not 1 <= ref['line_start'] <= ref['line_end'] <=
                        contract['source_catalog'][ref['source_id']]['line_count']):
                    raise ValueError()
        return value
    except (ValueError, TypeError, KeyError, UnicodeError, OverflowError, RecursionError):
        raise Hold('Qwen response violates F schema/coverage/reference/reason/byte contract; no retry') from None
