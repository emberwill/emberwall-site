"""Pinned agy invocation under Will-qualified Windows account confinement."""
import json
import re
import subprocess
from pathlib import Path
from .core import Hold, canonical, digest, file_hash, git, lock, read_json, stamp, writable, write_json
from .isolation import executor_environment
from .transport_b import Intent


class AgyExecutor:
    def __init__(self, directory, config, *, operator=None, allow_live=False, runner=None):
        raise Hold('B2 retired the local executor; use the text-only Gemini API')
        if operator != 'Will' or not allow_live:
            raise Hold('Only Will launches agy')
        self.directory, self.config = writable(directory), config
        self.runner = runner or subprocess.run
        required = {'executable', 'executable_sha256', 'version', 'model', 'effort', 'mode', 'account_sid',
                    'isolation_evidence', 'help_sha256', 'models_sha256', 'auth_home', 'backend_pin_status', 'effective_permission_mode'}
        if set(config) != required or config['version'] != '1.5.22' or config['effort'] != 'high':
            raise Hold('Exact agy 1.5.22 executable/settings pins required')
        if not re.fullmatch(r'gemini-4-neon(?:-high)?', config['model']) or config['mode'] != 'default':
            raise Hold('Explicit Neon High and ask-before-acting default mode required')
        if config['backend_pin_status'] != 'alias-unresolved':
            raise Hold('Do not misrepresent the provider model alias as immutable weights')
        for field in ('help_sha256', 'models_sha256'):
            if not re.fullmatch(r'[0-9a-f]{64}', config[field]):
                raise Hold('Will must hash observed local help/models evidence')
        exe = Path(config['executable'])
        if file_hash(exe) != config['executable_sha256']:
            raise Hold('agy executable drift')
        evidence = read_json(config['isolation_evidence'])
        if (evidence.get('principal') != 'Will' or evidence.get('boundary') != 'separate-windows-account' or
                evidence.get('account_sid') != config['account_sid'] or
                any(evidence.get(k) is not True for k in ('publisher_tree_denied', 'publisher_profile_denied',
                     'publisher_config_denied', 'no_publishing_credentials', 'executor_no_remote', 'oauth_separate'))):
            raise Hold('Separate account ACL/credential/OAuth qualification required')
        if git(self.directory, 'remote'):
            raise Hold('Executor must have no git remote')
        identity = self.runner(['whoami', '/user', '/fo', 'csv', '/nh'], capture_output=True, timeout=30)
        if identity.returncode or config['account_sid'] != identity.stdout.decode().split(',')[-1].strip().strip('"'):
            raise Hold('Run agy from the qualified executor Windows account')

    def call(self, identifier, context):
        raise Hold('B2 retired the local executor; no local invocation is permitted')
        c = self.config
        prompt = ('Draft only the supplied output_plan from these approved sources. Return JSON with elements '
                  '(each element_id, payload, trace_data). Trace facts and quotes to exact approved source spans. '
                  'Never change note/source/grant/protocol, publish, access credentials or create a git remote. '
                  'The approved JSON context follows on stdin.')
        prompt_bytes = prompt.encode() + b'\n' + canonical(context)
        env = executor_environment(self.directory)
        # OAuth belongs to the isolated account, not Will's publisher profile.
        home = Path(c['auth_home']).resolve()
        env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / 'AppData/Roaming'),
                   LOCALAPPDATA=str(home / 'AppData/Local'))
        args = [c['executable'], '--input-format', 'stream-json', '--model', c['model'], '--effort', c['effort'],
                '--mode', c['mode'], '--output-format', 'stream-json', '--print-timeout', '120s']
        stdin = canonical({'event':'user','message':{'content':prompt_bytes.decode()}}) + b'\n'
        def run():
            try:
                response = self.runner(args, cwd=str(self.directory), env=env, shell=False,
                                       input=stdin, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired:
                raise Hold('agy timed out; inspect child processes before restart; no automatic retry') from None
            if response.returncode:
                raise Hold('agy failed; raw diagnostics stay out of model/evidence logs')
            try:
                events = [json.loads(line) for line in response.stdout.splitlines() if line]
                init, = [e['init'] for e in events if e.get('event') == 'init']
                raw, = [e['result'] for e in events if e.get('event') == 'result']
                output = raw.get('structured_output') or json.loads(raw['response'])
            except (ValueError, KeyError, TypeError):
                raise Hold('agy returned malformed structured output') from None
            if raw.get('status') != 'SUCCESS' or not raw.get('conversation_id') or set(output) != {'elements'}:
                raise Hold('Incomplete agy handoff')
            if init.get('model') != c['model'] or init.get('permission_mode') != c['effective_permission_mode']:
                raise Hold('Effective agy model/permission mode differs from pin')
            if git(self.directory, 'remote'):
                raise Hold('Executor gained a remote; C06 import held')
            result = {'elements': output['elements'], 'provenance': {'model': c['model'], 'executor_family': 'Gemini',
                'settings': {'effort': c['effort'], 'mode': c['mode'], 'effective_permission_mode':init['permission_mode'], 'version': c['version']},
                'prompt_sha256': digest(prompt_bytes), 'input_evidence_sha256': digest(context),
                'generation_id': raw['conversation_id'], 'at': stamp(), 'usage': raw.get('usage', 'unknown'),
                'transport_attempts': [{'attempt': 1, 'status': 'returned', 'transport': 'agy'}],
                'backend_pin_status': c['backend_pin_status'], 'executable_sha256': c['executable_sha256']}}
            write_json(self.directory / 'handoffs' / (identifier + '.json'), result, exclusive=True)
            return {'handoff_sha256': digest(result), 'generation_id': raw['conversation_id']}
        def reconcile(prior):
            path = self.directory / 'handoffs' / (identifier + '.json')
            if not path.exists():
                raise Hold('Interrupted agy invocation; operator ruling required before any regeneration')
            result = read_json(path)
            if result['provenance']['input_evidence_sha256'] != digest(context):
                raise Hold('Handoff input identity changed')
            return {'handoff_sha256': digest(result), 'generation_id': result['provenance']['generation_id']}
        return Intent(self.directory / 'agy-intents', identifier, {'context': context, 'pins': c}).run(run, reconcile)


def defect_reference(receipt):
    """Bind the exact evidence/verdict without unstable re-evaluation timestamps."""
    return {'check_id':receipt['check_id'], 'receipt_sha256':digest({k:v for k,v in receipt.items()
            if k not in ('started_at','observed_at')})}


def import_handoff(manifest, context, store, handoff, *, repair=False, defect_refs=()):
    """One-way structured handoff; filesystem changes still use unchanged C06 guard."""
    from .drafting import check_store
    expected = {e['element_id'] for e in manifest['variables']['structured_site_update']['elements'] if e['required']}
    elements = handoff.get('elements', [])
    if len(elements) != len(expected) or {e.get('element_id') for e in elements} != expected:
        raise Hold('Handoff must cover every required fixed logical element exactly once')
    p = handoff['provenance']
    from .drafting import model_context
    expected_context = model_context(manifest, context, context['voice_exemplars'])
    if p.get('transport') == 'gemini-api-b2':
        from .gemini_b2 import safe_context
        expected_context = safe_context(expected_context)
    if p.get('input_evidence_sha256') != digest(expected_context):
        raise Hold('Executor handoff belongs to different approved inputs/structure')
    for e in elements:
        if set(e) != {'element_id', 'payload', 'trace_data'}:
            raise Hold('Unexpected executor output fields')
    # Precheck all state before importing any element (avoid partial repair batch).
    state = store.state()
    if any(x['event'] == 'review_started' for x in store.events()):
        raise Hold('Human review has begun; executor handoff is immutable')
    if any(len(state[e]['drafts']) >= 2 or bool(state[e]['drafts']) != repair for e in expected) or (repair and not defect_refs):
        raise Hold('One initial plus one defect-linked repair only')
    if repair:
        failures = [r for r in check_store(manifest, store, context) if r['status'] != 'pass']
        valid = {(r['check_id'], defect_reference(r)['receipt_sha256']) for r in failures}
        if any(not isinstance(ref, dict) or set(ref) != {'check_id','receipt_sha256'} or
               (ref['check_id'],ref['receipt_sha256']) not in valid for ref in defect_refs):
            raise Hold('Repair references must identify actual current failed/unknown check receipts')
    for e in elements:
        store.draft(e['element_id'], e['payload'], e['trace_data'], model=p['model'], settings=p['settings'],
                    prompt_sha256=p['prompt_sha256'], repair=repair, defect_refs=defect_refs, live_provenance=p)
    return check_store(manifest, store, context)
