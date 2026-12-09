"""B2: text-only Gemini REST drafting. No tools, file access or local execution.

Spec sources: https://ai.google.dev/api/generate-content and /api/models;
https://ai.google.dev/gemini-api/docs/structured-output and /docs/thinking.
No call occurs on import. Will alone launches real transport operations.
"""
from copy import deepcopy
from decimal import Decimal
import json
import re
from urllib.parse import urlencode
from .core import ROOT, Hold, append, canonical, digest, file_hash, instant, lock, read_json, rows, stamp, writable, write_json
from .schema import validate
from .transport_b import Intent, Ambiguous, simple_id
from .draft_checks import RUBRIC_ID, RUBRIC_PAIRS
from .exemplars import filter_exemplars

SYSTEM = ('Draft only the fixed publication elements from the approved context. '
          'Return only the supplied JSON structure. Copy structured factual fields exactly. '
          'Give exact source-span traces for facts and quotations, using Python character offsets, end exclusive. '
          'Voice exemplars supply style only. Brief supplies only its exact forward-looking line. '
          'Use manifest links only. Do not expand identities, add claims/sources, author governance, '
          'or decide retained ambiguities. No tools are available. The principal reviews every result.')
CONFIG_KEYS = {'transport','model','expected_model_version','confirmed_by','project_id','paid_tier_verified_by',
    'terms_source','terms_observed_at','price_source','price_observed_at','input_usd_per_million',
    'output_usd_per_million','input_token_limit','output_token_limit','max_output_tokens',
    'temperature','top_p','top_k','seed','thinking_level'}
VERSION_PATTERN=r'[A-Za-z0-9][A-Za-z0-9._/-]{0,255}'
B3_RULING_ID = 'B3-2026-12-04'
B3_AMENDMENT = ROOT.parent/'protocol/PROTOCOL-AMENDMENT-B3-2026-12-04.md'


def reported_version(value):
    if not isinstance(value,str) or not re.fullmatch(VERSION_PATTERN,value):return False
    try:scan_hygiene(value)
    except Hold:return False
    return True


def legacy_references(value, location='$'):
    """Scan ACTIVE configuration, not retained historical source or receipts."""
    if isinstance(value, dict):
        return [p for k,v in value.items() for p in legacy_references(str(k), location+'.<key>') + legacy_references(v,location+'.'+str(k))]
    if isinstance(value, list):
        return [p for i,v in enumerate(value) for p in legacy_references(v,location+'['+str(i)+']')]
    return [location] if isinstance(value,str) and re.search('agy',value,re.I) else []


def scan_hygiene(value):
    """Patterns only: never inspect/compare/hash environment credential values."""
    patterns = (
        r'AIza[0-9A-Za-z_-]{25,}', r'(?:gh[pousr]_|github_pat_)[0-9A-Za-z_]{16,}',
        r'sk-[0-9A-Za-z_-]{16,}', r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
        r'(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9+/=_-]{12,}',
        r'(?i)(?:api[_-]?key|access[_-]?token|password|smtp[_-]?password|client[_-]?secret)\s*["\x27]?\s*[:=]\s*["\x27]?[A-Za-z0-9_+/=-]{6,}',
        r'(?i)(?<![a-z0-9])[a-z]:[\\/]', r'\\\\(?:[a-zA-Z0-9_.-]+)\\',
        r'(?i)(?:/|\\)(?:Users|home|root|Workbench|tmp|private|AppData)(?:/|\\)',
        r'(?i)local[-_]config|\.env\b|\.aws\b|\.codex\b|\.ssh\b',
        r'(?i)file://|https?://[^\s"<>]*[?&](?:key|token|access_token|api_key)=')
    def visit(item):
        if isinstance(item,dict):
            for k,v in item.items():
                if re.fullmatch(r'(?i)(?:api[_-]?key|access[_-]?token|password|smtp[_-]?password|client[_-]?secret)',k):
                    raise Hold('Executor context hygiene failed: credential field; no body logged')
                visit(k);visit(v)
        elif isinstance(item,list):
            for v in item:visit(v)
        elif isinstance(item,str):
            # Context is carried as a JSON text part. Decode it before scanning,
            # so JSON escaping does not create spurious UNC paths from newlines.
            if item.lstrip().startswith(('{','[')):
                try:decoded=json.loads(item)
                except ValueError:decoded=None
                if isinstance(decoded,(dict,list)):
                    visit(decoded)
                    return
            if any(re.search(p,item) for p in patterns):
                raise Hold('Executor context hygiene failed: credential-shaped text or a private path; no body logged')
    visit(value)
    return True


def safe_context(context):
    allowed={'note','brief','bibliography','prior_records','voice_exemplars','manifest_links','rubric_id','rules',
             'output_plan','trace_sources','trace_contract','approved_structure','payload_contract','rubric_pairs'}
    if set(context)-{'draft_repair'}!=allowed:
        raise Hold('Only the positive v0.3 executor context projection is permitted')
    value = deepcopy(context)
    from .email_subject import subject_instruction
    structure = value['approved_structure']
    expected = subject_instruction({'title':structure['record_fields']['title'],
        'profiles':structure['profiles'], 'profile_sha256':structure['profile_sha256'],
        'sources':value['trace_sources']}, structure['kind'])
    if structure.get('email_subject') != expected:
        raise Hold('B6 subject instruction differs from approved evidence')
    identities = value['approved_structure'].get('exemplar_work_identity', [
        value['approved_structure']['record_fields']['slug'],
        value['approved_structure']['record_fields']['title'], value['manifest_links']['note']])
    _, excluded = filter_exemplars(value['voice_exemplars'], identities)
    if excluded:
        raise Hold('Same-work or unidentified voice exemplar cannot enter Gemini context')
    # Approved exemplar content/provenance survives; its local storage location does not.
    value['voice_exemplars'] = [{k:v for k,v in e.items() if k != 'path'} for e in value['voice_exemplars']]
    scan_hygiene(value)
    return value


def validate_config(config):
    if not isinstance(config,dict) or set(config) != CONFIG_KEYS or legacy_references(config):
        raise Hold('B2 requires the exact Gemini API configuration; retired executor references forbidden')
    c = config
    scan_hygiene(c)
    if c['transport'] != 'gemini-api-b2' or not re.fullmatch('gemini-[a-z0-9-]+',c['model']):
        raise Hold('Gemini model selection is PENDING or invalid; Will chooses the API ID')
    if any(c[k] in (None,'','PENDING') for k in ('project_id','terms_source','terms_observed_at','price_source','price_observed_at')) or any(c[k]!='Will' for k in ('confirmed_by','paid_tier_verified_by')):
        raise Hold('Will must verify dedicated paid project, terms/date, model and prices')
    from .core import instant
    instant(c['terms_observed_at']); instant(c['price_observed_at'])
    if c['expected_model_version'] != 'PENDING' and not reported_version(c['expected_model_version']):
        raise Hold('Exact reported model version or explicit first-response PENDING required')
    for k in ('input_usd_per_million','output_usd_per_million'):
        p=Decimal(str(c[k]))
        if not p.is_finite() or p<=0:raise Hold('Positive finite conservative paid-tier prices required')
    for k in ('input_token_limit','output_token_limit','max_output_tokens','top_k'):
        if not isinstance(c[k],int) or isinstance(c[k],bool) or c[k]<=0:raise Hold('Explicit positive token/sampling limits required')
    if not 0<=c['temperature']<=2 or not 0<c['top_p']<=1 or not isinstance(c['seed'],int):
        raise Hold('Explicit temperature/topP/topK/seed required')
    if not c['max_output_tokens']<=c['output_token_limit']<=1048576:
        raise Hold('Output limit must fit the documented chosen model')
    if c['thinking_level'] is not None and (not c['model'].startswith('gemini-4-neon') or c['thinking_level'] not in ('LOW','MEDIUM','HIGH','XHIGH')):
        raise Hold('Thinking levels are implemented only for documented Neon support; otherwise omit')
    return c


def role_pin(config):
    c=validate_config(config)
    return {'family':'Google','model':c['model'],'settings':'gemini-api-b2/config-sha256:'+digest(c),
            'data_terms':c['terms_source']+' observed '+c['terms_observed_at']}


def obj(properties):
    return {'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}


def shape(value):
    if isinstance(value,dict):return obj({k:shape(v) for k,v in value.items()})
    if isinstance(value,list):return {'type':'array','items':shape(value[0]) if value else {'type':'string'}}
    return {'type':'boolean' if isinstance(value,bool) else 'integer' if isinstance(value,int) else 'string'}


def output_schema(context):
    s={'type':'string'};a={'type':'array','items':s};structure=context['approved_structure']
    payloads={
        'email':obj({'subject':{'type':'string',
            'enum':[structure['email_subject']['expected_subject']],
            'description':structure['email_subject']['rule'] + ' Copy approved_structure.email_subject.expected_subject exactly.'}, 'text':s}),
        'records_row':obj({k:s for k in ('title','slug','version','original_date','updated_date','doi','text')}),
        'version_history':obj({k:s for k in ('version','date','change','doi')}),
        'classification':obj({
            'rubric_id':{'type':'string','enum':[RUBRIC_ID],'description':'Fixed pinned rubric identity. Copy rubric_id from context exactly.'},
            'rule_id':{'type':'string','enum':list(RUBRIC_PAIRS),'description':'Selected rule identifier, exactly equal to leaf.'},
            'leaf':{'type':'string','enum':list(RUBRIC_PAIRS),'description':'Selected rubric leaf, exactly equal to rule_id.'},
            'content_treatment':{'type':'string','description':'Treatment paired with the selected leaf in rubric_pairs.'},
            'deposit_action':{'type':'string','description':'Deposit action paired with the selected leaf in rubric_pairs.'},
            'version':{'type':'string','description':'D20 numeric version with two or three components and no v prefix.'}}),
        'zenodo':obj({'description':s,'related_text':s,'metadata':shape(structure['zenodo_metadata'])}),
        'reading_entry':obj({'source_id':s,'bibliography':obj({k:s for k in ('title','authors','year','venue','doi','url','provenance_sha256')}),
            'blurb':s,'placement':s,'chain_targets':a,'anchor':s,'ambiguous':{'type':'boolean'}})}
    trace=obj({**{k:{'type':'integer','minimum':0} for k in ('start','end','source_start','source_end')},
               'source_id':s,'kind':{'type':'string','enum':['fact','quotation','number','date','doi','version','name','title','url','forecast']}})
    elements={}
    for e in context['output_plan']:
        if e['required']:
            elements[e['element_id']]=obj({'payload':payloads[e['type']], 'traces':{'type':'array','items':trace}})
    return obj({'elements':obj(elements)})


def response_schema(schema):
    """Documented responseSchema/OpenAPI subset; strict additional fields checked locally."""
    result={}
    for k,v in schema.items():
        if k=='additionalProperties':continue
        if k=='type':result[k]=v.upper()
        elif k=='properties':result[k]={name:response_schema(p) for name,p in v.items()}
        elif k=='items':result[k]=response_schema(v)
        else:result[k]=deepcopy(v)
    return result


def assert_request_body(body):
    if not isinstance(body,dict) or set(body)!={'systemInstruction','contents','generationConfig'}:
        raise Hold('Text-only executor body has unknown fields or tool configuration')
    if set(body['systemInstruction'])!={'parts'} or len(body['contents'])!=1:
        raise Hold('Exactly one text-only input turn required')
    for content in [body['systemInstruction'],*body['contents']]:
        if any(set(p)!={'text'} or not isinstance(p['text'],str) for p in content['parts']):
            raise Hold('Only text parts are allowed; no file/inline data, function calls or execution')
    if set(body['contents'][0])!={'role','parts'} or body['contents'][0]['role']!='user':
        raise Hold('Only a user text turn is allowed')
    allowed={'temperature','topP','topK','seed','candidateCount','maxOutputTokens','responseMimeType','responseSchema','thinkingConfig'}
    g=body['generationConfig']
    if set(g)-allowed or not (allowed-{'thinkingConfig'}).issubset(g) or g['candidateCount']!=1 or g['responseMimeType']!='application/json':
        raise Hold('Only pinned sampling and JSON response-schema fields are allowed')
    if 'thinkingConfig' in g and (set(g['thinkingConfig'])!={'thinkingLevel','includeThoughts'} or g['thinkingConfig']['includeThoughts'] is not False):
        raise Hold('Unapproved thinking configuration')
    scan_hygiene(body)
    return True


def build_request(context, config):
    c=validate_config(config);safe=safe_context(context);schema=output_schema(safe)
    g={'temperature':c['temperature'],'topP':c['top_p'],'topK':c['top_k'],'seed':c['seed'],
       'candidateCount':1,'maxOutputTokens':c['max_output_tokens'],'responseMimeType':'application/json','responseSchema':response_schema(schema)}
    if c['thinking_level'] is not None:g['thinkingConfig']={'thinkingLevel':c['thinking_level'],'includeThoughts':False}
    body={'systemInstruction':{'parts':[{'text':SYSTEM}]},'contents':[{'role':'user','parts':[{'text':canonical(safe).decode()}]}],'generationConfig':g}
    assert_request_body(body)
    return body,schema,safe


def list_models(http):
    models=[];page=None;seen=set()
    for _ in range(20):
        path='/v1beta/models?'+urlencode({'pageSize':1000,**({'pageToken':page} if page else {})})
        raw=http.request('GET',path)
        if not isinstance(raw.get('models'),list):raise Hold('Incomplete models.list response')
        for m in raw['models']:
            if 'generateContent' in m.get('supportedGenerationMethods',[]):
                models.append({k:m.get(k) for k in ('name','baseModelId','version','displayName','inputTokenLimit','outputTokenLimit','supportedGenerationMethods')})
        page=raw.get('nextPageToken')
        if not page:return {'models':models,'complete':True,'observed_at':stamp(),'source':'Will-captured models.list; not documentation availability'}
        if not isinstance(page,str) or page in seen:raise Hold('Repeated/invalid model-list pagination token')
        seen.add(page)
    raise Hold('Model-list page cap reached; inventory incomplete')


def parse_json(text):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError('duplicate')
            result[k]=v
        return result
    return json.loads(text,object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite')))


class GeminiExecutor:
    def __init__(self,http,config,ledger,directory,*,state_directory=None):
        self.http,self.config,self.ledger,self.directory=http,validate_config(config),ledger,writable(directory)
        self.state=writable(state_directory or ROOT/'records/service-state/gemini-b2')

    def record_hold(self, value):
        # Keep the original hold byte for byte, including during a B3 recovery.
        path=self.state/'executor-hold.json'
        if path.exists():path=self.state/'executor-hold-followup.json'
        write_json(path,value,exclusive=True)

    def b3_recovery(self, identifier, base, body, repair):
        hold=self.state/'executor-hold.json'
        if (self.state/'executor-hold-followup.json').exists():
            raise Hold('New Gemini executor hold active; B3 cannot release it')
        if not hold.exists():return None
        ruling_path=self.state/'rulings'/(B3_RULING_ID+'.json')
        used=self.state/'rulings'/(B3_RULING_ID+'-used.json')
        if repair is not None or not ruling_path.is_file() or used.exists():
            raise Hold('Sticky Gemini executor hold active; unused matching principal ruling required')
        ruling=read_json(ruling_path)
        job=self.state/'jobs'/(digest(base)+'.jsonl')
        original=read_json(hold)
        expected={'kind':'B3_SINGLE_PROSPECTIVE_INITIAL_RECOVERY','ruling_id':B3_RULING_ID,
            'principal':'Will','adoption_words':'B3 adopted','action_id':'initial',
            'hold_file':hold.relative_to(ROOT).as_posix(),'hold_sha256':file_hash(hold),
            'amendment_file':B3_AMENDMENT.relative_to(ROOT.parent).as_posix(),
            'amendment_sha256':file_hash(B3_AMENDMENT),'job_digest':digest(base),
            'request_sha256':digest(body),'configuration_sha256':digest(self.config),
            'executor_directory':self.directory.relative_to(ROOT).as_posix()}
        if not isinstance(ruling,dict) or any(ruling.get(k)!=v for k,v in expected.items()):
            raise Hold('B3 ruling does not match the exact hold, amendment, job, request, config and directory')
        if (identifier!='initial' or original.get('action_id')!='initial' or
                original.get('reason')!='uncertain-response-no-reported-version' or
                original.get('reported_model_version') is not None or
                type(ruling.get('authorized_extra_initial_attempts')) is not int or
                ruling['authorized_extra_initial_attempts']!=1 or
                instant(ruling.get('adopted_at',''))<=instant(original['at']) or
                not job.is_file() or file_hash(job)!=ruling.get('original_job_sha256')):
            raise Hold('B3 does not authorize this recovery attempt')
        prior=rows(job)
        if len(prior)!=1 or prior[0].get('action_id')!='initial' or prior[0].get('revision')!='initial':
            raise Hold('B3 requires the exact original single-initial job ledger')
        return {'record':ruling,'sha256':file_hash(ruling_path),'used_path':used}

    def check_version(self,reported,request_id):
        c=self.config;path=self.state/'model-version.json'
        prior=read_json(path) if path.exists() else None
        invalid=not reported_version(reported)
        mismatch=(prior and (prior['requested_model']!=c['model'] or prior['reported_model_version']!=reported)) or (
            c['expected_model_version']!='PENDING' and c['expected_model_version']!=reported)
        if invalid or mismatch:
            self.record_hold({'at':stamp(),'reason':'missing-or-changed-reported-model-version',
                'action_id':request_id,'reported_model_version':reported if not invalid else None,
                'expected_model_version':prior['reported_model_version'] if prior else c['expected_model_version']})
            raise Hold('Reported Gemini model version missing/changed; all further executor use held')
        if not prior:write_json(path,{'requested_model':c['model'],'reported_model_version':reported,'first_observed_at':stamp()},exclusive=True)

    def call(self,identifier,context,*,repair=None):
        identifier=simple_id(identifier)
        base=safe_context(context)
        wire=deepcopy(context)
        if repair is not None:
            if not isinstance(repair,dict) or set(repair)!={'failed_checks','initial_payloads'} or not repair['failed_checks']:
                raise Hold('A repair must carry concrete failed evidence and the initial draft payloads')
            wire['draft_repair']=repair
        body,schema,safe=build_request(wire,self.config);c=self.config
        bound=len(canonical(body))+4096
        if bound+c['output_token_limit']>c['input_token_limit']:
            raise Hold('Conservative input plus full billable output reservation exceeds pinned context')
        maximum=(Decimal(bound)*Decimal(str(c['input_usd_per_million']))+
                 Decimal(c['output_token_limit'])*Decimal(str(c['output_usd_per_million'])))/1000000
        with lock(self.state/'executor-lock'):
            try:recovery=self.b3_recovery(identifier,base,body,repair)
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                raise Hold('B3 recovery evidence missing or malformed; no submission') from None
            pin=self.state/'model-version.json'
            if pin.exists() and read_json(pin)['requested_model']!=c['model']:raise Hold('Requested executor model changed; prospective pin ruling required')
            if pin.exists() and c['expected_model_version'] not in ('PENDING',read_json(pin)['reported_model_version']):
                raise Hold('Expected response version differs from recorded baseline; no submission')
            def submit():
                job=self.state/'jobs'/(digest(base)+'.jsonl')
                prior=rows(job)
                if not recovery and (len(prior)>=2 or bool(prior)!=(repair is not None)):
                    raise Hold('Fixed input job permits one initial and one explicit defect-linked repair; new IDs cannot reset it')
                budget_id='gemini-b2:'+identifier+(':'+B3_RULING_ID if recovery else '')
                budget=self.ledger.reserve(budget_id,maximum,'executor-Gemini-paid-API')
                if budget['halt']:raise Hold('CAD $25 reservation reached; no executor submission')
                if recovery:
                    write_json(recovery['used_path'],{'at':stamp(),'ruling_id':B3_RULING_ID,
                        'ruling_sha256':recovery['sha256'],'hold_sha256':recovery['record']['hold_sha256'],
                        'job_digest':digest(base),'action_id':identifier,'budget_action_id':budget_id,
                        'status':'consumed-before-submission; uncertainty never restores this use'},exclusive=True)
                append(job,{'at':stamp(),'action_id':identifier,'revision':'repair' if repair is not None else 'initial',
                    **({'recovery_ruling':B3_RULING_ID} if recovery else {})})
                append(self.directory/'attempts.jsonl',{'at':stamp(),'action_id':identifier,'phase':'intent',
                    'request_sha256':digest(body),'maximum_usd':str(maximum),'input_token_upper_bound':bound,
                    'attempt':2 if recovery else 1,'maximum_submissions':3,
                    **({'recovery_ruling':B3_RULING_ID} if recovery else {})})
                try:raw=self.http.request('POST','/v1beta/models/'+c['model']+':generateContent',body)
                except (Ambiguous,Hold,OSError):
                    append(self.directory/'attempts.jsonl',{'at':stamp(),'action_id':identifier,'phase':'no-valid-response',
                        'reported_model_version':None,'provider_response_id':None,'response_state':'unknown-or-rejected'})
                    self.record_hold({'at':stamp(),'action_id':identifier,'reason':'uncertain-response-no-reported-version',
                        'reported_model_version':None})
                    raise
                if not isinstance(raw,dict):raw={}
                version=raw.get('modelVersion')
                valid_version=reported_version(version)
                usage_raw=raw.get('usageMetadata',{})
                usage={k:v for k,v in usage_raw.items() if isinstance(v,int)} if isinstance(usage_raw,dict) else {}
                append(self.directory/'attempts.jsonl',{'at':stamp(),'action_id':identifier,'phase':'response',
                    'reported_model_version':version if valid_version else None,'response_id':raw.get('responseId'),'usage':usage})
                self.check_version(version,identifier)
                candidates=raw.get('candidates',[])
                if len(candidates)!=1 or candidates[0].get('finishReason')!='STOP' or raw.get('promptFeedback',{}).get('blockReason'):
                    raise Hold('Gemini response blocked/incomplete; no automatic regeneration')
                candidate=candidates[0]
                if candidate.get('groundingMetadata') or candidate.get('urlContextMetadata'):
                    raise Hold('Unexpected grounding/URL evidence in text-only executor response')
                parts=candidate.get('content',{}).get('parts',[])
                if not parts or any(set(p)-{'text','thoughtSignature'} or not isinstance(p.get('text'),str) for p in parts):
                    raise Hold('Non-text, thought or tool response refused')
                try:output=parse_json(''.join(p['text'] for p in parts))
                except (ValueError,TypeError):raise Hold('Malformed/duplicate-key structured executor JSON') from None
                problems=validate(output,schema)
                if problems:raise Hold('Executor structured output differs from v0.3 payload/trace contract')
                from .draft_checks import payload_text
                elements=[{'element_id':eid,'payload':e['payload'],'trace_data':{'text':payload_text(e['payload']),
                    'sources':safe['trace_sources'],'traces':e['traces'],'manifest_links':list(safe['manifest_links'].values())}}
                    for eid,e in output['elements'].items()]
                result={'elements':elements,'provenance':{'model':c['model'],'reported_model_version':version,
                    'executor_family':'Gemini','transport':'gemini-api-b2','transport_action_id':identifier,'settings':{k:v for k,v in body['generationConfig'].items() if k!='responseSchema'},
                    'prompt_sha256':digest(body),'input_evidence_sha256':digest(base),'wire_context_sha256':digest(safe),'response_schema_sha256':digest(schema),
                    'generation_id':raw.get('responseId') or 'LOCAL-'+identifier,'provider_response_id':raw.get('responseId'),
                    'at':stamp(),'usage':usage,'maximum_reserved_usd':str(maximum),'budget':budget,
                    'transport_attempts':[{'attempt':2 if recovery else 1,'transport':'Gemini REST','status':'returned'}],
                    **({'recovery_ruling':{'ruling_id':B3_RULING_ID,'sha256':recovery['sha256'],
                        'original_hold_sha256':recovery['record']['hold_sha256']}} if recovery else {})}}
                write_json(self.directory/'handoffs'/(identifier+'.json'),result,exclusive=True)
                return {'handoff_sha256':digest(result),'reported_model_version':version,'requested_model':c['model'],
                    'handoff':str(self.directory/'handoffs'/(identifier+'.json')),'generation_id':result['provenance']['generation_id'],
                    'maximum_reserved_usd':str(maximum),'approval':False}
            def reconcile(prior):
                path=self.directory/'handoffs'/(identifier+'.json')
                if not path.exists():raise Hold('No complete executor handoff after prior intent; no automatic model retry')
                value=read_json(path)
                return {'handoff_sha256':digest(value),'reported_model_version':value['provenance']['reported_model_version'],
                        'requested_model':c['model'],'handoff':str(path),'approval':False,'idempotent':True}
            intent_directory=self.directory/'intents'
            if recovery:intent_directory=intent_directory/B3_RULING_ID
            return Intent(intent_directory,identifier,{'request':body,'config':c}).run(submit,reconcile)
