"""Read-only Run 0-sized practice assembly; human timings/results stay blank."""
import csv
import re
import shutil
from .core import ROOT, Hold, digest, file_hash, read_json, stamp, writable, write_json
from .profiles import body
from .exemplars import filter_exemplars


def build(directory, closure=None, *, research_profile_id='RGR-PUB-001/research/G/1'):
    directory = writable(directory)
    if directory.exists():
        raise Hold('Practice bundle must use a new directory')
    directory.mkdir(parents=True)
    study, site = ROOT.parent, ROOT.parent.parent / 'emberwall-site'
    sources = [site / 'notes/assuring-the-reading/index.qmd', site / 'notes/which-saturday/index.qmd',
               site / 'reading.qmd', site / 'records.qmd', study / 'exemplars/email-run0-2026-12-04.md',
               study / 'exemplars/zenodo-assuring-the-reading.md', study / 'exemplars/zenodo-two-ways-to-book-the-wrong-room.md']
    # Use retained Phase A artifacts; never render in or modify the site clone.
    artifacts = [ROOT / 'work/quarto-qualification/retained-artifacts/assuring-the-reading/assuring-the-reading.pdf',
                 ROOT / 'work/quarto-qualification/retained-artifacts/which-saturday/two-ways-to-book-the-wrong-room.pdf']
    inventory = []
    for i, source in enumerate(sources + artifacts):
        target = directory / 'sources' / (str(i) + '-' + source.name)
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, target)
        inventory.append({'original': str(source), 'copy': str(target), 'sha256': file_hash(source)})
    elements = [{'element_id': 'PRACTICE:email', 'type': 'email', 'source_index': 4, 'candidate': body(sources[4].read_text(encoding='utf-8'))}]
    records_text = sources[3].read_text(encoding='utf-8')
    reading_text = sources[2].read_text(encoding='utf-8')
    for note, index in [('assuring-the-reading', 0), ('which-saturday', 1)]:
        note_text = sources[index].read_text(encoding='utf-8')
        record = [line for line in records_text.splitlines() if line.startswith('|') and '/notes/' + note + '/' in line][-1]
        version = re.search(r'^version: "([^"]+)"', note_text, re.M).group(1)
        history = next((line for line in note_text.splitlines() if line.startswith('| ' + version + ' |')), None)
        if history is None:
            history = '| 0.1 | 4 December 2026 | Initial version. | 10.5281/zenodo.24753350 |'
        anchor = 'bansal' if index == 0 else 'vasconcelos'
        reading = next(line for line in reading_text.splitlines() if '{#' + anchor + '}' in line)
        classification = {'leaf': 'R1_INITIAL' if index == 0 else 'R2_ADDENDUM',
                          'content_treatment': 'initial_note' if index == 0 else 'dated_addendum',
                          'deposit_action': 'new_record' if index == 0 else 'new_version', 'version': version,
                          'provenance': 'Codex constructed practice proposal; Will audits against source, not a reference score'}
        candidates = {'records_row': record, 'version_history': history, 'classification': classification,
                      'zenodo': body(sources[5 + index].read_text(encoding='utf-8')), 'reading_entry': reading}
        for kind in ('records_row', 'version_history', 'classification', 'zenodo', 'reading_entry'):
            elements.append({'element_id': 'PRACTICE:' + note + ':' + kind, 'type': kind,
                             'candidate': candidates[kind], 'initial_text': candidates[kind], 'handoff_text': candidates[kind],
                             'note_source_index': index, 'source_index': 5 + index if kind == 'zenodo' else index,
                             'status': 'human practice; not an evaluation draft'})
    # Every ID has blank human judgment and coverage; do not pre-score examples.
    write_json(directory / 'practice-elements.json', {'kind': 'PRACTICE_NOT_FIELD_EVIDENCE', 'elements': elements}, exclusive=True)
    annotation_elements = [{'element_id':e['element_id'],'initial_text':e['candidate'],'handoff_text':e['candidate'],
                            'approved_text':None,'unlabeled_review_diff':'unknown','later_observations':[]} for e in elements]
    source_evidence = {}
    for i in (0,1):
        text=sources[i].read_text(encoding='utf-8')
        source_evidence['note-'+str(i)]={'text':text,'role':'note','sha256':digest(text.encode())}
    candidates = [{'text':p.read_text(encoding='utf-8'),'sha256':file_hash(p),'path':str(p)} for p in sources[4:]]
    voices, exclusions = filter_exemplars(candidates, ['assuring-the-reading', 'Assuring the Reading',
        'which-saturday', 'Two Ways to Book the Wrong Room'])
    packet={'kind':'DRILL','source_evidence':source_evidence,
            'voice_exemplars':voices,
            'rubric':'RGR-PUB/v03-rubric/1-Codex','elements':annotation_elements,
            'masking':'Practice constructions; no human judgments or outcome labels; actual bibliography evidence still required'}
    write_json(directory/'annotation-packet.json',packet,exclusive=True)
    rows = [{'element_id': e['element_id'], 'required': True, 'initial_material_correction': 'unknown',
             'category': 'unscored', 'material': 'unknown', 'source_spans': [], 'minutes': None} for e in elements]
    write_json(directory / 'scoring-template.json', {'principal': 'Will', 'research_minutes': None,
        'incidents': {}, 'elements': rows, 'coverage': 'not_started', 'closed_at': None}, exclusive=True)
    with (directory / 'timing-sheet.csv').open('x', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(['interval_id', 'scope', 'work', 'allocation_minutes_all_three', 'started_at', 'ended_at', 'active_minutes', 'coverage_or_reason'])
        from .research_time_g import ALLOCATIONS, profile as research_profile
        if research_profile_id is None:
            research_limits = {'profile':'legacy-120','research_cap_minutes':120}
            allocations = dict(ALLOCATIONS, source_draft_audit=24)
        else:
            research_limits = research_profile()
            if research_profile_id != research_limits['profile']:
                raise Hold('Unknown research planning profile')
            allocations = ALLOCATIONS
        for work, allocation in allocations.items():
            writer.writerow([work, 'research', work, allocation, '', '', '', ''])
        from .review_time_d import D_PROFILE, D_SHA256, profile
        review_limits = profile(D_PROFILE, D_SHA256)
        for work, cap in [('draft_review_edit_category_override',review_limits['ceilings']['draft']), ('nondraft_review_operation_repair',60)]:
            writer.writerow([work, 'core', work, cap, '', '', '', ''])
    closed = False
    if closure:
        value = read_json(closure)
        closed = value.get('principal') == 'Will' and value.get('run0_closed') is True and bool(value.get('evidence_refs'))
        if not closed:
            raise Hold('Run 0 closure requires Will and actual evidence references')
    result = {'kind': 'PRACTICE_NOT_FIELD_EVIDENCE', 'assembled_at': stamp(), 'required_elements': len(elements),
              'sources': inventory, 'run0_closed': closed, 'timed_pilot_allowed': closed,
              'closure_sha256': file_hash(closure) if closure else None,
              'instructions': 'PILOT.md; no timing or publication outcome inferred from assembly',
              'voice_exemplar_exclusions': exclusions,
              'f4_planning_profile': review_limits, 'research_planning_profile': research_limits}
    write_json(directory / 'inventory.json', result, exclusive=True)
    return result
