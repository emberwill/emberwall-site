"""Adopted H: the single unused Sol slot, with G's exact contract and no retries."""
import base64
from copy import deepcopy
from decimal import Decimal
import http.client
import os
from pathlib import Path
import re
import time
from .core import ROOT, Hold, canonical, digest, file_hash, lock, read_json, rows, stamp, writable, write_json
from . import annotation_g as g
from . import qualification_g as q
from .annotation_f import strict_json
from .ledger import SpendLedger

EVIDENCE = ROOT/'records/phase-b2/sol-fault-20261207'
WORKSPACE = ROOT/'work/will-annotator-h-sol-pilot-20261207'
AMENDMENT = ROOT.parent/'protocol/PROTOCOL-AMENDMENT-H-2026-12-07.md'
SHA256 = '2b4bebb6eb59d86bf1e7831f6e83f33e55cb0043b0a5fa0a7fe76b1326263bf4'
PARENT_SHA256 = '98a6e4e7856eeba0186e8f7961241a6b1e7668645186a813ecc5f12a1d03325e'
BASELINE_SHA256 = 'ca61007b820fa88068d63d7871d12d0f3c3340c48cd8243b3c3e618f592df359'
MANIFEST_SHA256 = '6fe33b5eb163b08397322bab6851681f2088bb518f1c875c41736b1bef8fe855'
CID = 'openai-sol61'
ATTEMPT = 'openai-sol61-H-01'
BODY_SHA256 = '453b496ef5469b60262456cdb93fa7a2d59cda44475a496e6f82f697bdfaa0b1'
GET = 'https://api.openai.com/v1/models/gpt-6.1-sol'
POST = 'https://api.openai.com/v1/responses'


def directory_only(directory):
    directory = writable(directory)
    if directory != WORKSPACE.resolve():
        raise Hold('H has one fixed workspace; no alternate attempt directories')
    return directory


def authority():
    """Revalidate adoption, exact G evidence, old non-run, pass bar and closure."""
    if file_hash(AMENDMENT) != SHA256 or file_hash(EVIDENCE/'proposal-manifest.json') != MANIFEST_SHA256:
        raise Hold('Exact adopted H and original proposal manifest required')
    adoption = read_json(EVIDENCE/'adoption.json')
    if (adoption['adoption_words'] != 'H adopted' or adoption['principal'] != 'Will'
            or adoption['adopted_sha256'] != SHA256 or adoption['project_data_sharing_off'] is not True):
        raise Hold('H adoption/account ruling differs')
    manifest = read_json(EVIDENCE/'proposal-manifest.json')['files']
    for name, sha in manifest.items():
        if file_hash(EVIDENCE/name) != sha: raise Hold('Original H proposal evidence changed')
    parent = ROOT/'records/phase-b2/protected-before-20261207-g.json'
    baseline = ROOT/'records/phase-b2/protected-before-20261207-h.json'
    expected = deepcopy(read_json(parent))
    expected[str(ROOT.parent/'protocol')][AMENDMENT.name] = SHA256
    if (file_hash(parent) != PARENT_SHA256 or file_hash(baseline) != BASELINE_SHA256
            or read_json(baseline) != expected):
        raise Hold('H baseline must derive solely from exact G')
    binding = read_json(EVIDENCE/'frozen-sol-bindings.json')
    if any(file_hash(path) != sha for path, sha in binding['files'].items()):
        raise Hold('G frozen request, original outcomes or qualification evidence changed')
    candidates, _ = g.frozen()
    originals = [read_json(q.WORKSPACE/'outcomes'/(c['candidate_id']+'.json')) for c in candidates]
    old = read_json(q.WORKSPACE/'attempts/openai-sol61.json')
    if ([r['generation_submissions'] for r in originals] != [0, 1, 1, 1]
            or any(r['passed'] is not False for r in originals)
            or old['eligible'] is not False or old['submission_status'] != 'not-submitted-preflight'
            or read_json(q.WORKSPACE/'metadata-readiness.json')[0]['http_status'] != 401):
        raise Hold('H restores only Sol zero-submission precondition non-run; all G rows remain terminal')
    contract = g.render()
    plan = read_json(q.WORKSPACE/'requests/openai-sol61.json')
    closure = q.closure_reference(contract)
    if (plan != g.request(candidates[0], contract) or digest(plan['body']) != BODY_SHA256
            or len(canonical(plan['body'])) != 55317 or plan['timeout_seconds'] != 600
            or closure != binding['raw_output_guard']):
        raise Hold('Exact G body/messages/schema/settings/closure required')
    return candidates[0], contract, plan, closure, originals


def freeze(directory):
    directory = directory_only(directory)
    candidate, contract, plan, closure, _ = authority()
    with lock(directory/'authority-lock'):
        if (directory/'frozen-plan.json').exists(): raise Hold('H already frozen; no new authority')
        spend = read_json(EVIDENCE/'spend-plan.proposed.json')
        if (file_hash(q.SHARED_BUDGET/'spend.jsonl') != spend['source_ledger_sha256']
                or file_hash(q.SHARED_BUDGET/'exchange-basis.json') != spend['fx_sha256']):
            raise Hold('Shared G spend/FX changed before H freezing')
        with (directory/'budget-source.jsonl').open('xb') as handle:
            handle.write((q.SHARED_BUDGET/'spend.jsonl').read_bytes())
        write_json(directory/'request.json', plan, exclusive=True)
        write_json(directory/'closure-reference.json', closure, exclusive=True)
        frozen = {'kind': 'H_ONE_UNUSED_G_SOL_SLOT', 'at': stamp(), 'candidate_id': CID,
            'attempt_id': ATTEMPT, 'G_sha256': q.AMENDMENT, 'H_sha256': SHA256,
            'original_request_file_sha256': file_hash(q.WORKSPACE/'requests/openai-sol61.json'),
            'request_sha256': digest(plan), 'body_sha256': BODY_SHA256,
            'closure_reference_sha256': digest(closure),
            'pass_bar_sha256': file_hash(g.EVIDENCE/'pass-bar.proposed.json'),
            'maximum_total_Sol_generation_posts_G_plus_H': 1, 'metadata_calls_maximum': 1,
            'other_candidate_slots_restored': [], 'project_data_sharing_off': True,
            'sharing_confirmation_source': 'Will direct ruling; timestamp unavailable',
            'budget_source_sha256': spend['source_ledger_sha256'], 'fx_sha256': spend['fx_sha256'],
            'fallback_sha256': file_hash(EVIDENCE/'fallback-precommitment.json'),
            'exception_after_other_results_known': True, 'production_enabled': False}
        write_json(directory/'frozen-plan.json', frozen, exclusive=True)
    return frozen


def frozen(directory):
    directory = directory_only(directory)
    candidate, contract, plan, closure, originals = authority()
    value = read_json(directory/'frozen-plan.json')
    if (value['H_sha256'] != SHA256 or value['candidate_id'] != CID or value['attempt_id'] != ATTEMPT
            or value['maximum_total_Sol_generation_posts_G_plus_H'] != 1
            or value['metadata_calls_maximum'] != 1 or value['other_candidate_slots_restored'] != []
            or value['G_sha256'] != q.AMENDMENT or read_json(directory/'request.json') != plan
            or value['request_sha256'] != digest(plan) or value['body_sha256'] != BODY_SHA256
            or read_json(directory/'closure-reference.json') != closure
            or value['closure_reference_sha256'] != digest(closure)
            or value['pass_bar_sha256'] != file_hash(g.EVIDENCE/'pass-bar.proposed.json')
            or value['fallback_sha256'] != file_hash(EVIDENCE/'fallback-precommitment.json')
            or value['project_data_sharing_off'] is not True):
        raise Hold('H frozen authority/request/closure changed')
    return candidate, contract, plan, closure, originals


def verified():
    result = read_json(EVIDENCE/'verification.json')
    implemented = read_json(EVIDENCE/'implementation-manifest.json')
    if (result['successful'] is not True or result['protected']['protected_unchanged'] is not True
            or result['protected']['baseline_sha256'] != BASELINE_SHA256
            or implemented['verification_sha256'] != file_hash(EVIDENCE/'verification.json')
            or any(file_hash(ROOT/name) != sha for name, sha in implemented['files'].items())):
        raise Hold('Successful H offline verification and unchanged implemented sources required')
    protected = read_json(ROOT/'records/phase-b2/protected-before-20261207-h.json')
    for name, expected in protected.items():
        path = Path(name)
        actual = ({p.relative_to(path).as_posix():file_hash(p) for p in sorted(path.rglob('*')) if p.is_file()}
                  if isinstance(expected, dict) else file_hash(path))
        if actual != expected: raise Hold('Protected bytes changed after H verification')


def persisted_credential():
    """Read only the named persisted USER key; never consult inherited env or hash it."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0, winreg.KEY_READ) as handle:
            value, kind = winreg.QueryValueEx(handle, 'OPENAI_API_KEY')
        if (kind not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) or not isinstance(value, str)
                or not value or value.startswith(('REPLACE', 'PENDING')) or value != value.strip()):
            raise ValueError()
        return value
    except Exception:
        raise Hold('Named persisted user credential unavailable; no inherited-key fallback') from None


def _exchange(method, body, key):
    """One exact HTTPS request. No SDK, redirects, proxies, retries or continuations."""
    if method not in ('GET', 'POST'): raise Hold('H only GET or POST')
    if method == 'POST':
        _, _, plan, _, _ = authority()
        if canonical(body) != canonical(plan['body']): raise Hold('H refuses changed G body')
    elif body is not None: raise Hold('H metadata has no body')
    timeout = 600 if method == 'POST' else 120
    path = '/v1/responses' if method == 'POST' else '/v1/models/gpt-6.1-sol'
    cap = {'wire': b'', 'http_status': None, 'provider_request_id': None, 'error_type': None,
           'started_at': stamp(), 'timeout_seconds': timeout, 'submissions': int(method == 'POST')}
    started = time.monotonic(); deadline = started + timeout
    conn = http.client.HTTPSConnection('api.openai.com', timeout=timeout)
    try:
        conn.request(method, path, body=canonical(body) if body is not None else None,
            headers={'Authorization': 'Bearer '+key, 'Accept': 'application/json', 'Content-Type': 'application/json'})
        remaining = deadline - time.monotonic()
        if remaining <= 0: raise TimeoutError()
        if conn.sock: conn.sock.settimeout(remaining)
        response = conn.getresponse(); cap['http_status'] = response.status
        rid = response.getheader('x-request-id')
        if rid and re.fullmatch(r'[A-Za-z0-9:_-]{1,256}', rid): cap['provider_request_id'] = rid
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0: raise TimeoutError()
            if conn.sock: conn.sock.settimeout(remaining)
            part = response.read1(65536)
            if not part: break
            cap['wire'] += part
            if len(cap['wire']) > 8*1024*1024: raise Hold('H diagnostic receive bound')
        if not 200 <= response.status < 300: cap['error_type'] = 'HTTPStatusError'
    except http.client.IncompleteRead as exc:
        cap['wire'] += exc.partial; cap['error_type'] = 'IncompleteRead'
    except Exception as exc:
        cap['error_type'] = type(exc).__name__  # Never stringify exceptions or headers.
    finally:
        conn.close(); cap.update(ended_at=stamp(), elapsed_seconds=time.monotonic()-started)
    return cap


def durable(path, value):
    write_json(path, value, exclusive=True)
    with Path(path).open('r+b') as handle: os.fsync(handle.fileno())


def budget(directory, reserve=False):
    value = read_json(directory/'frozen-plan.json')
    source = directory/'budget-source.jsonl'
    if (file_hash(source) != value['budget_source_sha256']
            or file_hash(q.SHARED_BUDGET/'exchange-basis.json') != value['fx_sha256']
            or not (q.SHARED_BUDGET/'spend.jsonl').read_bytes().startswith(source.read_bytes())):
        raise Hold('H must carry every G reservation and the exact frozen FX')
    carry = read_json(q.SHARED_BUDGET/'carry-forward.json')
    if (file_hash(carry['source_path']) != carry['source_sha256']
            or file_hash(carry['exchange_path']) != carry['exchange_sha256']):
        raise Hold('Original q01 carry-forward changed')
    ledger = SpendLedger(q.SHARED_BUDGET)
    action = 'H:'+CID
    if reserve:
        if any(r['action_id'] in (action, 'G:'+CID) for r in rows(ledger.path)):
            raise Hold('Sol reservation already present; no extra exercise')
        ledger.reserve(action, '0.294912', 'H-original-G-Sol-qualification')
    matches = [r for r in rows(ledger.path) if r['action_id'] == action]
    if (len(matches) != 1 or Decimal(matches[0]['maximum_usd']) != Decimal('0.294912')
            or matches[0]['exchange_basis_sha256'] != digest(ledger.fx) or ledger.spent() > 25):
        raise Hold('One bounded original Sol reservation required within shared CAD25')
    return {'reserved_cad': str(ledger.spent()), 'cap_cad': '25',
            'Sol_maximum_usd': '0.294912', 'Sol_reserved_cad': matches[0]['reserved_cad'],
            'actual_usage_cost': 'unknown until provider reconciliation; reservation is not actual charge'}


def eligibility():
    evidence = read_json(EVIDENCE/'public-eligibility.json')
    input_rate = max(Decimal(evidence['input_usd_per_million']),
                     Decimal(evidence['cache_write_usd_per_million']))
    maximum = (Decimal(65536)*input_rate + Decimal(16384)*Decimal(evidence['output_usd_per_million']))/1000000
    if (evidence['model'] != 'gpt-6.1-sol' or evidence['context_tokens'] < 81920
            or evidence['schema_supported'] is not True or evidence['high_reasoning_supported'] is not True
            or not maximum.is_finite() or maximum > Decimal('0.294912')
            or evidence['frozen_maximum_bounds_applicable_charges'] is not True):
        raise Hold('Unresolved context/schema/reasoning/tariff prerequisite; no substitution')
    return evidence


def _fault(directory, status, diagnostics):
    value = {'candidate_id': CID, 'attempt_id': ATTEMPT, 'status': status, 'passed': False,
        'generation_submissions': 0, 'model_judgment': None, 'fault_class': 'precondition-non-run',
        'diagnostics': {'received_bytes': 0, 'received_sha256': digest(b''), 'visible_characters': 0,
            'visible_words': 0, 'covered_ids': 0, 'source_reference_count': 0, 'structural_ok': False,
            'started_at': stamp(), 'ended_at': stamp(), 'elapsed_seconds': 0,
            **diagnostics}, 'no_retry': True, 'practice_only': True}
    write_json(directory/'outcomes/openai-sol61.json', value, exclusive=True)
    return value


def execute(directory, exchange=None):
    directory = directory_only(directory)
    candidate, contract, plan, closure, _ = frozen(directory)
    verified()
    with lock(directory/'authority-lock'):
        if any((directory/name).exists() for name in ('exercise.json', 'metadata.json', 'attempts/openai-sol61.json', 'outcomes/openai-sol61.json')):
            raise Hold('H exercise consumed; no metadata or generation retry')
        durable(directory/'exercise.json', {'at': stamp(), 'candidate_id': CID, 'attempt_id': ATTEMPT,
            'authority_sha256': SHA256, 'frozen_plan_sha256': file_hash(directory/'frozen-plan.json'),
            'metadata_slot_consumed_before_access': True, 'no_retry_even_if_interrupted': True})
    exchange = exchange or _exchange
    try: key = persisted_credential()
    except Hold:
        return _fault(directory, 'not-run-persisted-credential-unavailable', {'metadata_calls': 0, 'error_type': 'CredentialUnavailable'})
    started = stamp()
    try: cap = exchange('GET', None, key)
    except Exception as exc:
        cap = {'wire': b'', 'http_status': None, 'error_type': type(exc).__name__,
               'started_at': started, 'ended_at': stamp(), 'elapsed_seconds': 0, 'timeout_seconds': 120}
    metadata = {k:v for k,v in cap.items() if k not in ('wire', 'submissions')}
    metadata.update(metadata_calls=1, generation_submissions=0, model_access_verified=False,
        received_bytes=len(cap['wire']), received_sha256=digest(cap['wire']), exact_requested_model='gpt-6.1-sol')
    if not cap['error_type'] and isinstance(cap.get('http_status'), int) and 200 <= cap['http_status'] < 300:
        try:
            raw = strict_json(cap['wire'].decode('utf-8'))
            if raw.get('id') == 'gpt-6.1-sol':
                metadata.update(model_access_verified=True, observed_model=raw['id'],
                    observed_capabilities={k:raw[k] for k in ('capabilities','context_length','endpoints','features') if k in raw})
        except Exception as exc: metadata['error_type'] = type(exc).__name__
    write_json(directory/'metadata.json', metadata, exclusive=True)
    if not metadata['model_access_verified']:
        return _fault(directory, 'not-run-fresh-metadata-fault', metadata)
    try:
        evidence = eligibility()
        if ('context_length' in metadata.get('observed_capabilities', {})
                and metadata['observed_capabilities']['context_length'] < 81920):
            raise Hold('Returned context insufficient')
        cost = budget(directory, reserve=True)
        frozen(directory); verified()
    except Exception as exc:
        return _fault(directory, 'not-run-unresolved-prerequisite',
            dict(metadata, prerequisite_error_type=type(exc).__name__))
    # The only generation authority is durably spent before entering transport.
    durable(directory/'attempts/openai-sol61.json', {'candidate_id': CID, 'attempt_id': ATTEMPT,
        'at': stamp(), 'H_sha256': SHA256, 'request_sha256': BODY_SHA256,
        'submission_status': 'may-have-submitted', 'maximum_generation_submissions': 1,
        'public_eligibility_sha256': digest(evidence), 'budget': cost})
    try: cap = exchange('POST', plan['body'], key)
    except Exception as exc:
        cap = {'wire': b'', 'http_status': None, 'error_type': type(exc).__name__,
               'started_at': stamp(), 'ended_at': stamp(), 'elapsed_seconds': 0, 'timeout_seconds': 600, 'submissions': 1}
    finally: key = None
    return record_response(directory, candidate, contract, plan, closure, cap)


def record_response(directory, candidate, contract, plan, closure, capture):
    """Retain raw bytes and numeric content diagnostics before every acceptance gate."""
    wire = capture['wire']; facts = {k:v for k,v in capture.items() if k != 'wire'}
    facts.update(received_bytes=len(wire), received_sha256=digest(wire), parse_ok=False, structural_ok=False,
        visible_characters=0, visible_words=0, source_reference_count=0, covered_ids=0,
        duplicate_ids=0, unexpected_ids=0, repeated_eightgram_fraction=None)
    payload = {'wire_base64': base64.b64encode(wire).decode(), 'normalized_text': None, 'labels': None}
    status = 'fail-transport' if capture.get('error_type') else 'fail-response'
    try:
        raw = strict_json(wire.decode('utf-8')); facts['parse_ok'] = True
        text = ''.join(p.get('text', '') for m in raw.get('output', []) for p in m.get('content', []) if p.get('type') == 'output_text')
        payload['normalized_text'] = text; words = text.split()
        grams = [tuple(words[j:j+8]) for j in range(max(0, len(words)-7))]
        facts.update(visible_characters=len(text), visible_words=len(words), visible_sha256=digest(text.encode()),
            repeated_eightgram_fraction=(1-len(set(grams))/len(grams)) if grams else 0)
        try:
            rs = strict_json(text).get('elements', [])
            ids = [r.get('element_id') for r in rs if isinstance(r, dict)]
            facts.update(covered_ids=len(set(ids)&set(contract['element_ids'])), duplicate_ids=len(ids)-len(set(ids)),
                unexpected_ids=len(set(ids)-set(contract['element_ids'])),
                source_reference_count=sum(len(r.get('source_spans', [])) for r in rs if isinstance(r, dict)))
        except Exception: pass
        normalized = q.normalize(candidate, raw); normalized.pop('text'); facts.update(normalized)
        if (capture.get('error_type') or not isinstance(capture.get('http_status'), int)
                or not 200 <= capture['http_status'] < 300 or not facts['complete'] or not facts['accounting_valid']):
            raise Hold('Transport, completion or accounting failure')
        payload['labels'] = g.validate_response(text, contract)
        facts['structural_ok'] = True; status = 'structurally-complete-semantic-review-pending'
    except Exception as exc: facts['validation_error_type'] = type(exc).__name__
    seal = {'kind': 'H_SEALED_UNTIL_ORIGINAL_HUMAN_CLOSURE', 'candidate_id': CID,
        'H_sha256': SHA256, 'closure_reference_sha256': digest(closure),
        'request_sha256': plan['body_sha256'], 'payload': payload}
    path = directory/'sealed/openai-sol61.json'; write_json(path, seal, exclusive=True)
    write_json(directory/'diagnostics/openai-sol61.json', {'candidate_id': CID, 'seal_sha256': file_hash(path),
        'diagnostics': facts, 'closure_reference_sha256': digest(closure)}, exclusive=True)
    value = {'candidate_id': CID, 'attempt_id': ATTEMPT, 'status': status, 'passed': False,
        'generation_submissions': 1, 'diagnostics': facts, 'sealed_raw_sha256': file_hash(path),
        'practice_only': True, 'no_retry': True}
    write_json(directory/'outcomes/openai-sol61.json', value, exclusive=True)
    return value


def unseal(directory):
    frozen(directory)
    path = directory/'sealed/openai-sol61.json'
    seal = read_json(path)
    if seal['H_sha256'] != SHA256 or seal['request_sha256'] != BODY_SHA256:
        raise Hold('H sealed request/authority changed')
    return q.unseal(directory, CID)


def branch(outcome):
    if outcome.get('passed') is True:
        return {'action': 'propose-Sol-for-prospective-final-grant', 'selected_candidate': CID,
            'scoring_mode': 'annotator-proposes-Will-adjudicates', 'audit_removal_authorized': False}
    return {'action': 'propose-separate-audit-removal-scope-amendment', 'selected_candidate': None,
        'reason': 'feasibility-precondition-fault' if outcome['generation_submissions'] == 0 else 'Sol-did-not-qualify',
        'slipped_error_measures_if_removal_adopted': 'untested', 'human_only_rollover': False,
        'audit_removal_authorized': False, 'final_grant_blocked_pending_scope_adoption': True}


def report(directory, semantic_reviews_path):
    directory = directory_only(directory)
    _, _, _, _, originals = frozen(directory)
    outcome = read_json(directory/'outcomes/openai-sol61.json')
    comparison = None
    if outcome['diagnostics'].get('structural_ok'):
        payload = unseal(directory)
        reviews = read_json(semantic_reviews_path)
        assessment = g.qualify(payload['labels'], reviews)
        outcome.update(passed=assessment['passed'], qualification=assessment,
            status='pass' if assessment['passed'] else 'fail-semantic')
        comparison = {'original_human_judgments': read_json(g.PILOT/'scoring/pre-annotator-scoring.json')['elements'],
            'candidate_labels': payload['labels']['elements']}
    result = {'kind': 'H_PRACTICE_QUALIFICATION_NOT_FIELD_AGREEMENT', 'at': stamp(),
        'H_sha256': SHA256, 'G_sha256': q.AMENDMENT, 'original_G_results': originals,
        'old_Sol_http_status': 401, 'old_Sol_generation_submissions': 0,
        'H_result': outcome, 'branch': branch(outcome), 'comparison': comparison,
        'semantic_review_sha256': file_hash(semantic_reviews_path) if semantic_reviews_path else None,
        'exception_after_other_results_known': True, 'principal_authority': 'Will',
        'evaluated_occurrence_agreement_statistic': None, 'production_enabled': False, 'grant_r2_unchanged': True}
    write_json(directory/'qualification-report.json', result, exclusive=True)
    return {k:v for k,v in result.items() if k != 'comparison'}
