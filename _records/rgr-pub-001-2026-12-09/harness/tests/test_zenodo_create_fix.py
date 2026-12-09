"""Offline regressions for the 4 December Zenodo create defects."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from phase_b import parser, run
from pubharness.core import ROOT, Hold, rows, write_json
from pubharness.adapters import Ambiguous
from pubharness.transport_b import (ALL_SUBSCRIBERS_FILTERS, Buttondown, Intent,
                                    Zenodo, metadata_matches)


def requested_metadata():
    return {'title': 'RGR-QUAL-zenodo-q01', 'upload_type': 'publication',
            'publication_type': 'other',
            'description': 'Private qualification fixture. No study finding or actual publication authority.',
            'creators': [{'name': 'Brooke, Will'}], 'access_right': 'open',
            'license': 'cc-by-4.0', 'prereserve_doi': True}


def draft_response():
    metadata = requested_metadata()
    metadata.update(creators=[{'name': 'Brooke, Will', 'affiliation': None}],
                    prereserve_doi={'doi': '10.5281/zenodo.654741', 'recid': 654741},
                    imprint_publisher='Zenodo', publication_date='2026-12-04')
    return {'id': 654741, 'metadata': metadata, 'submitted': False,
            'state': 'unsubmitted', 'files': []}


class Wire:
    base = 'https://sandbox.zenodo.org'

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, path, data=None, **kwargs):
        self.calls.append((method, path, deepcopy(data)))
        if not self.responses:
            raise AssertionError('Unexpected mock transport call')
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return deepcopy(result)


class CreatorsMatchingTests(unittest.TestCase):
    def test_exact_654741_shape_matches(self):
        self.assertTrue(metadata_matches(draft_response(), requested_metadata()))

    def test_multiple_provider_added_nulls_match(self):
        raw = draft_response()
        raw['metadata']['creators'][0]['orcid'] = None
        self.assertTrue(metadata_matches(raw, requested_metadata()))

    def test_non_null_creator_extras_fail(self):
        for extra in ('X', '', 0, False, [], {}):
            with self.subTest(extra=extra):
                raw = draft_response()
                raw['metadata']['creators'][0]['affiliation'] = extra
                self.assertFalse(metadata_matches(raw, requested_metadata()))

    def test_changed_name_fails(self):
        raw = draft_response()
        raw['metadata']['creators'][0]['name'] = 'Someone Else'
        self.assertFalse(metadata_matches(raw, requested_metadata()))

    def test_missing_creator_fails(self):
        raw = draft_response()
        raw['metadata']['creators'] = []
        self.assertFalse(metadata_matches(raw, requested_metadata()))

    def test_extra_creator_fails(self):
        raw = draft_response()
        raw['metadata']['creators'].append({'name': 'Someone Else'})
        self.assertFalse(metadata_matches(raw, requested_metadata()))

    def test_reordered_creators_fail(self):
        expected = requested_metadata()
        expected['creators'].append({'name': 'Second Creator'})
        raw = draft_response()
        raw['metadata']['creators'].insert(0, {'name': 'Second Creator'})
        self.assertFalse(metadata_matches(raw, expected))

    def test_missing_requested_creator_key_fails_even_if_null(self):
        for expected in ({'name': 'Brooke, Will'}, {'name': 'Brooke, Will', 'orcid': None}):
            with self.subTest(expected=expected):
                self.assertFalse(metadata_matches({'metadata': {'creators': [{}]}}, {'creators': [expected]}))
        self.assertFalse(metadata_matches(draft_response(),
                         {'creators': [{'name': 'Brooke, Will', 'orcid': None}]}))

    def test_requested_creator_values_remain_exact(self):
        for affiliation in ('X', None):
            with self.subTest(affiliation=affiliation):
                expected = {'creators': [{'name': 'Brooke, Will', 'affiliation': affiliation}]}
                raw = {'metadata': deepcopy(expected)}
                self.assertTrue(metadata_matches(raw, expected))
                raw['metadata']['creators'][0]['affiliation'] = 'different'
                self.assertFalse(metadata_matches(raw, expected))

    def test_invalid_creator_shapes_fail(self):
        for creators in (None, {}, 'Brooke, Will', ['Brooke, Will'], [None]):
            with self.subTest(creators=creators):
                self.assertFalse(metadata_matches({'metadata': {'creators': creators}},
                                                  {'creators': [{'name': 'Brooke, Will'}]}))

    def test_other_metadata_fields_remain_strict(self):
        expected = requested_metadata()
        for field in ('title', 'description', 'upload_type', 'publication_type', 'license', 'access_right'):
            with self.subTest(field=field):
                raw = draft_response()
                raw['metadata'][field] = 'changed'
                self.assertFalse(metadata_matches(raw, expected))
        expected = {'related_identifiers': [{'identifier': '10.1/example', 'relation': 'isVersionOf'}]}
        raw = {'metadata': deepcopy(expected)}
        raw['metadata']['related_identifiers'][0]['extra'] = None
        self.assertFalse(metadata_matches(raw, expected))

    def test_prereserve_doi_rule_is_unchanged(self):
        self.assertTrue(metadata_matches({'metadata': {'doi': '10.5281/zenodo.654741'}}, {'prereserve_doi': True}))
        for value in (None, True, {}, {'recid': 654741}, {'doi': None}):
            with self.subTest(value=value):
                self.assertFalse(metadata_matches({'metadata': {'prereserve_doi': value}}, {'prereserve_doi': True}))
        self.assertFalse(metadata_matches(draft_response(), {'prereserve_doi': False}))


class ZenodoCreateIdentityTests(unittest.TestCase):
    def setUp(self):
        (ROOT / 'work/test-temp').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'work/test-temp')
        self.directory = Path(self.temp.name)
        self.intents = self.directory / 'intents'
        self.ledger = self.intents / 'zenodo-q01.jsonl'

    def tearDown(self):
        self.temp.cleanup()

    def test_verification_hold_records_id_and_reconciles_with_get(self):
        wrong = draft_response()
        wrong['metadata']['creators'][0]['affiliation'] = 'X'
        wrong['private_response_field'] = 'MUST_NOT_BE_PERSISTED'
        wire = Wire([wrong, draft_response()])
        zenodo = Zenodo(wire)
        with self.assertRaisesRegex(Hold, 'differs from requested metadata'):
            zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        prior = rows(self.ledger)
        self.assertEqual([r['phase'] for r in prior], ['intent', 'acknowledged-unverified'])
        self.assertIs(prior[-1]['verified'], False)
        self.assertEqual(prior[-1]['observation']['id'], '654741')
        self.assertEqual(prior[-1]['observation']['metadata']['creators'], wrong['metadata']['creators'])
        self.assertNotIn('MUST_NOT_BE_PERSISTED', self.ledger.read_text())
        self.assertEqual(zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())['id'], '654741')
        self.assertEqual([(c[0], c[1]) for c in wire.calls], [
            ('POST', '/api/deposit/depositions'), ('GET', '/api/deposit/depositions/654741')])
        self.assertEqual(rows(self.ledger)[-1]['phase'], 'reconciled')

    def test_reconcile_reverifies_and_never_reposts_after_repeated_holds(self):
        wrong = draft_response()
        wrong['metadata']['title'] = 'changed'
        wire = Wire([wrong, wrong, draft_response()])
        zenodo = Zenodo(wire)
        for _ in range(2):
            with self.assertRaisesRegex(Hold, 'differs from requested metadata'):
                zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        self.assertEqual(zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())['state'], 'draft')
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET', 'GET'])

    def test_identity_is_durable_before_verification(self):
        def inspect(raw, metadata):
            prior = rows(self.ledger)
            self.assertEqual(prior[-1]['phase'], 'acknowledged-unverified')
            self.assertEqual(prior[-1]['observation']['id'], '654741')
            self.assertIs(prior[-1]['verified'], False)
            return False
        with patch('pubharness.transport_b.metadata_matches', side_effect=inspect):
            with self.assertRaises(Hold):
                Zenodo(Wire([draft_response()])).draft(self.intents, 'zenodo-q01', requested_metadata())

    def test_response_without_id_remains_c21_without_retry(self):
        raw = draft_response()
        del raw['id']
        wire = Wire([raw])
        zenodo = Zenodo(wire)
        with self.assertRaises(Hold):
            zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        self.assertEqual([r['phase'] for r in rows(self.ledger)], ['intent'])
        with self.assertRaisesRegex(Hold, 'C21: unknown create ID'):
            zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        self.assertEqual([c[0] for c in wire.calls], ['POST'])

    def test_incomplete_evidence_still_preserves_id(self):
        wire = Wire([{'id': 654741, 'submitted': False}, draft_response()])
        zenodo = Zenodo(wire)
        with self.assertRaises(Hold):
            zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        observation = rows(self.ledger)[-1]['observation']
        self.assertEqual(observation['id'], '654741')
        self.assertEqual(observation['state'], 'unknown')
        self.assertEqual(zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())['id'], '654741')
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET'])

    def test_success_is_only_acknowledged_after_verification(self):
        wire = Wire([draft_response(), draft_response()])
        zenodo = Zenodo(wire)
        self.assertEqual(zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())['state'], 'draft')
        self.assertEqual([r['phase'] for r in rows(self.ledger)],
                         ['intent', 'acknowledged-unverified', 'acknowledged'])
        zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET'])

    def test_changed_payload_remains_held_without_any_resubmit(self):
        wrong = draft_response()
        wrong['metadata']['description'] = 'changed'
        wire = Wire([wrong])
        zenodo = Zenodo(wire)
        with self.assertRaises(Hold):
            zenodo.draft(self.intents, 'zenodo-q01', requested_metadata())
        expected = requested_metadata()
        expected['description'] = 'new payload'
        with self.assertRaisesRegex(Hold, 'changed payload'):
            zenodo.draft(self.intents, 'zenodo-q01', expected)
        self.assertEqual([c[0] for c in wire.calls], ['POST'])

    def test_existing_cli_adopt_accepts_654741_creators_shape(self):
        def uncertain():
            raise Ambiguous('mock lost acknowledgement')
        with self.assertRaises(Ambiguous):
            Intent(self.intents, 'zenodo-q01', {'metadata': requested_metadata()}).run(uncertain, lambda prior: None)
        payload = self.directory / 'metadata.json'
        write_json(payload, requested_metadata())
        args = parser().parse_args(['--directory', str(self.directory), '--operator', 'Will', '--allow-live',
                                  'adopt', '--service', 'zenodo', '--id', 'q01', '--provider-id', '654741',
                                  '--payload', str(payload)])
        wire = Wire([draft_response(), draft_response()])
        with patch('phase_b.http_for', return_value=wire):
            self.assertEqual(run(args)['id'], '654741')
        self.assertEqual(rows(self.ledger)[-1]['phase'], 'operator-adopted')
        Zenodo(wire).draft(self.intents, 'zenodo-q01', requested_metadata())
        self.assertEqual([c[0] for c in wire.calls], ['GET', 'GET'])

    def test_buttondown_verification_hold_preserves_id_without_resubmit(self):
        raw = {'id': 'uuid', 'subject': 'test', 'body': 'changed', 'slug': 'rgr-qual-b',
               'status': 'draft', 'archival_mode': 'disabled', 'filters': ALL_SUBSCRIBERS_FILTERS}
        wire = Wire([raw, {**raw, 'body': 'exact'}])
        buttondown = Buttondown(wire)
        with self.assertRaises(Hold):
            buttondown.draft(self.intents, 'b', 'test', 'exact')
        self.assertEqual([r['phase'] for r in rows(self.intents / 'b.jsonl')],
                         ['intent', 'acknowledged-unverified'])
        self.assertEqual(buttondown.draft(self.intents, 'b', 'test', 'exact')['id'], 'uuid')
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET'])

    def test_generic_intent_hold_still_only_reconciles(self):
        calls = []
        def held():
            calls.append('submit')
            raise Hold('mock verification hold')
        intent = Intent(self.intents, 'generic', {})
        with self.assertRaises(Hold):
            intent.run(held, lambda prior: None)
        self.assertEqual([r['phase'] for r in rows(intent.path)], ['intent'])
        self.assertEqual(intent.run(held, lambda prior: {'state': 'observed'}), {'state': 'observed'})
        self.assertEqual(calls, ['submit'])
