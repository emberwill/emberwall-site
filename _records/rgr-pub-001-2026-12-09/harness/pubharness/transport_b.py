"""Operator-only qualification transports. Production release remains disabled.

No calls occur on import. Authorization, URLs and persisted intents are positive
allowlists; raw HTTP responses/errors/headers and credentials never enter receipts.
"""
import json
import os
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from .adapters import Ambiguous
from .core import Hold, append, canonical, digest, lock, read_json, rows, stamp, writable, write_json

ALL_SUBSCRIBERS_FILTERS = {'filters': [], 'groups': [], 'predicate': 'and'}
BUTTONDOWN_PLAINTEXT_MARKER = '<!-- buttondown-editor-mode: plaintext -->'
GEMINI_EXECUTOR_TIMEOUT_SECONDS = 600
QWEN_GENERATION_TIMEOUT_SECONDS = 1800


def _qwen_response_bytes(response, packet):
    """Read the non-streaming reply; preserve received chunks only for typed local Qwen.

    This is client-side capture, not an Ollama streaming request. The existing
    response ceiling and timeout remain unchanged. No headers are captured.
    """
    limit = 32 * 1024 * 1024
    buf = bytearray()
    complete = False
    try:
        read1 = getattr(response, 'read1', None)
        if callable(read1):
            while True:
                chunk = read1(min(65536, limit + 1 - len(buf)))
                if not chunk:
                    complete = True
                    break
                buf.extend(chunk)
                if len(buf) > limit:
                    raise Hold('Response exceeds qualification limit')
        else:
            # Adapter/test responses without read1 retain the original single-read behavior.
            buf.extend(response.read(limit + 1))
            if len(buf) > limit:
                raise Hold('Response exceeds qualification limit')
            complete = True
        return bytes(buf)
    except Exception as error:
        partial = getattr(error, 'partial', None)
        if isinstance(partial, bytes):
            buf.extend(partial)
        raise
    finally:
        packet.capture_received(buf[:limit], complete=complete)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def credential_status():
    names = ('ZENODO_SANDBOX_TOKEN', 'ZENODO_TOKEN', 'BUTTONDOWN_API_KEY',
             'GIT_PUSH_TOKEN', 'MISTRAL_API_KEY', 'GEMINI_API_KEY', 'RGR_SMTP_PASSWORD')
    return {name: 'set' if name in os.environ else 'missing' for name in names}


class HTTP:
    """Explicit host and method boundary; no redirects, proxies or implicit retry.

    Will's process consumes a named key only to construct the auth header. It
    never persists, prints or hashes it. Codex must not invoke this transport.
    """
    def __init__(self, base, *, operator=None, allow_live=False, key=None, scheme='Bearer', headers=None):
        if operator != 'Will' or not allow_live:
            raise Hold('Will must launch with --operator Will --allow-live')
        u = urllib.parse.urlsplit(base)
        allowed = ('sandbox.zenodo.org', 'zenodo.org', 'api.buttondown.com', 'api.mistral.ai', 'generativelanguage.googleapis.com')
        if u.username or u.password or u.query or u.fragment or u.path not in ('', '/'):
            raise Hold('Base URL must be an origin only')
        if not ((u.scheme == 'https' and u.hostname in allowed and u.port in (None, 443)) or
                (u.scheme == 'http' and u.hostname == '127.0.0.1' and u.port)):
            raise Hold('Unapproved transport origin')
        self.base, self.key, self.scheme = base.rstrip('/'), key, scheme
        if u.hostname == 'generativelanguage.googleapis.com' and (key != 'GEMINI_API_KEY' or headers):
            raise Hold('Gemini uses only the dedicated named key and fixed header authentication')
        self.headers = headers or {}
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, method, path, data=None, *, binary=False, anonymous=False):
        from .qwen_b import QwenPacketRequest
        host = urllib.parse.urlsplit(self.base).hostname
        if not path.startswith('/') or path.startswith('//') or ('?' in path and host != 'generativelanguage.googleapis.com') or '#' in path or '..' in path:
            raise Hold('Only fixed relative API paths are accepted')
        if host == 'generativelanguage.googleapis.com':
            parsed = urllib.parse.urlsplit(path)
            query = urllib.parse.parse_qs(parsed.query, strict_parsing=True, keep_blank_values=True)
            if method == 'GET' and parsed.path == '/v1beta/models':
                if set(query) - {'pageSize','pageToken'} or any(len(v) != 1 for v in query.values()):
                    raise Hold('Only model-list pagination query fields are allowed; no URL keys')
            elif method == 'POST' and re.fullmatch(r'/v1beta/models/gemini-[a-z0-9-]+:generateContent', path):
                from .gemini_b2 import assert_request_body
                assert_request_body(data)
            else:
                raise Hold('Gemini permits only models.list and text-only generateContent')
        if host == 'zenodo.org' and method != 'GET':
            raise Hold('Production Zenodo is read-only throughout Phase B')
        if host == 'api.buttondown.com' and (method not in ('GET', 'POST') or
                (method == 'POST' and (path != '/v1/emails' or not isinstance(data, dict) or
                 data.get('status') != 'draft' or data.get('archival_mode') != 'disabled' or
                 data.get('filters') != ALL_SUBSCRIBERS_FILTERS or
                 set(data) != {'subject', 'body', 'slug', 'status', 'archival_mode', 'filters'}))):
            raise Hold('Buttondown qualification permits hidden drafts only')
        if host == 'api.mistral.ai' and (method, path) not in (('GET', '/v1/models'), ('POST', '/v1/chat/completions')):
            raise Hold('Unapproved model method')
        headers = {'Accept': 'application/json', **self.headers}
        if self.key and not anonymous:
            if self.key not in os.environ:
                raise Hold('Required named credential is missing')
            if host == 'generativelanguage.googleapis.com':
                headers['x-goog-api-key'] = os.environ[self.key]
            else:
                headers['Authorization'] = self.scheme + ' ' + os.environ[self.key]
        body = data if binary else canonical(data) if data is not None else None
        if body is not None:
            headers['Content-Type'] = 'application/octet-stream' if binary else 'application/json'
        req = urllib.request.Request(self.base + path, data=body, headers=headers, method=method)
        timeout = GEMINI_EXECUTOR_TIMEOUT_SECONDS if (host == 'generativelanguage.googleapis.com' and
            method == 'POST' and re.fullmatch(r'/v1beta/models/gemini-[a-z0-9-]+:generateContent', path)) else 120
        qwen_packet = isinstance(data, QwenPacketRequest)
        if qwen_packet:
            data.assert_bound()
            if host != '127.0.0.1' or method != 'POST' or path != '/api/chat' or binary:
                raise Hold('Qualified Qwen packet requires the existing local chat route')
            timeout = QWEN_GENERATION_TIMEOUT_SECONDS
            data.response_capture = None
        try:
            with self.opener.open(req, timeout=timeout) as response:
                raw = _qwen_response_bytes(response, data) if qwen_packet else response.read(32 * 1024 * 1024 + 1)
                if len(raw) > 32 * 1024 * 1024:
                    raise Hold('Response exceeds qualification limit')
                if binary and method == 'GET':
                    return raw
                if qwen_packet:
                    from .annotation_f import strict_json
                    return strict_json(raw) if raw else {}
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as error:
            code = error.code
            if qwen_packet:
                try:
                    _qwen_response_bytes(error, data)
                except Exception:
                    pass  # Any received partial bytes remain attached; never print the error body.
            error.close()
            if code >= 500 or code in (408, 429):
                raise Ambiguous('HTTP response uncertain; reconcile before any retry') from None
            raise Hold('HTTP request held; status ' + str(code)) from None
        except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError, OSError):
            raise Ambiguous('Transport uncertain; reconcile same identity') from None
        except (ValueError, UnicodeError):
            raise Ambiguous('Malformed provider acknowledgement; reconcile') from None


def simple_id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', value):
        raise Hold('Simple stable qualification ID required')
    return value


class Intent:
    """One durable submit. An interrupted create is never automatically repeated.

    Retrying a GET is harmless. Mutation uncertainty must first reconcile to the
    exact stable identity and exact payload; absent/partial results remain held.
    """
    def __init__(self, directory, identifier, payload):
        self.directory = writable(directory)
        self.identifier = simple_id(identifier)
        self.path = self.directory / (self.identifier + '.jsonl')
        self.payload_hash = digest(payload)

    def run(self, submit, reconcile):
        with lock(self.directory / (self.identifier + '-lock')):
            prior = rows(self.path)
            if any(r['payload_sha256'] != self.payload_hash for r in prior):
                raise Hold('Stable action ID reused with changed payload')
            if prior:
                result = reconcile(prior)
                append(self.path, {'phase': 'reconciled', 'at': stamp(), 'payload_sha256': self.payload_hash,
                                   'observation': result})
                return result
            append(self.path, {'phase': 'intent', 'at': stamp(), 'payload_sha256': self.payload_hash})
            result = submit()
            append(self.path, {'phase': 'acknowledged', 'at': stamp(), 'payload_sha256': self.payload_hash,
                               'observation': result})
            return result


def zenodo_evidence(raw):
    if not isinstance(raw, dict) or not raw.get('id') or not isinstance(raw.get('metadata'), dict):
        raise Hold('Incomplete Zenodo shape')
    m = raw['metadata']
    return {'provider': 'Zenodo', 'id': str(raw['id']), 'state':
            'published' if raw.get('submitted') is True and raw.get('state') == 'done' else
            'draft' if raw.get('submitted') is False and raw.get('state') in ('unsubmitted', 'inprogress') else 'unknown',
            'doi': m.get('doi') or m.get('prereserve_doi', {}).get('doi'),
            'concept_doi': raw.get('conceptdoi'), 'title': m.get('title'), 'description': m.get('description'),
            'metadata': {k:m[k] for k in ('title','description','creators','publication_date','upload_type','publication_type',
                        'license','access_right','version','related_identifiers') if k in m},
            'version': m.get('version'), 'files': [{'name': f.get('filename') or f.get('key'),
                'size': f.get('filesize', f.get('size')), 'checksum': f.get('checksum')}
                for f in raw.get('files', [])], 'observed_at': stamp()}


def metadata_matches(raw, expected):
    actual = raw.get('metadata', {})
    for k, v in expected.items():
        if k == 'prereserve_doi' and v is True:
            if not actual.get('doi') and (not isinstance(actual.get(k), dict) or not actual[k].get('doi')):
                return False
        elif k == 'creators':
            returned = actual.get(k)
            if not isinstance(v, list) or not isinstance(returned, list) or len(returned) != len(v):
                return False
            for requested, observed in zip(v, returned):
                if not isinstance(requested, dict) or not isinstance(observed, dict):
                    return False
                if any(key not in observed or observed[key] != value for key, value in requested.items()):
                    return False
                if any(value is not None for key, value in observed.items() if key not in requested):
                    return False
        elif actual.get(k) != v:
            return False
    return True


class Zenodo:
    def __init__(self, http):
        self.http = http

    def get(self, identifier):
        return self.http.request('GET', '/api/deposit/depositions/' + simple_id(str(identifier)))

    def draft(self, directory, identifier, metadata):
        # Qualification-only content; never edit any existing Run 0 draft.
        title = 'RGR-QUAL-' + simple_id(identifier)
        if metadata.get('title') != title:
            raise Hold('Sandbox title must match the fresh qualification identity')
        if self.http.base != 'https://sandbox.zenodo.org':
            raise Hold('Draft creation is sandbox-only')
        payload = {'metadata': metadata}
        def verify(raw):
            if raw.get('submitted') is not False or not metadata_matches(raw, metadata):
                raise Hold('Sandbox draft differs from requested metadata')
            return zenodo_evidence(raw)
        def reconcile(prior):
            ack = next((r['observation'] for r in prior if r.get('observation', {}).get('id')), None)
            if not ack:
                # No query/search assumption or create retry on an unknown ID.
                raise Hold('C21: unknown create ID; Will locates draft and records adoption; no retry')
            return verify(self.get(ack['id']))
        intent = Intent(directory, identifier, payload)
        def submit():
            raw = self.http.request('POST', '/api/deposit/depositions', payload)
            if isinstance(raw, dict) and raw.get('id'):
                # Persist the observed identity while Intent's lock is held, before
                # verification can hold or the process can lose a successful POST.
                observation = {'provider': 'Zenodo', 'id': str(raw['id']),
                               'state': 'unknown', 'observed_at': stamp()}
                try:
                    observation = zenodo_evidence(raw)
                except (Hold, AttributeError, TypeError):
                    # Even an incomplete evidence shape must retain the known ID.
                    pass
                append(intent.path, {'phase': 'acknowledged-unverified', 'at': stamp(),
                                     'payload_sha256': intent.payload_hash, 'verified': False,
                                     'observation': observation})
            return verify(raw)
        return intent.run(submit, reconcile)

    def upload(self, identifier, filename, data):
        if self.http.base != 'https://sandbox.zenodo.org':
            raise Hold('Uploads are sandbox-only')
        raw = self.get(identifier)
        if raw.get('submitted') is not False or raw.get('state') != 'unsubmitted':
            raise Hold('Only an unpublished sandbox draft can receive a file')
        bucket = raw.get('links', {}).get('bucket', '')
        u = urllib.parse.urlsplit(bucket)
        if (u.scheme, u.netloc) != ('https', 'sandbox.zenodo.org') or not re.fullmatch(r'/api/files/[A-Za-z0-9-]+', u.path):
            raise Hold('Unexpected sandbox bucket origin/path')
        if not re.fullmatch(r'[A-Za-z0-9_-]+\.pdf', filename):
            raise Hold('Only a simple test PDF filename is permitted')
        self.http.request('PUT', u.path + '/' + filename, data, binary=True)
        return {'id': str(identifier), 'file': filename, 'uploaded_sha256': digest(data), 'state': 'upload_acknowledged'}

    def publish(self, identifier):
        if self.http.base != 'https://sandbox.zenodo.org':
            raise Hold('Only sandbox publication is implemented')
        before = zenodo_evidence(self.get(identifier))
        if before['state'] == 'published':
            return before
        if before['state'] != 'draft':
            raise Hold('C21 unknown Zenodo state')
        self.http.request('POST', '/api/deposit/depositions/' + simple_id(str(identifier)) + '/actions/publish')
        return zenodo_evidence(self.get(identifier))


def buttondown_body_matches(observed, expected):
    return (isinstance(observed, str) and isinstance(expected, str) and
            observed in (expected, BUTTONDOWN_PLAINTEXT_MARKER + expected))


def buttondown_matches(raw, expected):
    return isinstance(raw, dict) and all(
        buttondown_body_matches(raw.get(key), value) if key == 'body' else raw.get(key) == value
        for key, value in expected.items())


def buttondown_evidence(raw):
    if not isinstance(raw, dict) or not raw.get('id'):
        raise Hold('Incomplete Buttondown shape')
    archive = {'enabled': 'public', 'disabled': 'hidden', 'enabled_for_subscribers': 'gated'}.get(raw.get('archival_mode'), 'unknown')
    return {'provider': 'Buttondown', 'id': str(raw['id']), 'state': raw.get('status', 'unknown'),
            'subject': raw.get('subject'), 'body_sha256': digest(raw['body'].encode()) if isinstance(raw.get('body'), str) else None,
            'body_marker': 'plaintext-editor-mode' if isinstance(raw.get('body'), str) and
                raw['body'].startswith(BUTTONDOWN_PLAINTEXT_MARKER) else None,
            'slug': raw.get('slug'), 'audience': 'all_subscribers' if raw.get('filters') == ALL_SUBSCRIBERS_FILTERS else 'unknown',
            'archive': archive, 'archive_http': 'unqualified', 'observed_at': stamp()}


class Buttondown:
    def __init__(self, http):
        self.http = http

    def draft(self, directory, identifier, subject, body):
        slug = 'rgr-qual-' + simple_id(identifier)
        payload = {'subject': subject, 'body': body, 'slug': slug,
                   'status': 'draft', 'archival_mode': 'disabled', 'filters': ALL_SUBSCRIBERS_FILTERS}
        def verify(raw):
            if not buttondown_matches(raw, payload):
                raise Hold('Draft body, audience or archive did not round-trip exactly')
            return buttondown_evidence(raw)
        def reconcile(prior):
            ack = next((r['observation'] for r in prior if r.get('observation', {}).get('id')), None)
            if not ack:
                raise Hold('C21: unknown create ID; inspect draft list manually, never recreate')
            return verify(self.http.request('GET', '/v1/emails/' + simple_id(ack['id'])))
        intent = Intent(directory, identifier, payload)
        def submit():
            raw = self.http.request('POST', '/v1/emails', payload)
            if isinstance(raw, dict) and raw.get('id'):
                observation = {'provider': 'Buttondown', 'id': str(raw['id']),
                               'state': 'unknown', 'body_marker': None, 'observed_at': stamp()}
                try:
                    observation = buttondown_evidence(raw)
                except (Hold, AttributeError, TypeError):
                    pass
                # Intent holds the lock; append fsyncs the ID before verification.
                append(intent.path, {'phase': 'acknowledged-unverified', 'at': stamp(),
                                     'payload_sha256': intent.payload_hash, 'verified': False,
                                     'observation': observation})
            return verify(raw)
        return intent.run(submit, reconcile)

    def send(self, *args, **kwargs):
        raise Hold('Buttondown send/public archive qualification is a controlled surface: stop for Will')


def adopt(directory, identifier, provider_id, observation):
    """Will supplies the ID he located after an uncertain creation; never retries.

    Caller has already GET-verified exact payload and qualification marker.
    """
    path = writable(directory) / (simple_id(identifier) + '.jsonl')
    with lock(writable(directory) / (identifier + '-lock')):
        prior = rows(path)
        if not prior or observation.get('id') != str(provider_id):
            raise Hold('Adoption requires a prior intent and exact observed identity')
        append(path, {'phase': 'operator-adopted', 'at': stamp(), 'payload_sha256': prior[0]['payload_sha256'],
                      'observation': observation, 'principal': 'Will'})
