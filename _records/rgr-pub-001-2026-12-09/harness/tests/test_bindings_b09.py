"""Negative binding controls; synthetic values confer no publication authority."""
from copy import deepcopy
import unittest
from pubharness import bindings_b09 as b
from pubharness.core import Hold
from pubharness.schema import validate

class B09Tests(unittest.TestCase):
    def page(self,url='https://buttondown.com/Willember/archive/test/',next=None,request='https://api.buttondown.com/v1/emails'):
        return {'request_url':request,'http_status':200,'results':[{'absolute_url':url}],'next':next}
    def test_full_paginated_newsletter_inventory(self):
        nxt='https://api.buttondown.com/v1/emails?cursor=TEST'
        r=b.buttondown_inventory([self.page(next=nxt),self.page(request=nxt)])
        self.assertEqual(2,r['emails_checked']);self.assertTrue(r['complete'])
    def test_wrong_owner_host_scheme_and_encoded_escape_hold(self):
        for u in ['http://buttondown.com/Willember/archive/test/','https://buttondown.com/Other/archive/test/',
                  'https://buttondown.com.evil/Willember/archive/test/','https://buttondown.com/Willember/../Other/',
                  'https://buttondown.com/Willember/%2e%2e/Other/','https://user@buttondown.com/Willember/archive/test/']:
            with self.subTest(u=u),self.assertRaises(Hold):b.buttondown_inventory([self.page(u)])
    def test_incomplete_forbidden_repeated_missing_empty_inventory_holds(self):
        nxt='https://api.buttondown.com/v1/emails?cursor=TEST'
        for pages in [[self.page(next=nxt)],[{**self.page(),'http_status':403}],
                      [self.page(),self.page()],[self.page(None)],[{**self.page(),'results':[]}]]:
            with self.assertRaises(Hold):b.buttondown_inventory(pages)
    def test_pagination_cannot_fetch_another_origin(self):
        with self.assertRaises(Hold):b.buttondown_inventory([self.page(next='https://evil.test/v1/emails?cursor=TEST')])
    def test_sections_follow_actual_update_and_brief_authority(self):
        p=b.email_sections_for_occurrence([],None)
        self.assertEqual(['New this week','sign_off'],p['required_email_sections'])
        self.assertNotIn('Updated',p['allowed_email_sections']);self.assertNotIn('Next',p['allowed_email_sections'])
        p=b.email_sections_for_occurrence([{'work_id':'TEST'}],'Next, planned for Friday: Test.')
        self.assertIn('Updated',p['allowed_email_sections']);self.assertIn('Next',p['allowed_email_sections'])
        with self.assertRaises(Hold):b.email_sections_for_occurrence(None,None)
    def test_unauthorized_next_update_and_missing_signoff_hold(self):
        clean='New this week: **Test**\n\nWill'
        b.validate_email_section_authority(clean,[],None)
        for text in [clean.replace('\n\nWill',''),clean+'\nUpdated: **Other**, now version 0.2',clean+'\nNext, planned for Friday: Test.']:
            with self.assertRaises(Hold):b.validate_email_section_authority(text,[],None)
    def test_probe_and_clock_boundaries(self):
        at='2026-12-11T08:00:00-04:00'
        self.assertEqual(900,b.require_fresh_probe('2026-12-11T07:45:00-04:00',at))
        for old in ['2026-12-11T07:44:59-04:00','2026-12-11T08:00:01-04:00']:
            with self.assertRaises(Hold):b.require_fresh_probe(old,at)
        b.require_clock('2026-12-11T07:00:00-04:00',at,60)
        with self.assertRaises(Hold):b.require_clock('2026-12-11T06:59:59-04:00',at,0)
        with self.assertRaises(Hold):b.require_clock(at,at,61)
    def test_exact_time_presence_and_morning_window(self):
        with self.assertRaises(Hold):b.launch_window(None,None,True)
        with self.assertRaises(Hold):b.launch_window('2026-12-11T07:00:00-04:00','2026-12-11T09:00:00-04:00',False)
        with self.assertRaises(Hold):b.launch_window('2026-12-11T13:00:00-04:00','2026-12-11T15:00:00-04:00',True)
        self.assertTrue(b.launch_window('2026-12-11T07:00:00-04:00','2026-12-11T09:00:00-04:00',True)['planning_fit'])
        self.assertFalse(b.launch_window('2026-12-11T08:00:00-04:00','2026-12-11T09:00:00-04:00',True)['planning_fit'])
    def test_K_schema_changes_only_the_two_cap_constants(self):
        before=b.historical_schemas();after=b.schemas_k();expected=deepcopy(before)
        for name in ('standing-grant-v03','bundle-v03'):
            expected[name]['properties']['standing']['properties']['thresholds']['properties']['spend_cap_cad']['const']=60
        self.assertEqual(expected,after);self.assertNotEqual(before,after)
    def test_draft_never_activates_even_with_fabricated_token(self):
        with self.assertRaises(Hold):b.require_activation({'standing':{'required_freeze_commits':[]}}, {'freeze_commit':None})
        with self.assertRaises(Hold):b.require_activation({'standing':{'required_freeze_commits':['a'*40]},'ratification':{'principal':'Will'}},
          {'freeze_commit':'a'*40,'external_timestamp_evidence_sha256':'b'*64})

if __name__=='__main__':unittest.main()
