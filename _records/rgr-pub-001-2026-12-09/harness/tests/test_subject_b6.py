from copy import deepcopy

from test_b2 import B2Fixture
from pubharness.checks import evaluate
from pubharness.core import Hold, digest, file_hash, write_json
from pubharness.draft_checks import payload_text
from pubharness.drafting import context_from_inputs, model_context, trace_for_text
from pubharness.email_subject import B6_VERSION, SUBJECT_SOURCE
from pubharness.gemini_b2 import build_request, safe_context
from pubharness.profiles import ADOPTED_PROFILE_SHA256, adopted_profiles, inventory
from pubharness.profiles_b import confirmed_inventory
from pubharness.v03_schema import errors


class SubjectB6Tests(B2Fixture):
    def inline(self, value='Two Ways'):
        return {'work_id':'which-saturday', 'short_title':{'value':value,
            'approval_reference':'DRILL simulated principal short-title approval; no field authority'}}

    def occurrence(self, updates, *, record=None, model_context_record=True):
        manifest=deepcopy(self.m)
        artifact=manifest['variables']['finalized_artifact']
        if updates is None:
            artifact.pop('email_subject',None)
        else:
            artifact['email_subject']={'updates':deepcopy(updates)}
        if record is not None:
            path=self.d/'fixture/inputs/short-title.json'
            write_json(path,record)
            ref={'path':'short-title.json','sha256':file_hash(path)}
            artifact['support_manifest'].append({**ref,'role':'prior_records','model_context':model_context_record})
            artifact['email_subject']['updates'][0]['short_title_record']=ref
        return manifest,context_from_inputs(manifest,self.d/'fixture/inputs',self.support)

    def email(self, context, subject=None, kind='DRILL'):
        payload=deepcopy(self.payloads['email'])
        if subject is not None: payload['subject']=subject
        return evaluate('C28',{'payload':payload,'context':context,'kind':kind,
            'trace_data':trace_for_text(payload_text(payload),context),'element_type':'email'})

    def updated_subject(self):
        return self.context['title']+', and an update to Two Ways'

    def test_explicit_zero_updates_passes_exact_title_and_new_version(self):
        receipt=self.email(self.context)
        self.assertEqual('pass',receipt['status'])
        self.assertEqual(B6_VERSION,receipt['rule_version'])
        self.assertEqual(0,receipt['observed']['subject']['update_count'])
        self.assertEqual(B6_VERSION,self.m['standing']['check_versions']['C28'])
        self.assertEqual('RGR-PUB-001/checks/B5/1',evaluate('C32',None)['rule_version'])

    def test_run0_style_update_passes_with_inline_approval_and_c32_coverage(self):
        manifest,context=self.occurrence([self.inline()])
        receipt=self.email(context,self.updated_subject())
        self.assertEqual([],errors(manifest))
        self.assertEqual('pass',receipt['status'])
        self.assertEqual([],receipt['observed']['trace']['unknown_coverage'])
        provenance=receipt['observed']['subject']['short_title_provenance'][0]
        self.assertEqual('Two Ways',provenance['value'])
        self.assertEqual(context['sources'][SUBJECT_SOURCE]['sha256'],provenance['snapshot_sha256'])

    def test_approved_record_short_title_passes_with_bound_identity_hash_and_field(self):
        record={'work_id':'which-saturday','short_title':'Two Ways','approval_reference':'DRILL explicit approval'}
        manifest,context=self.occurrence([{'work_id':'which-saturday'}],record=record)
        receipt=self.email(context,self.updated_subject())
        self.assertEqual('pass',receipt['status'])
        provenance=receipt['observed']['subject']['short_title_provenance'][0]
        self.assertEqual('short_title',provenance['field'])
        self.assertEqual(file_hash(self.d/'fixture/inputs/short-title.json'),provenance['snapshot_sha256'])
        self.assertEqual([],errors(manifest))

    def test_wrong_short_title_fails(self):
        _,context=self.occurrence([self.inline()])
        result=self.email(context,self.context['title']+', and an update to Wrong Title')
        self.assertEqual('fail',result['status'])
        self.assertIn('Subject differs from approved B6 pattern',result['observed']['failures'])

    def test_title_only_in_update_week_fails(self):
        _,context=self.occurrence([self.inline()])
        self.assertEqual('fail',self.email(context)['status'])

    def test_extra_punctuation_case_or_spacing_fails_both_patterns(self):
        _,updated=self.occurrence([self.inline()])
        for context,subject in ((self.context,self.context['title']),(updated,self.updated_subject())):
            for changed in (subject+'.',subject.lower(),subject+' ',subject.replace('Reading',' Reading')):
                with self.subTest(subject=changed):
                    self.assertEqual('fail',self.email(context,changed)['status'])

    def test_missing_or_inferred_short_title_is_unknown_even_with_matching_text(self):
        for update in ({'work_id':'which-saturday'},
                {'work_id':'which-saturday','short_title':{'value':'Two Ways','approval_reference':''}}):
            _,context=self.occurrence([update])
            # Prior text or a caller-supplied expected subject grants no approval.
            context['expected_subject']=self.updated_subject()
            context['short_title']='Two Ways'
            self.assertEqual('unknown',self.email(context,self.updated_subject())['status'])

    def test_two_updates_are_unknown_even_with_two_approved_titles(self):
        _,context=self.occurrence([self.inline(),{'work_id':'another-note',
            'short_title':{'value':'Other Note','approval_reference':'DRILL approval'}}])
        result=self.email(context,self.updated_subject())
        self.assertEqual('unknown',result['status'])
        self.assertEqual(2,result['observed']['subject']['update_count'])

    def test_missing_inventory_does_not_become_zero_updates(self):
        manifest,context=self.occurrence(None)
        self.assertEqual([],errors(manifest))
        self.assertEqual('unknown',self.email(context)['status'])
        self.assertRaises(Hold,model_context,manifest,context,context['voice_exemplars'])

    def test_conflicting_record_and_manifest_short_titles_are_unknown(self):
        _,context=self.occurrence([self.inline()],record={'work_id':'which-saturday',
            'short_title':'Different Title','approval_reference':'DRILL approval'})
        self.assertEqual('unknown',self.email(context,self.updated_subject())['status'])

    def test_unresolved_update_identity_is_unknown(self):
        update=self.inline();update['work_id']=''
        _,context=self.occurrence([update])
        self.assertEqual('unknown',self.email(context,self.updated_subject())['status'])

    def test_unbound_or_unapproved_record_cannot_supply_short_title(self):
        record={'work_id':'which-saturday','short_title':'Two Ways','approval_reference':'DRILL approval'}
        _,context=self.occurrence([{'work_id':'which-saturday'}],record=record,model_context_record=False)
        self.assertEqual('unknown',self.email(context,self.updated_subject())['status'])
        manifest,context=self.occurrence([{'work_id':'which-saturday',
            'short_title_record':{'path':'not-approved.json','sha256':'a'*64}}])
        self.assertEqual('unknown',self.email(context,self.updated_subject())['status'])

    def test_record_wrong_identity_or_missing_approval_is_unknown(self):
        for record in ({'work_id':'wrong-note','short_title':'Two Ways','approval_reference':'DRILL approval'},
                {'work_id':'which-saturday','short_title':'Two Ways','approval_reference':''}):
            _,context=self.occurrence([{'work_id':'which-saturday'}],record=record)
            self.assertEqual('unknown',self.email(context,self.updated_subject())['status'])

    def test_record_mutation_or_source_role_tampering_fails_closed(self):
        manifest,context=self.occurrence([{'work_id':'which-saturday'}],record={
            'work_id':'which-saturday','short_title':'Two Ways','approval_reference':'DRILL approval'})
        (self.d/'fixture/inputs/short-title.json').write_text('{}',encoding='utf-8')
        self.assertRaises(Hold,context_from_inputs,manifest,self.d/'fixture/inputs',self.support)
        context['sources']['subject-record:short-title.json']['role']='exemplar'
        self.assertEqual('fail',self.email(context,self.updated_subject())['status'])

    def test_exact_r2_profile_and_instruction_reach_wire_without_same_work_voice(self):
        manifest,context=self.occurrence([self.inline()])
        projected=model_context(manifest,context,context['voice_exemplars'])
        body,schema,safe=build_request(projected,self.config())
        structure=safe['approved_structure']
        self.assertEqual(adopted_profiles(),structure['profiles'])
        self.assertEqual(ADOPTED_PROFILE_SHA256,structure['profile_sha256'])
        self.assertEqual('adopted',structure['profiles']['email:subject']['status'])
        self.assertEqual(self.updated_subject(),structure['email_subject']['expected_subject'])
        subject=body['generationConfig']['responseSchema']['properties']['elements']['properties']['DRILL:email']['properties']['payload']['properties']['subject']
        self.assertEqual([self.updated_subject()],subject['enum'])
        self.assertIn('Never abbreviate or infer',subject['description'])
        self.assertNotIn('Assuring the Reading',[e['text'].splitlines()[0] for e in safe['voice_exemplars']])

    def test_profile_hash_mismatch_missing_default_and_changed_adopted_dictionary_hold(self):
        context=deepcopy(self.context);context['profile_sha256']='a'*64
        self.assertEqual('fail',self.email(context)['status'])
        context=deepcopy(self.context);context['profiles']['email:subject']={'status':'missing'}
        context['profile_sha256']=digest(context['profiles'])
        self.assertEqual('unknown',self.email(context)['status'])
        context['profiles']['email:subject']={'status':'adopted'}
        context['profile_sha256']=digest(context['profiles'])
        self.assertEqual('fail',self.email(context)['status'])
        self.assertRaises(Hold,adopted_profiles,'a'*64)
        path=self.d/'changed-profile.json';write_json(path,context['profiles'])
        self.assertRaises(Hold,adopted_profiles,ADOPTED_PROFILE_SHA256,path)
        self.assertRaises(Hold,adopted_profiles,ADOPTED_PROFILE_SHA256,self.d/'absent.json')

    def test_operational_builder_rejects_hash_rebound_missing_default(self):
        support=deepcopy(self.support)
        support['profiles']['email:subject']={'status':'missing'}
        manifest=deepcopy(self.m)
        manifest['standing']['drafting_terms']['profile_sha256']=digest(support['profiles'])
        path=self.d/'fixture/inputs/support.json';write_json(path,support)
        manifest['variables']['finalized_artifact']['support_manifest'][0]['sha256']=file_hash(path)
        self.assertRaises(Hold,context_from_inputs,manifest,self.d/'fixture/inputs',support)

    def test_test_only_subject_authority_is_drill_only(self):
        context=deepcopy(self.context);context['profiles']['email:subject']['status']='TEST_ONLY'
        context['profile_sha256']=digest(context['profiles'])
        self.assertEqual('pass',self.email(context)['status'])
        self.assertEqual('fail',self.email(context,kind='EVALUATION')['status'])

    def test_projected_subject_replacement_is_rejected_before_transport(self):
        projected=deepcopy(self.projected)
        projected['approved_structure']['email_subject']['expected_subject']='Guess'
        self.assertRaises(Hold,safe_context,projected)
        manifest,context=self.occurrence([{'work_id':'which-saturday'}])
        self.assertRaises(Hold,model_context,manifest,context,context['voice_exemplars'])

    def test_old_c28_grant_pin_holds_and_empirical_inventory_is_not_operational_authority(self):
        manifest=deepcopy(self.m);manifest['standing']['check_versions']['C28']='RGR-PUB-001/checks/B5/1'
        self.assertRaisesRegex(Hold,'prospective B6',context_from_inputs,manifest,self.d/'fixture/inputs',self.support)
        self.assertEqual('missing',inventory()['profiles']['email:subject']['status'])
        self.assertEqual(ADOPTED_PROFILE_SHA256,confirmed_inventory()['profile_sha256'])

    def test_independent_failure_remains_failure_with_unknown_subject_reason(self):
        _,context=self.occurrence(None)
        payload=deepcopy(self.payloads['email']);payload['text']=payload['text'].replace('New this week:','## New this week:')
        result=evaluate('C28',{'payload':payload,'context':context,'kind':'DRILL',
            'trace_data':trace_for_text(payload_text(payload),context),'element_type':'email'})
        self.assertEqual('fail',result['status'])
        self.assertTrue(result['observed']['unknown'])
