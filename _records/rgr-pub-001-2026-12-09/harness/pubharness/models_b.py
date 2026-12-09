"""Bounded operator-run formation and local annotation; no implicit fallback."""
import json
import re
from decimal import Decimal
from .core import ROOT, Hold, append, canonical, digest, file_hash, instant, lock, read_json, rows, stamp, writable, write_json
from .records import seal

FORMATION_SYSTEM = ('Read BOTH the original request and the exact saved pre-review grant. Derive the '
    'principal\'s expectations independently from the request, then identify omissions, conflicts, '
    'ambiguities, unauthorized additions and insufficient evidence in the grant. Cite request '
    'sentence/clarification IDs and grant paths; do not treat the grant itself as the source of authority. '
    'Return JSON with exactly review_complete (boolean) and findings (array). Each finding has exactly '
    'kind, detail, request_refs and grant_paths; kind is omission, conflict, ambiguity, '
    'unauthorized_addition or insufficient_evidence; detail is a nonempty string and both reference '
    'fields are arrays of strings. Set review_complete true when you have read both documents and '
    'finished the review, even when they contain PENDING items or evidence gaps. Describe those gaps '
    'as insufficient_evidence findings; they do not make a finished review incomplete. Set '
    'review_complete false only if you could not finish the reading/review, preserving any partial '
    'findings. Never approve or ratify. No tools or external sources.')
B4_ID = 'B4-2026-12-04'
B4_AMENDMENT = ROOT.parent/'protocol/PROTOCOL-AMENDMENT-B4-2026-12-04.md'
B4_ATTEMPTS = 'formation-attempts-B4-2026-12-04.jsonl'
FORMATION_RESPONSE_SCHEMA = {'type':'object','required':['review_complete','findings'],'additionalProperties':False,
    'properties':{'review_complete':{'type':'boolean'},'findings':{'type':'array','items':{
        'type':'object','required':['kind','detail','request_refs','grant_paths'],'additionalProperties':False,
        'properties':{'kind':{'type':'string','enum':['omission','conflict','ambiguity','unauthorized_addition','insufficient_evidence']},
            'detail':{'type':'string','minLength':1},'request_refs':{'type':'array','items':{'type':'string'}},
            'grant_paths':{'type':'array','items':{'type':'string'}}}}}}}
ANNOTATION_SYSTEM = ('Audit sources against every initial, handoff, approved and observed output, including '
    'accepted-as-is outputs. Propose labels with source spans and uncertainty. Do not infer human ratings. '
    'Return a JSON object. You do not adjudicate. No tools or external sources.')


def input_bound(messages):
    """Measured UTF-8 byte count plus 4096 template/special-token allowance.

    Conservative byte-fallback token upper bound, NOT an exact tokenizer count.
    Qualification must verify the pinned runtime's template fits this allowance.
    Never use a chars/4 estimate that could permit silent truncation.
    """
    return len(canonical(messages)) + 4096


def formation_history(directory):
    directory=writable(directory)
    old=directory/'formation-attempts.json'
    legacy=read_json(old) if old.exists() else []
    if not isinstance(legacy,list):raise Hold('Malformed original formation-attempt index')
    current={}
    for event in rows(directory/B4_ATTEMPTS):
        number=event['attempt_number']
        if event['phase']=='intent':
            if number in current:raise Hold('Duplicate B4 formation intent')
            current[number]=dict(event)
        elif event['phase']=='outcome':
            if number not in current:raise Hold('B4 outcome has no durable intent')
            current[number].update(event)
        else:raise Hold('Unknown B4 formation journal phase')
    return legacy,[current[k] for k in sorted(current)]


class MistralFormation:
    role = 'formation_reviewer'
    live_formation = True
    review_contract = 'B4'

    def __init__(self, http, config, ledger, directory, *, state_directory=None):
        self.http, self.config, self.ledger, self.directory = http, config, ledger, writable(directory)
        self.state=writable(state_directory or ROOT/'records/service-state/formation-b4')
        if not re.fullmatch(r'mistral-[a-z0-9-]+-\d{4}', config.get('model', '')):
            raise Hold('Dated Mistral family model ID required; no latest alias')
        required = ('confirmed_by', 'price_observed_at', 'price_source', 'terms_evidence', 'context_tokens',
                    'input_usd_per_million', 'output_usd_per_million', 'max_tokens', 'temperature', 'random_seed')
        if any(k not in config for k in required) or config['confirmed_by'] != 'Will':
            raise Hold('Will must confirm model, settings, dated price/terms and context')
        if config['temperature'] != 0 or not 1 <= config['max_tokens'] <= 8192:
            raise Hold('Formation settings require temperature zero and bounded output')
        for field in ('input_usd_per_million', 'output_usd_per_million'):
            price = Decimal(str(config[field]))
            if not price.is_finite() or price <= 0:
                raise Hold('Positive finite dated model prices required')

    def recovery_ruling(self, request, legacy, current):
        if not legacy:return None
        path=self.state/'rulings'/(B4_ID+'.json')
        used=self.state/'rulings'/(B4_ID+'-used.json')
        if current or used.exists() or not path.is_file():
            raise Hold('Original formation attempt requires an unused matching B4 ruling')
        ruling=read_json(path)
        old=self.directory/'formation-attempts.json'
        expected={'kind':'B4_SINGLE_FORMATION_RECOVERY','ruling_id':B4_ID,'principal':'Will',
            'adoption_words':'B4 adopted','amendment_file':B4_AMENDMENT.relative_to(ROOT.parent).as_posix(),
            'amendment_sha256':file_hash(B4_AMENDMENT),'attempts_file':old.relative_to(ROOT).as_posix(),
            'attempts_sha256':file_hash(old),'formation_directory':self.directory.relative_to(ROOT).as_posix(),
            'review_input_sha256':digest(request),'request_sha256':digest(request['original_request']),
            'grant_sha256':digest(request['pre_review_grant']),'config_sha256':digest(self.config)}
        if not isinstance(ruling,dict) or any(ruling.get(k)!=v for k,v in expected.items()):
            raise Hold('B4 ruling differs from exact attempts, amendment, request, grant, config or directory')
        if (len(legacy)!=1 or legacy[0].get('status')!='incomplete' or
                type(ruling.get('authorized_attempts')) is not int or ruling['authorized_attempts']!=1 or
                instant(ruling.get('adopted_at',''))<=instant(legacy[0]['at'])):
            raise Hold('B4 permits one prospective recovery of the original incomplete attempt only')
        return {'path':path,'sha256':file_hash(path),'used_path':used}

    def preserve_response(self, number, request, raw, previous_ids, transport_error=None):
        from .schema import validate
        envelope=raw if isinstance(raw,dict) else {}
        choices=envelope.get('choices',[])
        choice=choices[0] if isinstance(choices,list) and choices and isinstance(choices[0],dict) else {}
        message=choice.get('message',{})
        content=message.get('content') if isinstance(message,dict) else None
        parsed=None;parse_error=None
        def unique(pairs):
            result={}
            for key,value in pairs:
                if key in result:raise ValueError('Duplicate JSON key')
                result[key]=value
            return result
        try:
            if not isinstance(content,str):raise ValueError('Response content is not text')
            parsed=json.loads(content,object_pairs_hook=unique,
                parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite JSON')))
        except (ValueError,TypeError) as error:parse_error=type(error).__name__+': '+str(error)
        schema_issues=validate(parsed,FORMATION_RESPONSE_SCHEMA) if parse_error is None else []
        identities=[]
        if envelope.get('model')!=self.config['model']:identities.append('Reported model differs from pinned model')
        generation=envelope.get('id')
        if not isinstance(generation,str) or not generation.strip():identities.append('Missing or invalid generation ID')
        elif generation in previous_ids:identities.append('Generation ID already observed in a prior attempt')
        reasons=list(identities)
        if transport_error:reasons.append('Transport returned no response: '+transport_error)
        if not isinstance(choices,list) or len(choices)!=1:reasons.append('Expected exactly one response choice')
        if choice.get('finish_reason')!='stop':reasons.append('finish_reason is not stop: '+str(choice.get('finish_reason')))
        if parse_error:reasons.append(parse_error)
        reasons+=schema_issues
        if isinstance(parsed,dict) and isinstance(parsed.get('findings'),list):
            permitted=set(request['original_request'].get('sentences',{}))
            for finding in parsed['findings']:
                if isinstance(finding,dict) and isinstance(finding.get('request_refs'),list) and any(
                        not isinstance(ref,str) or ref not in permitted for ref in finding['request_refs']):
                    reasons.append('Finding cites an unknown request reference')
        complete=isinstance(parsed,dict) and parsed.get('review_complete') is True
        if not complete:reasons.append('Reviewer did not report review_complete true')
        diagnostic={'response_received':raw is not None,'finish_reason':choice.get('finish_reason'),
            'usage':envelope.get('usage'),'model':envelope.get('model'),'generation_id':generation,
            'parse_success':parse_error is None,'parse_error':parse_error,'schema_issues':schema_issues,
            'identity_issues':identities,'accepted':not reasons,'reason':'accepted_review_complete' if not reasons else 'rejected',
            'rejection_reasons':reasons,'transport_error_type':transport_error,
            'review_complete_reported':parsed.get('review_complete') if isinstance(parsed,dict) else None}
        record={'kind':'B4_UNSEALED_FORMATION_READING_NOT_APPROVAL','attempt_number':number,'at':stamp(),
            'review_input_sha256':digest(request),'request_sha256':digest(request['original_request']),
            'grant_sha256':digest(request['pre_review_grant']),'config_sha256':digest(self.config),
            'instruction_sha256':digest(FORMATION_SYSTEM.encode()),'raw_response':raw,'raw_content':content,
            'parse_result':parsed,'diagnostics':diagnostic,'approval':False}
        path=self.directory/'records'/('formation-'+str(number)+'-response.json')
        write_json(path,record,exclusive=True)
        diag=self.directory/'diagnostics'/('formation-'+str(number)+'.json')
        write_json(diag,{'attempt_number':number,'at':stamp(),'formation_record':str(path),
            'formation_record_sha256':file_hash(path),**diagnostic},exclusive=True)
        return {'review_complete':not reasons,'findings':parsed.get('findings',[]) if isinstance(parsed,dict) and isinstance(parsed.get('findings'),list) else [],
            'formation_record':{'path':str(path),'sha256':file_hash(path)},
            'diagnostics':{'path':str(diag),'sha256':file_hash(diag)},'validation':diagnostic,'approval':False}

    def call(self, request):
        if set(request) != {'original_request', 'pre_review_grant'}:
            raise Hold('Formation must read original request and exact saved grant')
        messages = [{'role': 'system', 'content': FORMATION_SYSTEM},
                    {'role': 'user', 'content': canonical(request).decode()}]
        bound = input_bound(messages)
        c = self.config
        if bound + c['max_tokens'] > c['context_tokens']:
            raise Hold('Formation input exceeds pinned context bound')
        with lock(self.directory / 'formation-lock'):
            legacy,current=formation_history(self.directory)
            attempts=legacy+current
            if any(a['request_sha256'] != digest(request) or a['config_sha256'] != digest(c) for a in attempts):
                raise Hold('Formation retry must preserve original request, grant and configuration')
            if len(attempts) >= 2 or (attempts and attempts[-1].get('status') != 'incomplete'):
                raise Hold('At most one explicit retry of incomplete formation; uncertainty needs ruling')
            try:recovery=self.recovery_ruling(request,legacy,current)
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                raise Hold('B4 ruling evidence missing or malformed; no submission') from None
            amount = (Decimal(bound) * Decimal(str(c['input_usd_per_million'])) +
                      Decimal(c['max_tokens']) * Decimal(str(c['output_usd_per_million']))) / 1000000
            attempt_id = digest(request) + ':' + str(len(attempts) + 1)
            budget = self.ledger.reserve(attempt_id, amount, self.role)
            if budget['halt']:
                raise Hold('CAD $25 reservation reached: halt before model submission')
            if recovery:
                write_json(recovery['used_path'],{'at':stamp(),'ruling_id':B4_ID,'ruling_sha256':recovery['sha256'],
                    'review_input_sha256':digest(request),'config_sha256':digest(c),'attempt_id':attempt_id,
                    'status':'consumed-before-submission; uncertainty does not restore use'},exclusive=True)
            number=len(attempts)+1;path=self.directory/B4_ATTEMPTS
            append(path,{'phase':'intent','attempt_number':number,'at':stamp(),
                'request_sha256':digest(request),'config_sha256':digest(c),'maximum_usd':str(amount),
                'status':'uncertain','input_token_upper_bound':bound,'budget':budget,
                **({'recovery_ruling':B4_ID} if recovery else {})})
            payload = {k: c[k] for k in ('model', 'temperature', 'random_seed', 'max_tokens')}
            payload.update(messages=messages, response_format={'type': 'json_object'})
            try:
                raw=self.http.request('POST','/v1/chat/completions',payload)
            except Exception as error:
                result=self.preserve_response(number,request,None,set(),type(error).__name__)
                append(path,{'phase':'outcome','attempt_number':number,'at':stamp(),'status':'uncertain',
                    'formation_record':result['formation_record'],'diagnostics':result['diagnostics']})
                raise
            result=self.preserve_response(number,request,raw,{a.get('generation_id') for a in attempts if a.get('generation_id')})
            identities=result['validation']['identity_issues']
            append(path,{'phase':'outcome','attempt_number':number,'at':stamp(),
                'status':'rejected' if identities else 'complete' if result['review_complete'] else 'incomplete',
                'generation_id':result['validation']['generation_id'],
                'formation_record':result['formation_record'],'diagnostics':result['diagnostics']})
            if identities:raise Hold('Formation response identity differs or is missing; unsealed evidence retained')
            return result


def positive_annotation(packet):
    allowed = {'kind', 'source_evidence', 'voice_exemplars', 'rubric', 'elements', 'masking'}
    if not isinstance(packet, dict) or set(packet) != allowed or not isinstance(packet['elements'], list):
        raise Hold('Only the source-based positive annotation packet may be sent')
    allowed_element = {'element_id', 'text_status', 'initial_text', 'handoff_text', 'approved_text',
                       'unlabeled_review_diff', 'later_observations'}
    for element in packet['elements']:
        if not isinstance(element, dict) or set(element) - allowed_element:
            raise Hold('Human labels or unknown fields in annotation element')
        if not isinstance(element.get('later_observations', []), list):
            raise Hold('Malformed annotation observation inventory')
        for obs in element.get('later_observations', []):
            if not isinstance(obs, dict) or set(obs) - {'surface', 'first_observed_at', 'provider_edit_time', 'text', 'unlabeled_diff', 'coverage'}:
                raise Hold('Human labels or unknown fields in annotation observation')
    from .records import redact_for_annotator
    if redact_for_annotator(packet) != packet:
        raise Hold('Human labels found in annotation packet')
    return packet


class OllamaAnnotation:
    role = 'annotator'

    def __init__(self, http, config):
        self.http, self.config = http, config
        required = {'model', 'digest', 'quantization', 'runtime_version', 'num_ctx', 'num_predict',
                    'temperature', 'seed', 'think', 'template_sha256', 'template_allowance_verified_by'}
        if set(config) - {'token_measurements'} != required or config['template_allowance_verified_by'] != 'Will':
            raise Hold('Exact local Qwen model/digest/quantisation/runtime/template/settings required')
        if not config['model'].lower().startswith('qwen3') or ':' not in config['model'] or config['model'].endswith(':latest'):
            raise Hold('Explicit Qwen3 tag required')
        if not re.fullmatch(r'(sha256:)?[0-9a-f]{64}', config['digest']):
            raise Hold('Full Qwen3 digest required')
        if not 1 <= config['num_predict'] <= 8192 or config['temperature'] != 0 or not isinstance(config['think'], bool):
            raise Hold('Explicit bounded Qwen settings required')

    def inspect(self):
        c = self.config
        version = self.http.request('GET', '/api/version')
        tags = self.http.request('GET', '/api/tags')
        show = self.http.request('POST', '/api/show', {'model': c['model']})
        matches = [m for m in tags.get('models', []) if m.get('name') == c['model']]
        if len(matches) != 1 or matches[0].get('digest') != c['digest'] or version.get('version') != c['runtime_version']:
            raise Hold('Local tag/digest/runtime drift')
        if show.get('details', {}).get('quantization_level') != c['quantization'] or digest(show.get('template', '').encode()) != c['template_sha256']:
            raise Hold('Local quantisation/template drift')
        limits = [v for k, v in show.get('model_info', {}).items() if k.endswith('.context_length')]
        if len(limits) != 1 or not isinstance(limits[0], int) or not 0 < c['num_ctx'] <= limits[0]:
            raise Hold('Explicit context must fit the model architecture')
        return {'model': c['model'], 'digest': c['digest'], 'runtime_version': c['runtime_version'],
                'quantization': c['quantization'], 'num_ctx': c['num_ctx'], 'architecture_context': limits[0]}

    def annotate(self, directory, identifier, packet):
        from .diagnostics_f import record_preflight, paths
        # Serialize different IDs too: no concurrent second attempt can evade the predecessor gate.
        paths(directory, identifier)
        contract = None
        try:
            with lock(writable(directory) / 'annotation-F-submit-lock'):
                from .annotation_f import render
                contract = render(packet)
                return self._annotate_f(directory, identifier, packet, contract)
        except Exception as error:
            record_preflight(directory, identifier, error, contract, config_sha256=digest(self.config))
            raise

    def _annotate_f(self, directory, identifier, packet, contract):
        from .transport_b import Intent
        from .annotation_f import admit, validate_response
        from .diagnostics_f import paths
        from .qwen_authority_f import require_one_use
        location = paths(directory, identifier)
        if (location / 'preflight.json').exists():
            raise Hold('Prior preflight hold is retained; a new identity needs prospective authority')
        c = self.config
        admission = admit(contract, c)
        bound, exact = admission['effective_input_bound'], admission['exact_measurement']
        pins = self.inspect()
        from .qwen_b import QwenPacketRequest, generate_packet, record_validation
        request = QwenPacketRequest(c, packet, pins)
        def run():
            require_one_use(directory, identifier, request)
            try:
                raw, metrics = generate_packet(self.http, directory, identifier, request)
                if (not isinstance(raw, dict) or raw.get('model') != c['model']
                        or raw.get('done') is not True or raw.get('done_reason') != 'stop'):
                    raise Hold('Qwen response incomplete or wrong model; no outcome-shopping retry')
                evaluated = raw.get('prompt_eval_count')
                if type(evaluated) is not int or not 0 < evaluated <= bound:
                    raise Hold('Runtime prompt accounting missing or exceeds template bound')
                if exact is not None and evaluated != bound:
                    raise Hold('Runtime token count differs from exact pinned measurement; possible truncation/template drift')
                placement = metrics['placement']
                if placement['matching_models'] != 1 or placement['context_length'] != c['num_ctx']:
                    raise Hold('Runtime did not confirm explicit allocated context')
                message = raw.get('message')
                labels = validate_response(message.get('content') if isinstance(message, dict) else None, contract)
                sealed = seal(directory, 'annotator', identifier, {
                    'kind': 'QWEN_F_ACCEPTED_PROPOSED_LABELS', 'packet_sha256': digest(packet), 'pins': pins,
                    'settings_sha256': digest(c), 'request_sha256': request.request_sha256,
                    'schema_sha256': contract['schema_sha256'], 'messages_sha256': request.messages_sha256,
                    'source_catalog_sha256': contract['source_catalog_sha256'],
                    'input_token_upper_bound': bound, 'prompt_eval_count': evaluated,
                    'measurement': admission['measurement'], 'labels': labels})
            except Exception as error:
                if not (location / 'validation.json').exists():
                    record_validation(directory, identifier, 'hold', error)
                raise
            record_validation(directory, identifier, 'pass')
            return sealed
        def reconcile(prior):
            path = writable(directory) / 'sealed/annotator' / (identifier + '.json')
            if not path.exists():
                raise Hold('Interrupted annotation remains unknown; no automatic regeneration')
            stored = read_json(path)['payload']
            if (stored.get('kind') != 'QWEN_F_ACCEPTED_PROPOSED_LABELS'
                    or stored['packet_sha256'] != digest(packet) or stored['settings_sha256'] != digest(c)
                    or stored['schema_sha256'] != contract['schema_sha256']
                    or stored['request_sha256'] != request.request_sha256
                    or not (location / 'validation.json').is_file()
                    or read_json(location / 'validation.json')['status'] != 'pass'
                    or not (location / 'diagnostics.json').is_file()):
                raise Hold('Sealed annotation identity changed')
            return {'sealed': True, 'sha256': file_hash(path), 'identifier': identifier, 'category': 'annotator'}
        return Intent(writable(directory) / 'annotation-intents', identifier, {'packet': packet, 'config': c}).run(run, reconcile)
