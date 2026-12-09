"""Adopted G: one study-wide research roll-up, never an allowance per store."""
from decimal import Decimal
import math
from pathlib import Path
from .core import ROOT, Hold, digest, file_hash, instant, read_json, rows, stamp, write_json

PROFILE = 'RGR-PUB-001/research/G/1'
SHA256 = 'c31cb81e9c00d005bc5c5a17369e360ca33330484f3924f2bcab27f282017b9c'
ALLOCATIONS = {'occurrence_and_formation': 24, 'source_draft_audit': 150,
               'incident_notice': 48, 'adjudication': 16, 'closure': 8}
CAP = 246
IDENTITY = 'RGR-PUB-001/shared-research/G/1'
SHARED = ROOT / 'records/research/G'
ROLLUP = SHARED / 'study-rollup.json'


def profile():
    amendment = ROOT.parent / 'protocol/PROTOCOL-AMENDMENT-G-2026-12-07.md'
    if file_hash(amendment) != SHA256:
        raise Hold('G research profile requires the exact adopted amendment')
    return {'profile': PROFILE, 'amendment_sha256': SHA256, 'study_ledger_identity': IDENTITY,
            'allocations_minutes': dict(ALLOCATIONS), 'research_cap_minutes': CAP,
            'service_cap_minutes_separate': 240, 'combined_planning_minutes': 486,
            'one_note_planning_minutes': 25, 'two_note_planning_minutes': 40,
            'shared_rollup': str(ROLLUP), 'per_occurrence_cap': None,
            'other_categories_feasibility': 'unvalidated', 'timer_auto_interrupts': False}


def initialize():
    """Import retained pilot evidence by hash; leave unknown prior time unknown."""
    profile()
    if ROLLUP.exists():
        return report()
    pilot = ROOT / 'work/will-scoring-pilot-20261207-s01'
    ledger = pilot / 'research-timing/research-time.jsonl'
    summary = pilot / 'source-audit-closure-summary.json'
    value = read_json(summary)
    config = {'profile': PROFILE, 'amendment_sha256': SHA256, 'study_ledger_identity': IDENTITY,
              'frozen_interval_sources': [{'path': str(ledger), 'sha256': file_hash(ledger)}],
              'estimates': [{'interval_id': 'pilot-s01-user-estimate', 'category': 'source_draft_audit',
                             'active_minutes': value['additional_user_estimated_minutes'],
                             'estimated': True, 'evidence_path': str(summary),
                             'evidence_sha256': file_hash(summary), 'time_window': 'unknown'}],
              'current_interval_ledger': str(SHARED / 'research-time.jsonl'),
              'coverage': 'unknown', 'coverage_reason': 'Other already-spent research not fully assembled; never assumed zero',
              'reallocations': [], 'created_at': stamp()}
    write_json(ROLLUP, config, exclusive=True)
    return report()


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise Hold('Finite nonnegative research minutes required')
    return Decimal(str(value))


def aggregate(config, intervals):
    """Pure strict roll-up. Duplicates/overlaps cannot reset or reduce the cap."""
    if (config.get('profile') != PROFILE or config.get('amendment_sha256') != SHA256
            or config.get('study_ledger_identity') != IDENTITY
            or config.get('coverage') not in ('unknown', 'complete')):
        raise Hold('Shared G research identity/coverage required')
    seen, windows = set(), []
    totals = {k: Decimal(0) for k in ALLOCATIONS}
    estimated = Decimal(0)
    for row in intervals + config.get('estimates', []):
        key = row.get('interval_id')
        if not isinstance(key, str) or not key or key in seen:
            raise Hold('Duplicate or missing study-wide research interval ID')
        seen.add(key)
        cat = row.get('category')
        if cat not in totals or type(row.get('estimated')) is not bool:
            raise Hold('G category and explicit estimate status required; reclassification must be recorded')
        amount = _number(row.get('active_minutes'))
        totals[cat] += amount
        if row['estimated']:
            estimated += amount
        if row.get('started_at') or row.get('ended_at'):
            start, end = instant(row['started_at']), instant(row['ended_at'])
            if end < start or abs(float(amount) - (end-start).total_seconds()/60) > .000001:
                raise Hold('Research interval duration does not match its clocks')
            windows.append((start, end, key))
        elif not row['estimated']:
            raise Hold('Non-estimated interval needs explicit clocks')
    windows.sort()
    if any(right[0] < left[1] for left, right in zip(windows, windows[1:])):
        raise Hold('Overlapping study-wide research intervals; do not double count')
    allocations = dict(ALLOCATIONS)
    for change in config.get('reallocations', []):
        if (set(change) != {'from', 'to', 'minutes', 'reason', 'at', 'principal'}
                or change['principal'] != 'Will' or not change['reason'].strip()
                or change['from'] not in allocations or change['to'] not in allocations):
            raise Hold('Explicit Will allocation change, reason and date required')
        instant(change['at'])
        amount = _number(change['minutes'])
        allocations[change['from']] -= amount
        allocations[change['to']] += amount
    if any(v < 0 for v in allocations.values()) or sum(allocations.values()) != CAP:
        raise Hold('Reallocation cannot enlarge the shared research cap')
    total = sum(totals.values())
    stopped = total >= CAP
    return {'profile': PROFILE, 'amendment_sha256': SHA256, 'study_ledger_identity': IDENTITY,
            'known_total_minutes': float(total), 'estimated_minutes': float(estimated),
            'measured_interval_minutes': float(total-estimated),
            'categories_minutes': {k: float(v) for k, v in totals.items()},
            'allocations_minutes': {k: float(v) for k,v in allocations.items()},
            'allocation_overruns': [k for k,v in totals.items() if v > allocations[k]],
            'research_cap_minutes': CAP, 'stop': stopped, 'overflow_minutes': float(max(0,total-CAP)),
            'coverage': config['coverage'], 'coverage_reason': config.get('coverage_reason'),
            'remaining_minutes': float(max(0,CAP-total)) if config['coverage']=='complete' else None,
            'remaining_upper_bound_minutes': float(max(0,CAP-total)),
            'status': 'stop' if stopped else 'within-cap' if config['coverage']=='complete' else 'unknown',
            'estimated_time_window_coverage': 'unknown' if estimated else 'not_applicable',
            'interval_count': len(seen), 'timer_auto_interrupts': False,
            'claim': 'Known practice time included; no field feasibility or agreement statistic'}


def report(remaining=()):
    """Always reads the same shared authority, independent of occurrence directory."""
    profile()
    config = read_json(ROLLUP)
    intervals, bindings = [], []
    for source in config['frozen_interval_sources']:
        if file_hash(source['path']) != source['sha256']:
            raise Hold('Frozen research evidence changed')
        intervals.extend(rows(source['path']))
        bindings.append(source)
    expected = SHARED / 'research-time.jsonl'
    if Path(config['current_interval_ledger']).resolve() != expected.resolve():
        raise Hold('New occurrence cannot choose a new research ledger')
    intervals.extend(rows(expected))
    for estimate in config['estimates']:
        if file_hash(estimate['evidence_path']) != estimate['evidence_sha256']:
            raise Hold('Research estimate evidence changed')
    value = aggregate(config, intervals)
    value.update(rollup_sha256=file_hash(ROLLUP), interval_sources=bindings,
                 current_interval_ledger_sha256=file_hash(expected) if expected.exists() else digest(b''),
                 remaining_expected_ids=sorted(remaining, key=lambda r:
                     (0 if r.get('material_public_defect') else 1 if r.get('owed_notice') else 2,
                      r['triggered_at'], r['element_id'])))
    return value


def closure_binding(scoring, requested_profile):
    if requested_profile != PROFILE:
        raise Hold('Unknown research profile')
    value = report(scoring.get('remaining_expected', []))
    minutes = _number(scoring.get('research_minutes'))
    if minutes > CAP or minutes > Decimal(str(value['known_total_minutes'])) or value['overflow_minutes'] > 0:
        raise Hold('Research closure exceeds shared G cap or omits logged cumulative work')
    if value['stop'] and not scoring.get('cap_stop_record'):
        raise Hold('At research cap retain stop, every remaining ID and unknown coverage')
    if value['stop'] and not isinstance(scoring.get('remaining_expected'), list):
        raise Hold('At the cap an explicit complete remaining-ID list is required, even when empty')
    return value
