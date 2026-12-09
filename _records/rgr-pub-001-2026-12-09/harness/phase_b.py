"""Phase B qualification CLI. Will makes all real calls. No production release."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from pubharness.core import ROOT, Hold, digest, file_hash, halifax, instant, now, read_json, rows, stamp, writable, write_json
from pubharness.transport_b import HTTP, Intent, Zenodo, Buttondown, adopt, credential_status, zenodo_evidence, buttondown_evidence, ALL_SUBSCRIBERS_FILTERS, metadata_matches, buttondown_matches


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', required=True, help='Private qualification directory under harness/work')
    p.add_argument('--operator', choices=['Will'])
    p.add_argument('--allow-live', action='store_true', help='Will personally authorizes this invocation')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    s = sub.add_parser('packet-size')
    s.add_argument('--packet', required=True)
    s = sub.add_parser('qwen-diagnostics', help='Local metadata only; no model call')
    s.add_argument('--id', required=True)
    s.add_argument('--packet', help='Exact source-only packet for an explicit closure association')
    s.add_argument('--bind-closure', action='store_true', help='Will confirms this packet corresponds to the hashed human closure')
    s = sub.add_parser('clock')
    for k in ('reference', 'reference-at', 'max-age-seconds', 'max-skew-seconds'):
        s.add_argument('--' + k, required=True)
    s = sub.add_parser('probe')
    s.add_argument('--service', choices=['zenodo-sandbox', 'zenodo-production', 'buttondown', 'mistral', 'ollama'], required=True)
    s.add_argument('--endpoint', default='http://127.0.0.1:11434')
    s = sub.add_parser('probe-public')
    s.add_argument('--config', required=True)
    s = sub.add_parser('zenodo-create')
    s.add_argument('--id', required=True)
    s.add_argument('--metadata', required=True)
    s = sub.add_parser('adopt')
    s.add_argument('--service', choices=['zenodo', 'buttondown'], required=True)
    s.add_argument('--id', required=True)
    s.add_argument('--provider-id', required=True)
    s.add_argument('--payload', required=True, help='Exact original metadata or subject/body JSON')
    for cmd in ('zenodo-upload', 'zenodo-publish'):
        s = sub.add_parser(cmd)
        s.add_argument('--id', required=True)
        if cmd == 'zenodo-upload':
            s.add_argument('--pdf', required=True)
    for cmd in ('git-local', 'git-private'):
        s = sub.add_parser(cmd)
        s.add_argument('--id', required=True)
        if cmd == 'git-private':
            s.add_argument('--origin', required=True)
    s = sub.add_parser('buttondown-draft')
    s.add_argument('--id', required=True)
    s.add_argument('--copy', required=True, help='JSON subject/body')
    s = sub.add_parser('chain-check')
    for k in ('zenodo-receipt', 'git-receipt', 'buttondown-receipt'):
        s.add_argument('--' + k, required=True)
    s = sub.add_parser('budget-init')
    s.add_argument('--fx', required=True)
    sub.add_parser('gemini-models')
    sub.add_parser('gemini-fixture')
    s=sub.add_parser('gemini-config-check')
    s.add_argument('--config',required=True)
    s = sub.add_parser('formation')
    for k in ('config', 'request', 'grant', 'snapshot-sha256'):
        s.add_argument('--' + k, required=True)
    s.add_argument('--retry-incomplete', action='store_true')
    for cmd in ('qwen-inspect', 'qwen-annotate'):
        s = sub.add_parser(cmd)
        s.add_argument('--config', required=True)
        s.add_argument('--endpoint', default='http://127.0.0.1:11434')
        if cmd == 'qwen-annotate':
            s.add_argument('--packet', required=True)
            s.add_argument('--id', required=True)
    for command in ('gemini-draft','gemini-import'):
        s = sub.add_parser(command)
        source=s.add_mutually_exclusive_group(required=True)
        source.add_argument('--fixture')
        source.add_argument('--manifest')
        for k in ('grant','request','support','inputs'):
            s.add_argument('--'+k)
        s.add_argument('--repair-defects',help='JSON array of exact stable failed-check references')
        if command=='gemini-draft':
            s.add_argument('--config',required=True)
            s.add_argument('--id',required=True)
        else:
            s.add_argument('--handoff',required=True)
            s.add_argument('--handoff-sha256',required=True)
    s = sub.add_parser('inbox-test')
    s.add_argument('--config', required=True)
    s.add_argument('--id', required=True)
    s = sub.add_parser('notice-flush')
    s.add_argument('--config', required=True)
    s.add_argument('--queue', required=True)
    s = sub.add_parser('bibliography')
    for k in ('source', 'note', 'output', 'provenance-output', 'source-description'):
        s.add_argument('--' + k, required=True)
    s = sub.add_parser('pilot-build')
    s.add_argument('--run0-closure', help='Will-supplied closure record; absent bundle is locked practice only')
    return p


def receipt(directory, name, value):
    # Versions retained, no overwrite of prior observations.
    path = directory / 'receipts' / (name + '-' + now().strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    record = {'kind': 'QUALIFICATION_NOT_FREEZE', 'command': name, 'observed_at': stamp(), 'result': value,
              'production_enabled': False}
    write_json(path, record, exclusive=True)
    return {'receipt': str(path), **record}


def http_for(args, service):
    bases = {'zenodo-sandbox': ('https://sandbox.zenodo.org', 'ZENODO_SANDBOX_TOKEN', 'Bearer'),
             'zenodo-production': ('https://zenodo.org', 'ZENODO_TOKEN', 'Bearer'),
             'buttondown': ('https://api.buttondown.com', 'BUTTONDOWN_API_KEY', 'Token'),
             'mistral': ('https://api.mistral.ai', 'MISTRAL_API_KEY', 'Bearer'),
             'gemini': ('https://generativelanguage.googleapis.com', 'GEMINI_API_KEY', None),
             'ollama': (getattr(args, 'endpoint', 'http://127.0.0.1:11434'), None, 'Bearer')}
    base, key, scheme = bases[service]
    headers = {'X-API-Version': '2026-04-01'} if service == 'buttondown' else None
    return HTTP(base, operator=args.operator, allow_live=args.allow_live, key=key, scheme=scheme, headers=headers)


def created(directory, identifier, provider):
    from pubharness.transport_b import simple_id
    prior = rows(directory / 'intents' / (provider + '-' + simple_id(identifier) + '.jsonl'))
    ack = next((r['observation'] for r in reversed(prior) if r.get('observation', {}).get('id')), None)
    if not ack:
        raise Hold('No confirmed/adopted qualification draft ID; reconcile creation first')
    return ack['id']


def clock_confirmation(reference, reference_at, max_age, max_skew, *, at=None):
    at = at or now()
    age = (at - instant(reference_at)).total_seconds()
    if not reference.strip() or not 0 < max_age <= 86400 or not 0 <= max_skew <= 300 or not 0 <= age <= max_age:
        raise Hold('Clock reference missing/future/stale, or freshness/skew rule invalid')
    return {'principal': 'Will', 'reference': reference, 'reference_observed_at': reference_at,
            'operator_confirmed_at': stamp(at), 'halifax': halifax(at).isoformat(), 'max_age_seconds': max_age,
            'maximum_operator_observed_skew_seconds': max_skew,
            'trust': 'operator confirms comparison; not independent time attestation'}


def chain_check(z, g, b):
    if z['result'].get('state') != 'published' or g['result'].get('state') != 'merged' or b['result'].get('state') != 'draft':
        raise Hold('Qualification chain requires sandbox published, private git merged, hidden email draft')
    if b['result'].get('archive') != 'hidden' or b['result'].get('audience') != 'all_subscribers':
        raise Hold('Qualification draft audience/archive unknown')
    if not instant(z['observed_at']) <= instant(g['observed_at']) <= instant(b['observed_at']):
        raise Hold('Original Zenodo -> git -> email gate order was not rehearsed')
    return {'order': ['Zenodo sandbox', 'private git branch', 'Buttondown hidden draft'],
            'state': 'qualification_chain_observed', 'production_email_send_and_archive': 'unqualified'}


def gemini_command(args,d):
    from pubharness.gemini_b2 import GeminiExecutor, legacy_references, scan_hygiene, role_pin
    from pubharness.drafting import context_from_inputs, model_context, check_store
    from pubharness.executor_b import import_handoff, defect_reference
    from pubharness.ledger import SpendLedger
    from pubharness.review import ReviewStore
    from pubharness.checks import evaluate
    from pubharness.schema import route
    if args.fixture:
        f=writable(args.fixture)
        marker=read_json(f/'B2-fixture.json')
        m=read_json(f/'manifest-v03.json');g=read_json(f/'grant-v03.DRILL.json');request=read_json(f/'request-v03.DRILL.json')
        support=read_json(f/'inputs/support.json');inputs=f/'inputs'
        if m['kind']!='DRILL' or marker.get('kind')!='B2_TRANSPORT_FIXTURE_NOT_GRANT_RATIFICATION' or marker['manifest_sha256']!=digest(m):
            raise Hold('Fixture identity changed; no relabelled mock authority accepted')
    else:
        if not all((args.grant,args.request,args.support,args.inputs)):
            raise Hold('Actual drafting needs exact manifest, grant, original request, support and input root')
        m,g,request,support=map(read_json,(args.manifest,args.grant,args.request,args.support));inputs=Path(args.inputs);f=writable(Path(args.manifest).parent)
        if (m['kind']!='DEVELOPMENT' or route(g,m)['route']!='regular' or
                any(p in m['standing']['prohibitions'] for p in ('no real model calls','no model calls'))):
            raise Hold('Ratified matching DEVELOPMENT authority is required; production stays disabled')
    if legacy_references({'manifest':m,'grant':g}):raise Hold('Active authority references a retired executor')
    admission=evaluate('C34',{'grant':g,'request':request})
    if admission['status']!='pass':raise Hold('C34 admission holds before executor submission')
    context=context_from_inputs(m,inputs,support)
    projected=model_context(m,context,context['voice_exemplars'])
    store=ReviewStore(f/'review',m['variables']['structured_site_update']['elements'],kind='DEVELOPMENT')
    defects=read_json(args.repair_defects) if args.repair_defects else []
    if args.command=='gemini-draft':
        c=read_json(args.config)
        if not args.fixture and m['standing']['roles']['executor']!=role_pin(c):
            raise Hold('Gemini API model/settings/paid terms differ from exact standing role pin')
        state=store.state()
        resumed=bool(state) and all(s['drafts'] and store.snapshot(s['drafts'][-1]['revision'])['provenance'].get('transport_action_id')==args.id
                                   for s in state.values() if s['plan']['required'])
        if not resumed:
            if any(e['event']=='review_started' for e in store.events()):raise Hold('Executor use after review began is forbidden')
            required=[s for s in state.values() if s['plan']['required']]
            if any(len(s['drafts'])>=2 or bool(s['drafts'])!=bool(defects) for s in required):
                raise Hold('One initial plus one concrete-check-linked private repair only')
            if defects:
                failed=[r for r in check_store(m,store,context) if r['status']!='pass']
                if any(ref not in [defect_reference(r) for r in failed] for ref in defects):raise Hold('Repair reference is not actual current failed evidence')
        repair=None
        if defects:
            path=d/'gemini-executor/repair-inputs'/(args.id+'.json')
            if path.exists():repair=read_json(path)
            else:
                if resumed:raise Hold('Prior repair input record is missing; do not regenerate it')
                repair={'failed_checks':[{'check_id':r['check_id'],'element_id':r.get('element_id'),'observed':r['observed'],'reference':defect_reference(r)} for r in failed],
                        'initial_payloads':{eid:store.snapshot(s['drafts'][0]['revision'])['payload'] for eid,s in state.items() if s['drafts']}}
                scan_hygiene(repair)
                write_json(path,repair,exclusive=True)
        transport=GeminiExecutor(http_for(args,'gemini'),c,SpendLedger(d/'budget'),d/'gemini-executor')
        result=transport.call(args.id,projected,repair=repair)
        handoff=read_json(result['handoff'])
    else:
        resumed=False;result={};handoff=read_json(args.handoff)
        if digest(handoff)!=args.handoff_sha256:raise Hold('Handoff changed since executor receipt')
    if handoff.get('provenance',{}).get('transport')!='gemini-api-b2':raise Hold('Only B2 Gemini API handoffs are accepted')
    checks=check_store(m,store,context) if resumed else import_handoff(m,context,store,handoff,repair=bool(defects),defect_refs=defects)
    checks_path=d/'gemini-checks'/((getattr(args,'id',None) or digest(handoff))+'-'+now().strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    write_json(checks_path,{'C34':admission,'draft_checks':checks},exclusive=True)
    return {**result,'admission':admission,'checks':checks,'approval':False,'production_enabled':False,
            'checks_receipt':str(checks_path),'boundary':'text-only API; no local executor, tools, filesystem or shell'}


def run(args):
    d = writable(args.directory)
    if not d.is_relative_to((ROOT / 'work').resolve()):
        raise Hold('Qualification records must stay under harness/work')
    d.mkdir(parents=True, exist_ok=True)
    c = args.command
    if c == 'status':
        return {'credentials': credential_status(), 'provider_calls': 0, 'production_enabled': False}
    if c == 'packet-size':
        from pubharness.annotation_f import render, public_contract
        return {**public_contract(render(read_json(args.packet))),
                'measurement':'Complete F messages UTF-8 bytes + 4096 template allowance; add standing output reserve'}
    if c == 'qwen-diagnostics':
        from pubharness.diagnostics_f import bind_closure, inspect_diagnostics
        association = None
        if args.bind_closure:
            if not args.packet:
                raise Hold('The exact packet is required to bind a diagnostic closure')
            association = bind_closure(d / 'scoring', args.id, read_json(args.packet), operator=args.operator)
        result = inspect_diagnostics(d / 'scoring', args.id)
        return {**result, 'closure_association': association, 'live_calls': 0}
    if c == 'clock':
        if args.operator != 'Will':
            raise Hold('Clock confirmation belongs to Will')
        return clock_confirmation(args.reference, args.reference_at, float(args.max_age_seconds), float(args.max_skew_seconds))
    if c == 'probe':
        paths = {'zenodo-sandbox': '/api/deposit/depositions', 'zenodo-production': '/api/deposit/depositions',
                 'buttondown': '/v1/ping', 'mistral': '/v1/models', 'ollama': '/api/version'}
        raw = http_for(args, args.service).request('GET', paths[args.service])
        # Do not persist account contents or subscriber identities.
        result = {'service': args.service, 'method': 'GET', 'path': paths[args.service], 'reachable': True,
                  'response_shape': type(raw).__name__, 'mutations': 0, 'freshness': 'Will selects max age before freeze'}
        if args.service == 'mistral':
            result['available_model_ids'] = [m.get('id') for m in raw.get('data', []) if isinstance(m.get('id'), str)]
        if args.service == 'ollama':
            result['runtime_version'] = raw.get('version', 'unknown')
        return result
    if c == 'probe-public':
        from pubharness.probe_b import public_probe
        return public_probe(read_json(args.config), operator=args.operator, allow_live=args.allow_live)
    if c == 'zenodo-create':
        from pubharness.transport_b import simple_id
        metadata = read_json(args.metadata)
        path = d / 'payloads' / ('zenodo-' + simple_id(args.id) + '.json')
        if path.exists() and read_json(path) != metadata:
            raise Hold('Qualification metadata changed for an existing identity')
        if not path.exists():
            write_json(path, metadata, exclusive=True)
        return Zenodo(http_for(args, 'zenodo-sandbox')).draft(d / 'intents', 'zenodo-' + args.id, metadata)
    if c == 'adopt':
        from pubharness.transport_b import simple_id
        pid, identifier = simple_id(args.provider_id), simple_id(args.id)
        payload = read_json(args.payload)
        if args.service == 'zenodo':
            raw = Zenodo(http_for(args, 'zenodo-sandbox')).get(pid)
            if payload.get('title') != 'RGR-QUAL-zenodo-' + identifier or raw.get('submitted') is not False or not metadata_matches(raw, payload):
                raise Hold('Adopted sandbox draft does not match exact original payload/marker')
            obs, original = zenodo_evidence(raw), {'metadata': payload}
        else:
            original = {'subject': payload['subject'], 'body': payload['body'], 'slug': 'rgr-qual-buttondown-' + identifier,
                        'status': 'draft', 'archival_mode': 'disabled', 'filters': ALL_SUBSCRIBERS_FILTERS}
            raw = http_for(args, 'buttondown').request('GET', '/v1/emails/' + pid)
            if not buttondown_matches(raw, original):
                raise Hold('Adopted Buttondown draft differs from original payload')
            obs = buttondown_evidence(raw)
        prior = rows(d / 'intents' / (args.service + '-' + identifier + '.jsonl'))
        if not prior or prior[0]['payload_sha256'] != digest(original):
            raise Hold('Adoption payload differs from durable original intent')
        adopt(d / 'intents', args.service + '-' + identifier, pid, obs)
        return obs
    if c in ('zenodo-upload', 'zenodo-publish'):
        z = Zenodo(http_for(args, 'zenodo-sandbox'))
        pid = created(d, args.id, 'zenodo')
        raw = z.get(pid)
        if raw.get('metadata', {}).get('title') != 'RGR-QUAL-zenodo-' + args.id:
            raise Hold('Only this qualification draft may be mutated')
        if not metadata_matches(raw, read_json(d / 'payloads' / ('zenodo-' + args.id + '.json'))):
            raise Hold('Sandbox metadata changed since reviewed qualification request')
        if c == 'zenodo-upload':
            pdf = Path(args.pdf)
            data = pdf.read_bytes()
            if not data.startswith(b'%PDF-'):
                raise Hold('Test upload must be a real PDF')
            payload = {'id': pid, 'filename': 'qualification.pdf', 'sha256': digest(data)}
            def observe(prior=None):
                current = z.get(pid)
                bucket = current.get('links', {}).get('bucket', '')
                from urllib.parse import urlsplit
                u = urlsplit(bucket)
                import re
                if u.netloc != 'sandbox.zenodo.org' or not re.fullmatch('/api/files/[A-Za-z0-9-]+', u.path):
                    raise Hold('Unexpected sandbox bucket')
                downloaded = z.http.request('GET', u.path + '/qualification.pdf', binary=True)
                if digest(downloaded) != payload['sha256']:
                    raise Hold('Sandbox file bytes differ; no replacement/retry')
                return {'id': pid, 'state': 'uploaded_verified', 'pdf_sha256': payload['sha256']}
            def submit():
                z.upload(pid, payload['filename'], data)
                return observe()
            return Intent(d / 'intents', 'upload-' + args.id, payload).run(submit, observe)
        upload = rows(d / 'intents' / ('upload-' + args.id + '.jsonl'))
        uploaded = next((r['observation'] for r in reversed(upload) if r.get('observation', {}).get('state') == 'uploaded_verified'), None)
        if not uploaded:
            raise Hold('Exact uploaded PDF must be verified before sandbox publish')
        def observed(prior):
            current = z.get(pid)
            state = zenodo_evidence(current)
            if state['state'] != 'published':
                raise Hold('C21 sandbox publish pending/unknown; observe again, never repeat mutation')
            if not state['doi'] or not metadata_matches(current, read_json(d / 'payloads' / ('zenodo-' + args.id + '.json'))):
                raise Hold('Published sandbox DOI or exact metadata missing')
            from urllib.parse import urlsplit
            import re
            bucket = urlsplit(current.get('links', {}).get('bucket', ''))
            if bucket.netloc != 'sandbox.zenodo.org' or not re.fullmatch('/api/files/[A-Za-z0-9-]+', bucket.path):
                raise Hold('Published sandbox file link unavailable')
            if [f['name'] for f in state['files']] != ['qualification.pdf']:
                raise Hold('Published sandbox file inventory differs')
            public_bytes = z.http.request('GET', bucket.path + '/qualification.pdf', binary=True, anonymous=True)
            if digest(public_bytes) != uploaded['pdf_sha256']:
                raise Hold('Anonymous sandbox PDF bytes differ from the reviewed upload')
            state.update(pdf_sha256=uploaded['pdf_sha256'], download_anonymous=True)
            return state
        def submit_publish():
            z.publish(pid)
            return observed([])
        return Intent(d / 'intents', 'publish-' + args.id, {'id': pid}).run(submit_publish, observed)
    if c in ('git-local', 'git-private'):
        from pubharness.git_b import QualificationGit
        from pubharness.core import git
        from pubharness.transport_b import simple_id
        identifier = simple_id(args.id)
        repo = d / ('git-' + identifier)
        origin = d / ('origin-' + identifier + '.git')
        if not repo.exists():
            repo.mkdir()
            git(repo, 'init', '-b', 'main')
            git(repo, 'config', 'user.name', 'RGR Qualification')
            git(repo, 'config', 'user.email', 'qualification@invalid.example')
            (repo / 'qualification.txt').write_text('Private Phase B qualification only\n', encoding='utf-8')
            git(repo, 'add', 'qualification.txt')
            git(repo, '-c', 'core.hooksPath=' + __import__('os').devnull, 'commit', '-m', 'Private qualification fixture')
        if c == 'git-local' and not origin.exists():
            origin.mkdir()
            git(origin, 'init', '--bare')
        adapter = QualificationGit(repo, args.origin if c == 'git-private' else origin, 'rgr-qualification/' + identifier,
                                   operator=args.operator, allow_live=args.allow_live,
                                   private_repo=args.origin if c == 'git-private' else None)
        return adapter.push(None, git(repo, 'rev-parse', 'HEAD'))
    if c == 'buttondown-draft':
        copy = read_json(args.copy)
        if set(copy) != {'subject', 'body'}:
            raise Hold('Only exact test subject/body accepted')
        return Buttondown(http_for(args, 'buttondown')).draft(d / 'intents', 'buttondown-' + args.id, **copy)
    if c == 'chain-check':
        return chain_check(read_json(args.zenodo_receipt), read_json(args.git_receipt), read_json(args.buttondown_receipt))
    if c == 'budget-init':
        from pubharness.ledger import SpendLedger
        from decimal import Decimal
        fx = read_json(args.fx)
        if (not all(fx.get(k) for k in ('cad_per_usd','source','observed_at','usage_baseline')) or
                fx.get('wallet_currency') != 'USD'):
            raise Hold('Complete actual dated FX and USD wallet baseline before initializing budget')
        rate = Decimal(str(fx['cad_per_usd']))
        if not rate.is_finite() or rate <= 0:
            raise Hold('Positive finite CAD-per-USD rate required')
        instant(fx['observed_at'])
        return SpendLedger(d / 'budget', fx).status()
    if c == 'gemini-models':
        from pubharness.gemini_b2 import list_models
        return list_models(http_for(args,'gemini'))
    if c == 'gemini-config-check':
        from pubharness.gemini_b2 import role_pin
        return {'role_pin':role_pin(read_json(args.config)),'provider_calls':0,'production_enabled':False}
    if c == 'gemini-fixture':
        from pubharness.development_v03 import prepare
        from pubharness.drafting import context_from_inputs, model_context
        f=d/'gemini-fixture'
        if f.exists():
            raise Hold('Use a new fixture directory; never overwrite a previous qualification')
        m,g,request,support,payloads=prepare(f)
        context=context_from_inputs(m,f/'inputs',support)
        write_json(f/'B2-fixture.json',{'kind':'B2_TRANSPORT_FIXTURE_NOT_GRANT_RATIFICATION','manifest_sha256':digest(m),
            'authority':'Will personally runs one fixture qualification under B2; existing DRILL grant remains mock only'},exclusive=True)
        return {'fixture':str(f),'manifest_sha256':digest(m),'provider_calls':0,'model':'PENDING',
            'purpose':'one initial plus at most one failed-check-linked repair; no publishing or governing authorship'}
    if c == 'formation':
        from pubharness.models_b import MistralFormation, formation_history
        from pubharness.adapters import formation_review_v03
        from pubharness.ledger import SpendLedger
        legacy,current=formation_history(d/'formation')
        prior=legacy+current
        if prior and not args.retry_incomplete:
            raise Hold('Incomplete formation retry requires explicit --retry-incomplete')
        adapter = MistralFormation(http_for(args, 'mistral'), read_json(args.config), SpendLedger(d / 'budget'), d / 'formation')
        return formation_review_v03(adapter, read_json(args.request), read_json(args.grant), args.snapshot_sha256,
                                    operator_retry=args.retry_incomplete, prior_incomplete=len(prior))
    if c.startswith('qwen-'):
        from pubharness.models_b import OllamaAnnotation
        a = OllamaAnnotation(http_for(args, 'ollama'), read_json(args.config))
        return a.inspect() if c == 'qwen-inspect' else a.annotate(d / 'scoring', args.id, read_json(args.packet))
    if c in ('gemini-draft','gemini-import'):
        return gemini_command(args,d)
    if c == 'inbox-test':
        from pubharness.inbox_b import SMTPInbox
        from pubharness.transport_b import simple_id
        a = SMTPInbox(d / 'inbox', args.config, operator=args.operator, allow_live=args.allow_live)
        alert = {'message_kinds': ['INFO'], 'decision': 'None: private qualification only', 'reply_by': 'No deadline',
                 'options': ['Will confirms human receipt separately'], 'incident': {'incident_id': simple_id(args.id)},
                 'observed_at': 'Qualification test', 'published_or_sent': [], 'withheld_or_unknown': [],
                 'failed_condition': [], 'recovery_attempted': [], 'evidence_refs': []}
        return a.deliver(alert, now())
    if c == 'notice-flush':
        from pubharness.inbox_b import SMTPInbox
        from pubharness.notices import NoticeQueue
        queue = writable(args.queue)
        if not queue.is_relative_to(d):
            raise Hold('Qualification notice queue must stay inside this workspace')
        channel = SMTPInbox(d / 'inbox', args.config, operator=args.operator, allow_live=args.allow_live)
        return {'checks': NoticeQueue(queue, channel).flush(now())}
    if c == 'bibliography':
        from pubharness.bibliography_b import import_bibliography
        return import_bibliography(Path(args.source), Path(args.note), args.output, args.provenance_output, args.source_description)
    if c == 'pilot-build':
        from pubharness.pilot_b import build
        return build(d / 'pilot', args.run0_closure)
    raise Hold('Unknown command')


def main():
    args = parser().parse_args()
    try:
        result = run(args)
        print(json.dumps(receipt(writable(args.directory), args.command, result), indent=2))
        return 0
    except Exception as error:
        # Do not echo third-party exceptions: they can contain headers/URLs/keys.
        message = str(error) if isinstance(error, Hold) else 'Qualification held; ' + type(error).__name__ + '; inspect private inputs'
        value = {'status': 'hold', 'reason': message, 'production_enabled': False}
        try:
            directory = writable(args.directory)
            if directory.is_relative_to((ROOT / 'work').resolve()):
                value = receipt(directory, args.command, value)
        except Exception:
            pass
        print(json.dumps(value))
        return 2


if __name__ == '__main__':
    sys.exit(main())
