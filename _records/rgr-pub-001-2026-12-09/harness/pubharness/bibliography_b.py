"""Strict CSL-JSON metadata-only import; no abstract/full-text projection."""
import re
from .core import Hold, digest, file_hash, read_json, stamp, write_json

ALLOWED = {'id', 'type', 'title', 'author', 'issued', 'container-title', 'publisher', 'DOI', 'URL',
           'volume', 'issue', 'page', 'ISBN', 'ISSN', 'language', 'edition', 'citation-key'}


def import_bibliography(source, note, output, provenance_output, source_description):
    from pathlib import Path
    if Path(output).exists() or Path(provenance_output).exists():
        raise Hold('Metadata/provenance outputs must both be new')
    records = read_json(source)
    if not isinstance(records, list) or not source_description.strip():
        raise Hold('CSL-JSON array and source/export provenance description required')
    note_text = note.read_text(encoding='utf-8-sig')
    result, provenance = {}, []
    for item in records:
        if not isinstance(item, dict) or set(item) - ALLOWED:
            raise Hold('Metadata-only export required: remove abstracts, notes, attachments and full text')
        sid = item.get('id')
        if not isinstance(sid, str) or not re.fullmatch(r'[A-Za-z0-9_:-]+', sid) or sid in result:
            raise Hold('Unique citation IDs required')
        doi, url = item.get('DOI', ''), item.get('URL', '')
        if not (re.search(r'@' + re.escape(sid) + r'(?![A-Za-z0-9_:-])', note_text) or
                '#' + sid in note_text or (doi and doi in note_text) or (url and url in note_text)):
            raise Hold('Bibliography contains an uncited source')
        authors = item.get('author', [])
        if not isinstance(item.get('issued'), dict) or set(item['issued']) != {'date-parts'}:
            raise Hold('Issued metadata must contain date-parts only; no hidden prose')
        if any(not isinstance(a, dict) or set(a) - {'given', 'family', 'literal', 'suffix', 'dropping-particle', 'non-dropping-particle'} for a in authors):
            raise Hold('Structured author metadata only')
        try:
            year = item['issued']['date-parts'][0][0]
        except (KeyError, IndexError, TypeError):
            raise Hold('Explicit issued year required') from None
        if not isinstance(year, int) or not 1000 <= year <= 2100 or not item.get('title') or not authors:
            raise Hold('Title, author and year metadata required')
        record_provenance = {'source_file_sha256': file_hash(source), 'source_description': source_description,
                             'citation_id': sid, 'source_record_sha256': digest(item), 'imported_at': stamp()}
        facts = {'title': item['title'], 'authors': '; '.join(a.get('literal') or ' '.join(filter(None, [a.get('given'), a.get('family')])) for a in authors),
                 'year': str(year), 'venue': item.get('container-title') or item.get('publisher', ''),
                 'doi': doi, 'url': url, 'provenance_sha256': digest(record_provenance)}
        if any(not isinstance(v, str) for v in facts.values()):
            raise Hold('Scalar metadata only')
        result[sid] = facts
        provenance.append(record_provenance)
    write_json(output, result, exclusive=True)
    write_json(provenance_output, {'kind': 'METADATA_ONLY_NOT_AUTHOR_APPROVAL', 'records': provenance,
                                'bibliographic_record_hashes': {k: digest(v) for k, v in result.items()}}, exclusive=True)
    return {'sources': len(result), 'bibliography_sha256': digest(result), 'author_approval_required': True}
