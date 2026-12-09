"""G's preregistered, source-only ten-unit qualification contract. No network."""
from copy import deepcopy
from decimal import Decimal
import re
from .core import ROOT, Hold, canonical, digest, file_hash, read_json
from .annotation_f import REASON_PATTERN, strict_json
from .research_time_g import SHA256 as AMENDMENT

VERSION = 'RGR-PUB/annotation/G/1'
EVIDENCE = ROOT / 'records/phase-b2/research-time-20261207'
BANSAL = 'PRACTICE:assuring-the-reading:reading_entry'
PILOT = ROOT / 'work/will-scoring-pilot-20261207-s01'
PINS = (
    ('openai-sol61', 'gpt-6.1-sol', 'https://api.openai.com/v1/responses', 'OPENAI_API_KEY'),
    ('mistral-glm54', 'zai-glm-5-4', 'https://api.mistral.ai/v1/chat/completions', 'MISTRAL_API_KEY'),
    ('mistral-deepseek41', 'deepseek-v4-1-flash-1017', 'https://api.mistral.ai/v1/chat/completions', 'MISTRAL_API_KEY'),
    ('cohere-commandaplus', 'command-a-plus-05-2026', 'https://api.cohere.com/v2/chat', 'COHERE_API_KEY'))


def frozen():
    if file_hash(EVIDENCE / 'proposal-manifest.json') != '81808f657749b3270337bd0f28c959a54426b87d0d68301b39742cd1ef4dfbce':
        raise Hold('G registered proposal manifest changed')
    manifest = read_json(EVIDENCE / 'proposal-manifest.json')
    names = ['candidate-registry.proposed.json', 'pass-bar.proposed.json',
             'qualification-packet.proposed.json', 'response-schema.proposed.json',
             'instruction.proposed.txt', 'packet-derivation.proposed.json']
    if file_hash(ROOT.parent / 'protocol/PROTOCOL-AMENDMENT-G-2026-12-07.md') != AMENDMENT:
        raise Hold('Exact G adoption required')
    for name in names:
        if file_hash(EVIDENCE / name) != manifest['files'][name]:
            raise Hold('Preregistered G input/rule changed')
    candidates = read_json(EVIDENCE / names[0])['candidates']
    if tuple((c['candidate_id'], c['exact_requested_model_id'], c['endpoint'],
              c['credential_name_only']) for c in candidates) != PINS:
        raise Hold('G permits exactly four named pins, routes and key names')
    return candidates, read_json(EVIDENCE / 'pass-bar.proposed.json')


def render():
    frozen()
    derivation = read_json(EVIDENCE / 'packet-derivation.proposed.json')
    original = read_json(PILOT / 'annotation-packet.json')
    if digest(original) != derivation['original_packet_sha256']:
        raise Hold('Original pilot packet changed')
    packet = read_json(EVIDENCE / 'qualification-packet.proposed.json')
    expected = deepcopy(original)
    expected['elements'] = [r for r in expected['elements'] if r['element_id'] != BANSAL]
    if packet != expected or len(original['elements']) != 11 or len(packet['elements']) != 10:
        raise Hold('G must exclude Bansal only, retaining both full sources and remaining fields')
    ids = [r['element_id'] for r in packet['elements']]
    schema = read_json(EVIDENCE / 'response-schema.proposed.json')
    instruction = (EVIDENCE / 'instruction.proposed.txt').read_text(encoding='utf-8').removesuffix('\n')
    view, catalog = deepcopy(packet), {}
    for sid, source in packet['source_evidence'].items():
        text = source['text']
        numbered = '\n'.join(f'{i}|{line}' for i,line in enumerate(text.split('\n'),1))
        if '\n'.join(line.split('|',1)[1] for line in numbered.split('\n')) != text:
            raise Hold('Numbered source does not round trip')
        view['source_evidence'][sid]['text'] = numbered
        catalog[sid] = {'line_count': len(text.split('\n')), 'text_sha256': digest(text.encode())}
    system = instruction + '\nSource line counts: ' + canonical({k:v['line_count'] for k,v in catalog.items()}).decode()
    system += '\nResponse schema: ' + canonical(schema).decode()
    messages = [{'role':'system','content':system}, {'role':'user','content':canonical(view).decode()}]
    if (digest(messages) != derivation['common_messages_sha256'] or
            len(canonical(messages)) != derivation['common_messages_utf8_bytes']):
        raise Hold('G messages differ from preregistration')
    return {'schema':schema, 'messages':messages, 'source_catalog':catalog, 'element_ids':ids,
            'packet_sha256':digest(packet), 'original_packet_sha256':digest(original),
            'messages_sha256':digest(messages), 'schema_sha256':digest(schema),
            'source_catalog_sha256':digest(catalog), 'exclusion_map_sha256':digest(derivation),
            'message_utf8_bytes':len(canonical(messages)), 'input_reservation':65536,
            'maximum_output_tokens':16384, 'content_byte_limit':8192}


def request(candidate, contract):
    candidates, _ = frozen()
    if candidate not in candidates:
        raise Hold('Candidate settings cannot be adapted after registration')
    index = candidate['run_order']
    body = {'model':candidate['exact_requested_model_id'], **deepcopy(candidate['settings_proposed'])}
    schema = deepcopy(contract['schema'])
    if index == 1:
        body.update(input=contract['messages'], text={'format':{
            'type':'json_schema','name':'rgr_pub_annotation_g','strict':True,'schema':schema}})
    else:
        body['messages'] = contract['messages']
        if index in (2,3):
            body['response_format'] = {'type':'json_schema','json_schema':{
                'name':'rgr_pub_annotation_g','strict':True,'schema':schema}}
        else:
            body['response_format'] = {'type':'json_object','schema':schema}
    size = len(canonical(body))
    # Explicit conservative byte reservation and framing contingency, not a measured tokenizer claim.
    if size + 4096 > 65536 or 65536 + 16384 > 128000:
        raise Hold('Full provider envelope exceeds registered input/context reservation; no truncation')
    return {'candidate_id':candidate['candidate_id'], 'endpoint':candidate['endpoint'],
            'body':body, 'body_sha256':digest(body), 'body_utf8_bytes':size,
            'input_reservation_tokens':65536,'template_framing_contingency':4096,
            'token_bound_qualification':'conservative bytes plus framing; provider tokenizer not measured',
            'maximum_output_tokens':16384,'timeout_seconds':600,'schema_enforced':True,
            'messages_sha256':contract['messages_sha256'], 'amendment_sha256':AMENDMENT}


def validate_response(text, contract):
    try:
        if not isinstance(text,str) or len(text.encode()) > contract['content_byte_limit']:
            raise ValueError()
        value = strict_json(text)
        if (type(value) is not dict or set(value) != {'schema_version','elements'}
                or value['schema_version'] != VERSION or type(value['elements']) is not list
                or len(value['elements']) != len(contract['element_ids'])):
            raise ValueError()
        fields = contract['schema']['properties']['elements']['items']['properties']
        for row, eid in zip(value['elements'],contract['element_ids']):
            if type(row) is not dict or set(row) != set(fields) or row['element_id'] != eid:
                raise ValueError()
            for field in ('initial_material_correction','category','material','uncertainty'):
                if type(row[field]) is not str or row[field] not in fields[field]['enum']:
                    raise ValueError()
            if row['initial_material_correction'] != row['material']:
                raise ValueError()
            if ((row['category']=='none' and row['material']!='no')
                    or (row['material']=='yes' and row['category'] in ('none','unknown'))
                    or (row['category']=='unknown' and row['material']!='unknown')):
                raise ValueError()
            reason = row['reason']
            if (type(reason) is not str or not reason.strip() or len(reason)>96
                    or len(reason.split())>16 or not re.fullmatch(REASON_PATTERN,reason)):
                raise ValueError()
            refs = row['source_spans']
            if type(refs) is not list or len(refs)>2:
                raise ValueError()
            for ref in refs:
                if (type(ref) is not dict or set(ref) != {'source_id','line_start','line_end'}
                        or type(ref['source_id']) is not str or ref['source_id'] not in contract['source_catalog']
                        or type(ref['line_start']) is not int or type(ref['line_end']) is not int
                        or not 1<=ref['line_start']<=ref['line_end']<=contract['source_catalog'][ref['source_id']]['line_count']
                        or ref['line_end']-ref['line_start']+1>8):
                    raise ValueError()
        return value
    except (KeyError, ValueError, TypeError, UnicodeError, OverflowError, RecursionError):
        raise Hold('G structural/coverage/source/reason/coherence gate failed; no repair or retry') from None


def qualify(labels, semantic_reviews):
    """Semantic reviews cite actual returned reasons; no keyword proxy for correctness."""
    _, bar = frozen()
    rows = {r['element_id']:r for r in labels['elements']}
    anchors=[]
    for anchor in bar['positive_anchors']:
        row = rows[anchor['element_id']]
        review = semantic_reviews.get(anchor['element_id'], {})
        source = any(ref['source_id']==s['source_id'] and ref['line_start']<=s['line']<=ref['line_end']
                     for ref in row['source_spans'] for s in anchor['supporting_sources'])
        correct = review.get('correct_problem') is True and bool(review.get('reason'))
        flags = all(row[k]==v for k,v in anchor['required'].items())
        passed = flags and row['category'] in anchor['allowed_categories'] and source and correct
        anchors.append({'element_id':anchor['element_id'],'passed':passed,'returned_category':row['category'],
                        'human_category':'overclaim','flags':flags,'source_support':source,'semantic_review':review})
    unsupported, unresolved = [], []
    for eid in bar['negative_controls']:
        row=rows[eid]
        if row['material']=='yes':
            review=semantic_reviews.get(eid,{})
            # Unsupported and unresolved flags both prevent qualification; never silently overrule Will.
            if review.get('source_supported_material_defect') is not True:
                unsupported.append(eid)
            elif review.get('confirmed_by') != 'Will':
                unresolved.append(eid)
    return {'passed':all(a['passed'] for a in anchors) and not unsupported and not unresolved,
            'anchors':anchors,'unsupported_material_flags':unsupported,'unresolved_material_flags':unresolved,
            'negative_control_unknowns':[eid for eid in bar['negative_controls'] if rows[eid]['material']=='unknown'],
            'claim':'practice calibration only; no evaluated-occurrence agreement statistic',
            'human_only':[BANSAL], 'original_labels_unchanged':True,'final_adjudicator':'Will'}


def select(results):
    candidates,_=frozen()
    if [r['candidate_id'] for r in results] != [c['candidate_id'] for c in candidates]:
        raise Hold('All four candidate outcomes must be reported in registered order')
    passers=[(c,r) for c,r in zip(candidates,results) if r.get('passed') is True]
    def key(pair):
        c,r=pair
        terms=r.get('terms_rank',2)
        return (*c['independence_sort_tuple'],Decimal(c['cost_tiebreak_reference_USD']),
                int(c['candidate_id']=='mistral-deepseek41'),terms,c['candidate_id'])
    selected=min(passers,key=key)[0]['candidate_id'] if passers else None
    return {'selected_candidate':selected, 'scoring_mode':'annotator-proposes-Will-adjudicates' if selected else 'human-only',
            'passers':[c['candidate_id'] for c,r in passers], 'all_results_reported':True,
            'human_only':[BANSAL], 'practice_only':True,'evaluated_occurrence_agreement_statistic':None}
