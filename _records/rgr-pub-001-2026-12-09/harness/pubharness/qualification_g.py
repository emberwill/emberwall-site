"""G-only metadata and one-use annotation transport. Never used for formation."""
import base64
from copy import deepcopy
from decimal import Decimal
import http.client
import os
from pathlib import Path
import re
import time
from .core import ROOT, Hold, append, canonical, digest, file_hash, lock, read_json, rows, stamp, writable, write_json
from . import annotation_g as contract_g
from .annotation_f import strict_json
from .ledger import SpendLedger
from .research_time_g import SHA256 as AMENDMENT

WORKSPACE = ROOT / 'work/will-annotator-g-pilot-20261207'
SHARED_BUDGET = ROOT / 'records/budget/G'


def closure_reference(contract):
    pilot=contract_g.PILOT
    scoring=pilot/'scoring/pre-annotator-scoring.json'
    marker=pilot/'scoring/scoring-closure.json'
    if (file_hash(scoring)!='1a68be3e1529f2cb540408edb0cb989c54253a8df55d61ace9dbe80f0cf08133'
            or file_hash(marker)!='354abaeb1b4740d2cf3ccd008bc9d57dc188041d2c57f093f3a8cd5a58d1a05f'):
        raise Hold('Original eleven-unit human closure changed')
    human=read_json(scoring)
    closed=read_json(marker)
    original=read_json(pilot/'annotation-packet.json')
    all_ids=[e['element_id'] for e in original['elements']]
    human_ids=[e['element_id'] for e in human['elements']]
    eligible=[eid for eid in all_ids if eid!=contract_g.BANSAL]
    if (human['principal']!='Will' or human_ids!=all_ids or closed['scoring_sha256']!=file_hash(scoring)
            or eligible!=contract['element_ids'] or len(all_ids)!=11 or len(eligible)!=10):
        raise Hold('G external closure map must retain all eleven human and exactly ten model units')
    return {'original_scoring_path':str(scoring),'original_scoring_sha256':file_hash(scoring),
            'original_marker_path':str(marker),'original_marker_sha256':file_hash(marker),
            'original_packet_sha256':digest(original),'original_element_ids':all_ids,
            'eligible_element_ids':eligible,'excluded_human_only':[contract_g.BANSAL],
            'exclusion_map_sha256':contract['exclusion_map_sha256'],'closed_at':human['closed_at']}


def unseal(directory, candidate_id):
    directory=writable(directory)
    contract=contract_g.render()
    expected=closure_reference(contract)
    binding=read_json(directory/'closure-reference.json')
    if binding!=expected:
        raise Hold('G external closure/reference map changed')
    registered,_=contract_g.frozen()
    if candidate_id not in [c['candidate_id'] for c in registered]:
        raise Hold('Unregistered G sealed identity')
    index=read_json(directory/'diagnostics'/(candidate_id+'.json'))
    path=directory/'sealed'/(candidate_id+'.json')
    if file_hash(path)!=index['seal_sha256']:
        raise Hold('G raw seal changed')
    seal=read_json(path)
    if seal['closure_reference_sha256']!=digest(binding) or seal['candidate_id']!=candidate_id:
        raise Hold('G seal is not bound to original closed human scores')
    return seal['payload']


def _credential(candidate):
    value=os.environ.get(candidate['credential_name_only'])
    if not value or value.startswith(('REPLACE','PENDING')):
        raise Hold('Registered credential unavailable')
    return value


def metadata_url(candidate):
    n=candidate['run_order'];model=candidate['exact_requested_model_id']
    if n==1:return 'https://api.openai.com/v1/models/'+model
    if n in (2,3):return 'https://api.mistral.ai/v1/models'
    return 'https://api.cohere.com/v1/models/'+model


def _exchange(candidate, method, url, body=None):
    """Exactly one HTTP request, no SDK, redirect, proxy, retry or continuation."""
    candidates,_=contract_g.frozen()
    if candidate not in candidates:
        raise Hold('G transport candidate/settings not registered')
    if (method=='POST' and url!=candidate['endpoint']) or (method=='GET' and url!=metadata_url(candidate)):
        raise Hold('G route not allowlisted')
    if method not in ('GET','POST'):
        raise Hold('G method not allowlisted')
    if method=='POST':
        expected=contract_g.request(candidate,contract_g.render())['body']
        if body!=expected:
            raise Hold('G transport refuses changed inputs/settings/schema or non-annotation request')
    from urllib.parse import urlsplit
    parsed=urlsplit(url)
    timeout=600 if method=='POST' else 120
    key=_credential(candidate)
    headers={'Authorization':'Bearer '+key,'Accept':'application/json','Content-Type':'application/json'}
    wire=canonical(body) if body is not None else None
    capture={'wire':b'', 'http_status':None,'provider_request_id':None,'error_type':None,
             'started_at':stamp(),'timeout_seconds':timeout,'submissions':1 if method=='POST' else 0}
    started=time.monotonic();deadline=started+timeout
    conn=http.client.HTTPSConnection(parsed.hostname,timeout=timeout)
    try:
        conn.request(method,parsed.path,body=wire,headers=headers)
        response=conn.getresponse()
        capture['http_status']=response.status
        request_id=response.getheader('x-request-id') or response.getheader('request-id')
        if request_id and re.fullmatch(r'[A-Za-z0-9:_-]{1,256}',request_id):
            capture['provider_request_id']=request_id
        chunks=[]
        while True:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TimeoutError()
            if conn.sock:conn.sock.settimeout(remaining)
            part=response.read1(65536)
            if not part:break
            chunks.append(part);capture['wire']=b''.join(chunks)
            if len(capture['wire'])>8*1024*1024:
                raise Hold('G response exceeded diagnostic receive bound')
        if not 200<=response.status<300:
            capture['error_type']='HTTPStatusError'
    except http.client.IncompleteRead as exc:
        capture['wire']+=exc.partial
        capture['error_type']='IncompleteRead'
    except Exception as exc:
        # Never stringify exceptions: request headers/credentials can be included by libraries.
        capture['error_type']=type(exc).__name__
    finally:
        conn.close()
        capture.update(ended_at=stamp(),elapsed_seconds=time.monotonic()-started)
    return capture


def metadata_readiness(candidate, exchange=_exchange):
    """No source text is submitted: inspect exact model access independently of account rulings."""
    cid=candidate['candidate_id']
    value={'candidate_id':cid,'generation_submissions':0,'schema_support':'documented-server-schema plus full local G gate',
           'metadata_calls':0,'model_access_verified':False,'observed_at':stamp()}
    try:_credential(candidate)
    except Hold:return dict(value,status='not-run-credential-unavailable')
    cap=exchange(candidate,'GET',metadata_url(candidate))
    value.update(metadata_calls=1,metadata_sha256=digest(cap['wire']),http_status=cap['http_status'],
                 elapsed_seconds=cap['elapsed_seconds'],error_type=cap['error_type'])
    if cap['error_type']:
        return dict(value,status='not-run-metadata-error')
    try:
        raw=strict_json(cap['wire'].decode('utf-8'))
        model=candidate['exact_requested_model_id']
        if candidate['run_order'] in (2,3):
            found=next((v for v in raw['data'] if v['id']==model),None)
        else:found=raw if raw.get('id',raw.get('name'))==model else None
        if found is None:return dict(value,status='not-run-exact-model-unavailable')
        value['observed_model']=found.get('id',found.get('name'))
        # Persist only model capability fields, never owner/account metadata or raw headers.
        value['observed_capabilities']={k:found[k] for k in ('capabilities','context_length','endpoints','features') if k in found}
        if candidate['run_order']==4 and ('chat' not in found.get('endpoints',[]) or found.get('is_deprecated') is True):
            return dict(value,status='not-run-ineligible-model-capability')
        return dict(value,model_access_verified=True,status='metadata-passed',
                    served_weights_immutable=False,account_generation_schema_tested=False)
    except Exception as exc:
        return dict(value,status='not-run-metadata-shape',error_type=type(exc).__name__)


def preflight(candidate, confirmations, exchange=_exchange, *, metadata=None):
    required={1:('openai_no_training_opt_in_off',),2:('mistral_paid_no_training_opt_in',),
              3:('deepseek_exception_by_will',),4:('cohere_commercial_by_will','cohere_training_off_by_will')}
    terms=all(confirmations.get(k) is True for k in required[candidate['run_order']])
    if not terms:
        return {'candidate_id':candidate['candidate_id'],'generation_submissions':0,'eligible':False,
                'terms_confirmed':False,'metadata_calls':0,'status':'not-run-account-conditions-unconfirmed'}
    value=deepcopy(metadata) if metadata is not None else metadata_readiness(candidate,exchange)
    if value['candidate_id']!=candidate['candidate_id']:
        raise Hold('G metadata identity differs from candidate')
    return dict(value,eligible=value['model_access_verified'],terms_confirmed=True,
                terms_evidence_sha256=digest(confirmations),
                status='preflight-passed' if value['model_access_verified'] else value['status'])


def budget():
    """Hash-bound carry-forward; old q01 budget is never edited or reset."""
    source=ROOT/'work/will-qualification-q01/budget'
    parent=source/'spend.jsonl';fx=source/'exchange-basis.json'
    binding={'source_path':str(parent),'source_sha256':file_hash(parent),
             'exchange_path':str(fx),'exchange_sha256':file_hash(fx)}
    authority=SHARED_BUDGET/'carry-forward.json'
    if not authority.exists():
        write_json(authority,binding,exclusive=True)
        target=SHARED_BUDGET/'spend.jsonl'
        with target.open('xb') as handle:
            handle.write(parent.read_bytes());handle.flush();os.fsync(handle.fileno())
    elif read_json(authority)!=binding:
        raise Hold('Shared prior spend/FX changed; reconcile before any generation')
    ledger=SpendLedger(SHARED_BUDGET,read_json(fx))
    if not ledger.path.read_bytes().startswith(parent.read_bytes()):
        raise Hold('G budget omitted prior reservations')
    return ledger


def freeze(directory, preflights, confirmations):
    directory=writable(directory)
    if directory!=WORKSPACE.resolve():
        raise Hold('G has exactly one qualification workspace; a new directory cannot grant four more attempts')
    directory.mkdir(parents=True,exist_ok=True)
    candidates,bar=contract_g.frozen();contract=contract_g.render()
    if [p['candidate_id'] for p in preflights]!=[c['candidate_id'] for c in candidates]:
        raise Hold('All four preflights fixed before any generation')
    plans=[contract_g.request(c,contract) for c in candidates]
    binding=closure_reference(contract)
    ledger=budget()
    with lock(directory/'batch-lock'):
        if (directory/'batch-plan.json').exists():
            raise Hold('G batch already frozen; resume consumes existing plans only')
        # Never inspect an annotation result while constructing these plans.
        write_json(directory/'closure-reference.json',binding,exclusive=True)
        for c,p,flight in zip(candidates,plans,preflights):
            write_json(directory/'requests'/(c['candidate_id']+'.json'),p,exclusive=True)
            if flight['eligible']:
                ledger.reserve('G:'+c['candidate_id'],c['cost_tiebreak_reference_USD'],'G-pilot-annotation')
        batch={'kind':'G_FROZEN_FOUR_CANDIDATE_PRACTICE','at':stamp(),'amendment_sha256':AMENDMENT,
               'plans':[{k:v for k,v in p.items() if k!='body'} for p in plans],
               'preflights':preflights,'confirmation_sha256':digest(confirmations),
               'pass_bar_sha256':file_hash(contract_g.EVIDENCE/'pass-bar.proposed.json'),
               'closure_reference_sha256':digest(binding),'budget_carry_forward_sha256':file_hash(SHARED_BUDGET/'carry-forward.json'),
               'maximum_total_candidate_reference_usd':'0.4980736',
               'candidate_order':[c['candidate_id'] for c in candidates],
               'authorizations':'Will specified four candidates one run each, then G adopted',
               'no_retries':True,'production_enabled':False}
        write_json(directory/'account-confirmations.json',confirmations,exclusive=True)
        write_json(directory/'batch-plan.json',batch,exclusive=True)
        return {k:v for k,v in batch.items() if k not in ('plans',)}


def normalize(candidate, raw):
    n=candidate['run_order'];requested=candidate['exact_requested_model_id']
    model=raw.get('model')
    if model is not None and model!=requested:
        raise Hold('Explicit served model identity mismatch')
    if n==1:
        text=[];refusal=False
        for message in raw.get('output',[]):
            for part in message.get('content',[]):
                if part.get('type')=='refusal':refusal=True
                if part.get('type')=='output_text':text.append(part.get('text',''))
        usage=raw.get('usage',{})
        complete=raw.get('status')=='completed' and not raw.get('incomplete_details') and not refusal
        finish=raw.get('status')
        inputs=usage.get('input_tokens');outputs=usage.get('output_tokens')
        reasoning=usage.get('output_tokens_details',{}).get('reasoning_tokens')
        content=''.join(text)
    elif n in (2,3):
        choices=raw.get('choices',[])
        if len(choices)!=1:raise Hold('Exactly one G candidate completion required')
        choice=choices[0];message=choice.get('message',{});content=message.get('content','')
        if isinstance(content,list):
            content=''.join(p.get('text','') for p in content if p.get('type')=='text')
        finish=choice.get('finish_reason')
        complete=finish=='stop' and not message.get('tool_calls') and not message.get('refusal')
        usage=raw.get('usage',{});inputs=usage.get('prompt_tokens');outputs=usage.get('completion_tokens')
        reasoning=usage.get('completion_tokens_details',{}).get('reasoning_tokens')
    else:
        message=raw.get('message',{})
        content=''.join(p.get('text','') for p in message.get('content',[]) if p.get('type')=='text')
        finish=raw.get('finish_reason');complete=finish=='COMPLETE' and not message.get('tool_calls')
        usage=raw.get('usage',{});tokens=usage.get('tokens',{})
        inputs=tokens.get('input_tokens');outputs=tokens.get('output_tokens')
        reasoning=tokens.get('thinking_tokens')
    accounting=(type(inputs) is int and type(outputs) is int and inputs>0 and 0<outputs<=16384 and inputs<=65536)
    if not isinstance(content,str):raise Hold('G response text shape invalid')
    return {'text':content,'finish':finish,'input_tokens':inputs,'output_tokens':outputs,
            'complete':complete,'accounting_valid':accounting,
            'reasoning_tokens':reasoning,'reported_model':model,
            'model_identity_evidence':'returned-exact' if model else 'exact-request plus preflight; response omits model revision',
            'provider_response_id':raw.get('id')}


def run_one(directory, candidate_id, exchange=_exchange):
    directory=writable(directory);candidates,_=contract_g.frozen();contract=contract_g.render()
    if directory!=WORKSPACE.resolve():
        raise Hold('G permits only the registered qualification workspace')
    candidate=next((c for c in candidates if c['candidate_id']==candidate_id),None)
    if candidate is None:raise Hold('No fifth candidate or replacement')
    batch=read_json(directory/'batch-plan.json')
    i=candidate['run_order']-1;flight=batch['preflights'][i]
    path=directory/'requests'/(candidate_id+'.json');plan=read_json(path)
    if (plan!=contract_g.request(candidate,contract) or
            batch['plans'][i]!={k:v for k,v in plan.items() if k!='body'} or
            digest(read_json(directory/'closure-reference.json'))!=batch['closure_reference_sha256'] or
            closure_reference(contract)!=read_json(directory/'closure-reference.json')):
        raise Hold('Frozen G plan/closure changed')
    # Previous candidates must be durably terminal, even when they failed or were skipped.
    if any(not (directory/'outcomes'/(c['candidate_id']+'.json')).exists() for c in candidates[:i]):
        raise Hold('G fixed run order requires all earlier outcomes first')
    outcome_path=directory/'outcomes'/(candidate_id+'.json')
    with lock(directory/'batch-lock'):
        if outcome_path.exists() or (directory/'attempts'/(candidate_id+'.json')).exists():
            raise Hold('G one-use slot already consumed; uncertainty never authorizes a retry')
        attempt={'candidate_id':candidate_id,'at':stamp(),'request_sha256':plan['body_sha256'],
                 'eligible':flight['eligible'],'maximum_generation_submissions':1,
                 'submission_status':'may-have-submitted' if flight['eligible'] else 'not-submitted-preflight',
                 'batch_plan_sha256':file_hash(directory/'batch-plan.json')}
        write_json(directory/'attempts'/(candidate_id+'.json'),attempt,exclusive=True)
    if not flight['eligible']:
        value={'candidate_id':candidate_id,'status':flight['status'],'passed':False,'generation_submissions':0,
               'diagnostics':{'received_bytes':0,'error_type':flight.get('error_type')},'practice_only':True}
        write_json(outcome_path,value,exclusive=True);return value
    # Reservation must still exist in the shared carry-forward ledger at submission time.
    if sum(r['action_id']=='G:'+candidate_id for r in rows(budget().path))!=1:
        raise Hold('Exactly one prior shared-spend reservation required')
    try:
        capture=exchange(candidate,'POST',candidate['endpoint'],plan['body'])
    except Exception as exc:
        capture={'wire':b'','http_status':None,'provider_request_id':None,'error_type':type(exc).__name__,
                 'started_at':stamp(),'ended_at':stamp(),'elapsed_seconds':0,'timeout_seconds':600,'submissions':1}
    wire=capture['wire']
    facts={k:v for k,v in capture.items() if k!='wire'}
    facts.update(received_bytes=len(wire),received_sha256=digest(wire),parse_ok=False,structural_ok=False,
                 visible_characters=0,visible_words=0,source_reference_count=0,covered_ids=0,
                 duplicate_ids=0,unexpected_ids=0,repeated_eightgram_fraction=None)
    payload={'wire_base64':base64.b64encode(wire).decode(),'normalized_text':None,'labels':None}
    status='hold-transport' if capture.get('error_type') else 'hold-response'
    try:
        raw=strict_json(wire.decode('utf-8'));facts['parse_ok']=True
        normalized=normalize(candidate,raw)
        payload['normalized_text']=normalized.pop('text')
        facts.update(normalized)
        text=payload['normalized_text'];words=text.split()
        grams=[tuple(words[j:j+8]) for j in range(max(0,len(words)-7))]
        facts.update(visible_characters=len(text),visible_words=len(words),visible_sha256=digest(text.encode()),
                     repeated_eightgram_fraction=(1-len(set(grams))/len(grams)) if grams else 0)
        try:
            parsed=strict_json(text);rs=parsed.get('elements',[])
            ids=[r.get('element_id') for r in rs if isinstance(r,dict)]
            facts.update(covered_ids=len(set(ids)&set(contract['element_ids'])),duplicate_ids=len(ids)-len(set(ids)),
                         unexpected_ids=len(set(ids)-set(contract['element_ids'])),
                         source_reference_count=sum(len(r.get('source_spans',[])) for r in rs if isinstance(r,dict)))
        except Exception:pass
        if capture.get('error_type') or not facts['complete'] or not facts['accounting_valid']:
            raise Hold('HTTP/transport, completion or token accounting failure')
        payload['labels']=contract_g.validate_response(text,contract)
        facts['structural_ok']=True;status='structurally-complete-semantic-review-pending'
    except Exception as exc:
        facts['validation_error_type']=type(exc).__name__
    seal={'kind':'G_SEALED_UNTIL_ORIGINAL_HUMAN_CLOSURE','candidate_id':candidate_id,
          'closure_reference_sha256':batch['closure_reference_sha256'],'request_sha256':plan['body_sha256'],
          'payload':payload}
    seal_path=directory/'sealed'/(candidate_id+'.json')
    # Raw capture is retained before publishing any terminal result, including failure.
    write_json(seal_path,seal,exclusive=True)
    index={'candidate_id':candidate_id,'seal_sha256':file_hash(seal_path),'diagnostics':facts,
           'closure_reference_sha256':batch['closure_reference_sha256']}
    write_json(directory/'diagnostics'/(candidate_id+'.json'),index,exclusive=True)
    value={'candidate_id':candidate_id,'status':status,'passed':False,'generation_submissions':1,
           'diagnostics':facts,'sealed_raw_sha256':file_hash(seal_path),'practice_only':True,
           'no_retry':True}
    write_json(outcome_path,value,exclusive=True)
    return value
