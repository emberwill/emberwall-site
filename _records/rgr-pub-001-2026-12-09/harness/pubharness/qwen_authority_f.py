"""One-use prospective authority for a new annotation after an earlier attempt."""
from .core import ROOT, Hold, digest, file_hash, instant, read_json, rows, stamp, writable, write_json
from .annotation_f import public_contract, PILOT_PACKET_SHA256
from .diagnostics_f import closure_identity, paths

AMENDMENT = ROOT.parent / 'protocol/PROTOCOL-AMENDMENT-F-2026-12-07.md'
AMENDMENT_SHA256 = '0ea83759b9edf109f5b81249a8457151a45ab0e19cee9f911b58e5ed1ca4fce8'


def predecessors(directory, identifier, packet_sha256):
    directory = writable(directory)
    result = {}
    known = set()
    for p in sorted((directory / 'qwen-metrics').glob('*')):
        if not p.is_dir() or p.name == identifier:
            continue
        identity = p / 'intent.json'
        if not identity.is_file():
            identity = p / 'preflight.json'
        if not identity.is_file():
            continue
        known.add(p.name)
        if read_json(identity).get('packet_sha256') != packet_sha256:
            continue
        files = list(p.glob('*.json'))
        files += [directory / 'annotation-intents' / (p.name + '.jsonl')]
        files += [directory / 'sealed/annotator' / (p.name + tail + '.json')
                  for tail in ('', '--diagnostic')]
        files += [directory / 'qwen-rulings' / (p.name + tail + '.json') for tail in ('', '-used')]
        for f in files:
            if f.is_file():
                result[f.relative_to(directory).as_posix()] = file_hash(f)
    # A journal whose packet identity is unavailable must not silently permit a fresh ID.
    for p in sorted((directory / 'annotation-intents').glob('*.jsonl')):
        if p.stem != identifier and p.stem not in known:
            result[p.relative_to(directory).as_posix()] = file_hash(p)
    if result:
        # Legacy qualification receipts did not carry attempt IDs. Bind every
        # annotation receipt in this store's parent rather than guess a mapping.
        for p in sorted((directory.parent / 'receipts').glob('qwen-annotate-*.json')):
            result['../receipts/' + p.name] = file_hash(p)
    return result


def require_one_use(directory, identifier, request):
    """Called inside durable submit intent, after pin inspection, before generation."""
    directory = writable(directory)
    if not AMENDMENT.is_file() or file_hash(AMENDMENT) != AMENDMENT_SHA256:
        raise Hold('Exact adopted F amendment required')
    if (request.packet_sha256 == PILOT_PACKET_SHA256 and directory !=
            ROOT / 'work/will-scoring-pilot-20261207-s01/scoring'):
        raise Hold('This pilot packet must retain its original attempt store and predecessors')
    prior = predecessors(directory, identifier, request.packet_sha256)
    if not prior:
        return None
    ruling_path = directory / 'qwen-rulings' / (identifier + '.json')
    used_path = directory / 'qwen-rulings' / (identifier + '-used.json')
    if not ruling_path.is_file() or used_path.exists():
        raise Hold('A new annotation after an earlier attempt requires an unused explicit F one-use ruling')
    closure = closure_identity(directory, request.packet_sha256, request.contract['element_ids'])
    ruling = read_json(ruling_path)
    expected = {'kind': 'F_SINGLE_ANNOTATION_ATTEMPT', 'principal': 'Will', 'identifier': identifier,
                'amendment_sha256': AMENDMENT_SHA256, 'predecessors': prior, 'closure': closure,
                'packet_sha256': request.packet_sha256, 'request_sha256': request.request_sha256,
                'messages_sha256': request.messages_sha256, 'schema_sha256': request.contract['schema_sha256'],
                'config_sha256': request.config_sha256, 'pins_sha256': digest(request.pins),
                'budget_sha256': digest({'contract': public_contract(request.contract), 'admission': request.admission})}
    if (not isinstance(ruling, dict) or any(ruling.get(k) != v for k, v in expected.items())
            or type(ruling.get('authorized_attempts')) is not int or ruling['authorized_attempts'] != 1
            or not isinstance(ruling.get('ruling_words'), str) or not ruling['ruling_words'].strip()):
        raise Hold('F one-use ruling does not bind exact predecessors/closure/packet/pins/settings/request')
    try:
        observed = instant(ruling['observed_at'])
        closure_at = instant(read_json(directory / 'scoring-closure.json')['closed_at'])
        if not closure_at <= observed <= instant(stamp()):
            raise ValueError()
        for path in prior:
            if path.endswith('/intent.json'):
                if observed <= instant(read_json(directory / path)['started_at']):
                    raise ValueError()
    except (KeyError, ValueError, TypeError):
        raise Hold('Prospective F ruling timestamp required after closure and predecessors') from None
    # Both exclusive records precede model submission. An interruption consumes the ruling.
    write_json(used_path, {'kind': 'F_RULING_CONSUMED_BEFORE_SUBMISSION', 'at': stamp(),
                          'ruling_sha256': file_hash(ruling_path), **expected}, exclusive=True)
    write_json(paths(directory, identifier) / 'closure-binding.json', closure, exclusive=True)
    return {'ruling_sha256': file_hash(ruling_path), 'used_sha256': file_hash(used_path)}
