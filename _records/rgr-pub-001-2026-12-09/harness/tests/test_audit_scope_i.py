import unittest
from pubharness import audit_scope_i as i
from pubharness.core import Hold,read_json,ROOT

class AuditScopeITests(unittest.TestCase):
    def test_adoption_binds_actual_one_generation_failure(self):
        p=i.selected();o=read_json(ROOT/'records/phase-b2/sol-final-rescue-20261207/final-outcome.json')
        self.assertEqual(1,o['generation_submissions']);self.assertEqual(2,len(o['missed_positive_anchors']))
        self.assertFalse(p['retrospective_source_audit']);self.assertFalse(p['human_only_rollover'])
    def test_missing_audit_is_null_not_zero(self):
        p=i.project({})
        self.assertEqual('untested',p['source_audit']['status']);self.assertIsNone(p['source_audit']['score'])
        self.assertIsNone(p['source_audit']['denominator']);self.assertIsNone(p['source_audit']['slipped_error_rate'])
    def test_acceptance_counts_do_not_certify_quality(self):
        p=i.project({'accepted_as_is':10,'released_units':10})
        self.assertIsNone(p['F8_source_quality_pass']);self.assertIsNone(p['systematic_zero_material_escape_pass'])
    def test_known_escape_remains_a_breach(self):
        p=i.project({'known_material_escapes':1});self.assertTrue(p['known_material_escape_breach'])
        self.assertIsNone(p['source_audit']['denominator'])
    def test_zero_observed_escape_is_not_pass(self):
        p=i.project({'known_material_escapes':0});self.assertIsNone(p['known_material_escape_breach'])
        self.assertIsNone(p['systematic_zero_material_escape_pass'])
        self.assertIsNone(i.project({'known_material_escapes':None})['known_material_escape_breach'])
    def test_F9_partial_witness_does_not_complete_denominator(self):
        x={'known_natural_defects':[{'id':'synthetic','specific_catch':True}]}
        p=i.project(x);self.assertEqual(x,p['operational_observations'])
        self.assertIsNone(p['F9_complete_V']);self.assertIsNone(p['F9_population_C_over_V'])
    def test_invented_pass_or_denominator_rejected(self):
        for k in ('source_audit_pass','source_quality_pass','systematic_zero_escape_pass','complete_F9_denominator'):
            with self.assertRaises(Hold):i.project({k:0})
    def test_budgets_and_ordinary_duties_no_grant_activation(self):
        p=i.selected();self.assertEqual(246,p['research_ceiling_minutes'])
        self.assertEqual([24,150,48,16,8],p['historical_allocations'])
        self.assertEqual('quarantined-not-transferred',p['source_audit_unused_allocation'])
        self.assertEqual(240,p['service_minutes']);self.assertEqual('25',p['provider_cap_cad'])
        self.assertTrue(p['ordinary_approval_and_incident_duties']);self.assertFalse(p['grant_activation_authorized'])
        self.assertEqual(13,len(p['field_rules']))
        for forecast in ('F1','F2','F3','F4','F5','F6','F7','F8','F9'):
            self.assertTrue(any(forecast in row['field'] for row in p['field_rules']))
