from copy import deepcopy
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from pubharness.core import ROOT, Hold, file_hash, read_json, write_json
from pubharness import research_time_g as g
from pubharness.records import scoring_closure


def config(coverage='complete'):
    return {'profile':g.PROFILE,'amendment_sha256':g.SHA256,'study_ledger_identity':g.IDENTITY,
            'coverage':coverage,'estimates':[],'reallocations':[]}


def interval(identifier,minutes,offset=0,category='source_draft_audit'):
    start=datetime(2026,12,7,12,tzinfo=timezone.utc)+timedelta(minutes=offset)
    return {'interval_id':identifier,'category':category,'active_minutes':minutes,'estimated':False,
            'started_at':start.isoformat(),'ended_at':(start+timedelta(minutes=minutes)).isoformat()}


class ResearchGTests(unittest.TestCase):
    def test_adoption_total_allocations_and_separate_service_budget(self):
        p=g.profile()
        self.assertEqual(246,sum(p['allocations_minutes'].values()))
        self.assertEqual(150,p['allocations_minutes']['source_draft_audit'])
        self.assertEqual(240,p['service_cap_minutes_separate'])
        self.assertEqual(486,p['combined_planning_minutes'])
        self.assertEqual((25,40),(p['one_note_planning_minutes'],p['two_note_planning_minutes']))
        self.assertFalse(p['timer_auto_interrupts'])

    def test_wrong_amendment_and_fresh_occurrence_identity_rejected(self):
        with patch.object(g,'file_hash',return_value='0'*64),self.assertRaises(Hold):g.profile()
        bad=config();bad['study_ledger_identity']='new-budget-for-occurrence-two'
        with self.assertRaises(Hold):g.aggregate(bad,[])

    def test_study_cumulative_overflow_is_not_reset_by_occurrence(self):
        a=interval('o1',140);a['occurrence']='O1'
        b=interval('o2',110,150);b['occurrence']='O2'
        value=g.aggregate(config(),[a,b])
        self.assertEqual(250,value['known_total_minutes'])
        self.assertEqual(4,value['overflow_minutes'])
        self.assertTrue(value['stop'])
        self.assertEqual('stop',value['status'])

    def test_exact_cap_stops_and_allocation_overrun_does_not_raise_total(self):
        value=g.aggregate(config(),[interval('a',246)])
        self.assertTrue(value['stop']);self.assertEqual(0,value['overflow_minutes'])
        self.assertIn('source_draft_audit',value['allocation_overruns'])

    def test_unknown_coverage_cannot_claim_remaining_balance_or_pass(self):
        value=g.aggregate(config('unknown'),[interval('a',27)])
        self.assertEqual('unknown',value['status'])
        self.assertIsNone(value['remaining_minutes'])
        self.assertEqual(219,value['remaining_upper_bound_minutes'])

    def test_estimates_separate_and_not_trimmed(self):
        c=config();c['estimates']=[{'interval_id':'estimate','category':'source_draft_audit','active_minutes':5,'estimated':True}]
        value=g.aggregate(c,[interval('a',22.219051433333334)])
        self.assertAlmostEqual(27.219051433333334,value['known_total_minutes'])
        self.assertEqual(5,value['estimated_minutes'])
        self.assertEqual('unknown',value['estimated_time_window_coverage'])

    def test_duplicate_overlap_mismatched_clock_and_invalid_minutes_hold(self):
        a=interval('a',5)
        for rs in ([a,a],[a,interval('b',5,3)],[dict(a,active_minutes=4)],
                   [dict(a,active_minutes=float('nan'))],[dict(a,active_minutes=True)]):
            with self.subTest(rs=rs),self.assertRaises(Hold):g.aggregate(config(),rs)

    def test_reallocation_requires_visible_reason_and_preserves246(self):
        c=config();c['reallocations']=[{'from':'adjudication','to':'source_draft_audit','minutes':1,
            'reason':'Recorded prospective need','at':'2026-12-07T18:00:00Z','principal':'Will'}]
        value=g.aggregate(c,[])
        self.assertEqual(151,value['allocations_minutes']['source_draft_audit'])
        self.assertEqual(246,sum(value['allocations_minutes'].values()))
        c['reallocations'][0]['reason']=''
        with self.assertRaises(Hold):g.aggregate(c,[])

    def test_legacy120_closure_survives_and_g_closure_binds_shared_status(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            d=Path(tmp);source=d/'score.json'
            score={'principal':'Will','incidents':{},'closed_at':'2026-12-07T18:00:00Z','research_minutes':121}
            write_json(source,score)
            with self.assertRaises(Hold):scoring_closure(d/'legacy',source,[])
            binding={'profile':g.PROFILE,'study_ledger_identity':g.IDENTITY,'amendment_sha256':g.SHA256,'coverage':'unknown'}
            with patch.object(g,'closure_binding',return_value=binding):
                result=scoring_closure(d/'new',source,[],research_profile=g.PROFILE)
            self.assertEqual(binding,result['research_binding'])
            self.assertEqual(121,read_json(d/'new/pre-annotator-scoring.json')['research_minutes'])

    def test_shared_closure_rejects_overflow_even_with_small_local_minutes(self):
        value={'known_total_minutes':250,'overflow_minutes':4,'stop':True}
        with patch.object(g,'report',return_value=value),self.assertRaises(Hold):
            g.closure_binding({'research_minutes':1},g.PROFILE)

    def test_future_default246_and_d180_historical_templates_unchanged(self):
        from pubharness.pilot_b import build
        old=ROOT/'work/will-qualification-q01/pilot-after-run0/pilot/timing-sheet.csv'
        before=file_hash(old)
        with tempfile.TemporaryDirectory(dir=ROOT/'work/test-temp') as tmp:
            result=build(Path(tmp)/'pilot')
            with (Path(tmp)/'pilot/timing-sheet.csv').open(newline='',encoding='utf-8') as stream:
                data=list(csv.DictReader(stream))
            self.assertEqual(246,sum(int(r['allocation_minutes_all_three']) for r in data if r['scope']=='research'))
            self.assertEqual(180,int(next(r for r in data if r['work']=='draft_review_edit_category_override')['allocation_minutes_all_three']))
            self.assertEqual(g.PROFILE,result['research_planning_profile']['profile'])
        self.assertEqual(before,file_hash(old))

    def test_cli_explicit_profile_and_status_parser(self):
        from harness import parser
        args=parser().parse_args(['research-status'])
        self.assertEqual('research-status',args.command)
        args=parser().parse_args(['scoring-close','--directory','x','--scoring','y','--incident-ids','z','--research-profile',g.PROFILE])
        self.assertEqual(g.PROFILE,args.research_profile)
