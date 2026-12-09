"""Offline regressions for Buttondown's exact plaintext marker and durable IDs."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from phase_b import parser, run
from pubharness.adapters import Ambiguous
from pubharness.core import ROOT, Hold, append, digest, rows, write_json
from pubharness.transport_b import (ALL_SUBSCRIBERS_FILTERS, BUTTONDOWN_PLAINTEXT_MARKER,
    Buttondown, buttondown_body_matches, buttondown_evidence, buttondown_matches)

PROVIDER_ID = 'em_199jmn27pv974tkcezdrvt8ydy'
BODY = 'Private transport qualification. Keep this hidden draft unsent. No Run 0 content.'
MARKER = BUTTONDOWN_PLAINTEXT_MARKER


def payload():
    return {'subject': 'RGR qualification q01 — draft only', 'body': BODY,
            'slug': 'rgr-qual-buttondown-q01', 'status': 'draft',
            'archival_mode': 'disabled', 'filters': deepcopy(ALL_SUBSCRIBERS_FILTERS)}


def response(body=MARKER + BODY):
    return {**payload(), 'id': PROVIDER_ID, 'body': body, 'email_type': 'private',
            'source': 'api', 'publish_date': None,
            'creation_date': '2026-12-04T14:43:43.696539Z',
            'modification_date': '2026-12-04T14:43:43.696566Z'}


def invalid_bodies():
    return [MARKER.replace('plaintext', 'markdown') + BODY,
            MARKER.replace('plaintext', 'html') + BODY, '<!-- another comment -->' + BODY,
            ' ' + MARKER + BODY, MARKER + '\n' + BODY, MARKER + BODY + '\n',
            MARKER + BODY + 'extra', MARKER + BODY.replace('hidden', 'public'),
            BODY + MARKER, BODY[:12] + MARKER + BODY[12:], MARKER + MARKER + BODY,
            MARKER + BODY[:-1], MARKER.replace(': ', ':') + BODY]


def changed_fields():
    return {'subject': 'changed', 'slug': 'changed', 'status': 'sent',
            'archival_mode': 'enabled', 'filters': {'filters': [], 'groups': [], 'predicate': 'or'}}


class Wire:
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


class BodyComparisonTests(unittest.TestCase):
    def test_exact_observed_body_shape_matches(self):
        self.assertTrue(buttondown_body_matches(response()['body'], BODY))
        self.assertTrue(buttondown_matches(response(), payload()))

    def test_exact_unmarked_body_matches(self):
        self.assertTrue(buttondown_matches(response(BODY), payload()))

    def test_other_modes_prefixes_edits_whitespace_and_moved_markers_fail(self):
        for body in invalid_bodies():
            with self.subTest(body=body):
                self.assertFalse(buttondown_body_matches(body, BODY))
                self.assertFalse(buttondown_matches(response(body), payload()))

    def test_non_string_bodies_fail(self):
        for body in (None, False, 0, [], {}):
            with self.subTest(body=body):
                self.assertFalse(buttondown_body_matches(body, BODY))
                self.assertFalse(buttondown_body_matches(BODY, body))

    def test_other_five_fields_remain_exact(self):
        for field, changed in changed_fields().items():
            with self.subTest(field=field):
                self.assertFalse(buttondown_matches({**response(), field: changed}, payload()))
                raw = response()
                del raw[field]
                self.assertFalse(buttondown_matches(raw, payload()))

    def test_evidence_reports_marker_and_keeps_raw_body_hash(self):
        marked = buttondown_evidence(response())
        unmarked = buttondown_evidence(response(BODY))
        self.assertEqual(marked['body_marker'], 'plaintext-editor-mode')
        self.assertIsNone(unmarked['body_marker'])
        self.assertEqual(marked['body_sha256'], digest((MARKER + BODY).encode()))
        self.assertEqual(unmarked['body_sha256'], digest(BODY.encode()))
        self.assertNotEqual(marked['body_sha256'], unmarked['body_sha256'])
        self.assertIsNone(buttondown_evidence(response(None))['body_marker'])


class ButtondownLifecycleTests(unittest.TestCase):
    def setUp(self):
        (ROOT / 'work/test-temp').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'work/test-temp')
        self.directory = Path(self.temp.name)
        self.intents = self.directory / 'intents'
        self.ledger = self.intents / 'buttondown-q01.jsonl'

    def tearDown(self):
        self.temp.cleanup()

    def draft(self, wire, body=BODY):
        return Buttondown(wire).draft(self.intents, 'buttondown-q01', payload()['subject'], body)

    def adoption_args(self):
        append(self.ledger, {'phase': 'intent', 'payload_sha256': digest(payload())})
        copy = self.directory / 'copy.json'
        write_json(copy, {'subject': payload()['subject'], 'body': BODY})
        return parser().parse_args(['--directory', str(self.directory), '--operator', 'Will', '--allow-live',
            'adopt', '--service', 'buttondown', '--id', 'q01', '--provider-id', PROVIDER_ID,
            '--payload', str(copy)])

    def test_marked_create_and_replay_keep_same_id_without_repost(self):
        wire = Wire([response(), response()])
        for _ in range(2):
            result = self.draft(wire)
            self.assertEqual(result['id'], PROVIDER_ID)
            self.assertEqual(result['body_marker'], 'plaintext-editor-mode')
        self.assertEqual([(c[0], c[1]) for c in wire.calls],
                         [('POST', '/v1/emails'), ('GET', '/v1/emails/' + PROVIDER_ID)])
        self.assertEqual(wire.calls[0][2], payload())
        self.assertEqual([r['phase'] for r in rows(self.ledger)],
                         ['intent', 'acknowledged-unverified', 'acknowledged', 'reconciled'])
        self.assertEqual(rows(self.ledger)[0]['payload_sha256'], digest(payload()))

    def test_unmarked_create_records_null_marker(self):
        self.assertIsNone(self.draft(Wire([response(BODY)]))['body_marker'])

    def test_failed_verification_keeps_id_and_get_reconciles(self):
        wrong = response(MARKER + BODY + 'changed')
        wrong['private_response_field'] = 'MUST_NOT_BE_PERSISTED'
        wire = Wire([wrong, response()])
        with self.assertRaisesRegex(Hold, 'did not round-trip exactly'):
            self.draft(wire)
        prior = rows(self.ledger)
        self.assertEqual([r['phase'] for r in prior], ['intent', 'acknowledged-unverified'])
        self.assertIs(prior[-1]['verified'], False)
        self.assertEqual(prior[-1]['observation']['id'], PROVIDER_ID)
        self.assertEqual(prior[-1]['observation']['body_marker'], 'plaintext-editor-mode')
        self.assertNotIn('MUST_NOT_BE_PERSISTED', self.ledger.read_text())
        self.assertEqual(self.draft(wire)['id'], PROVIDER_ID)
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET'])

    def test_repeated_reconciliation_holds_never_repost(self):
        wire = Wire([response('changed'), response('changed'), response()])
        for _ in range(2):
            with self.assertRaisesRegex(Hold, 'did not round-trip exactly'):
                self.draft(wire)
        self.assertEqual(self.draft(wire)['id'], PROVIDER_ID)
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET', 'GET'])

    def test_id_is_durable_under_lock_before_verification(self):
        def inspect(raw, expected):
            self.assertTrue((self.intents / 'buttondown-q01-lock/.lock').is_file())
            observation = rows(self.ledger)[-1]
            self.assertEqual(observation['phase'], 'acknowledged-unverified')
            self.assertEqual(observation['observation']['id'], PROVIDER_ID)
            self.assertIs(observation['verified'], False)
            return False
        with patch('pubharness.transport_b.buttondown_matches', side_effect=inspect):
            with self.assertRaises(Hold):
                self.draft(Wire([response()]))

    def test_response_without_id_still_holds_without_retry(self):
        raw = response()
        del raw['id']
        wire = Wire([raw])
        with self.assertRaises(Hold):
            self.draft(wire)
        self.assertEqual([r['phase'] for r in rows(self.ledger)], ['intent'])
        with self.assertRaisesRegex(Hold, 'C21: unknown create ID'):
            self.draft(wire)
        self.assertEqual([c[0] for c in wire.calls], ['POST'])

    def test_lost_response_still_holds_without_retry(self):
        wire = Wire([Ambiguous('mock lost response')])
        with self.assertRaises(Ambiguous):
            self.draft(wire)
        with self.assertRaisesRegex(Hold, 'C21: unknown create ID'):
            self.draft(wire)
        self.assertEqual([c[0] for c in wire.calls], ['POST'])

    def test_malformed_evidence_retains_id_only_fallback(self):
        wire = Wire([{**response(), 'archival_mode': {}}, response()])
        with self.assertRaises(Hold):
            self.draft(wire)
        observation = rows(self.ledger)[-1]['observation']
        self.assertEqual(observation['id'], PROVIDER_ID)
        self.assertEqual(observation['state'], 'unknown')
        self.assertNotIn('body_sha256', observation)
        self.assertEqual(self.draft(wire)['id'], PROVIDER_ID)
        self.assertEqual([c[0] for c in wire.calls], ['POST', 'GET'])

    def test_changed_payload_stays_held_without_transport(self):
        wire = Wire([response('changed')])
        with self.assertRaises(Hold):
            self.draft(wire)
        with self.assertRaisesRegex(Hold, 'changed payload'):
            self.draft(wire, BODY + 'changed request')
        self.assertEqual([c[0] for c in wire.calls], ['POST'])

    def test_other_fields_still_hold_create(self):
        for field, changed in changed_fields().items():
            with self.subTest(field=field):
                directory = self.intents / field
                with self.assertRaisesRegex(Hold, 'did not round-trip exactly'):
                    Buttondown(Wire([{**response(), field: changed}])).draft(
                        directory, 'buttondown-q01', payload()['subject'], BODY)

    def test_adopt_accepts_observed_shape_and_replay_is_get_only(self):
        args = self.adoption_args()
        wire = Wire([response(), response()])
        with patch('phase_b.http_for', return_value=wire):
            result = run(args)
        self.assertEqual(result['id'], PROVIDER_ID)
        self.assertEqual(result['body_marker'], 'plaintext-editor-mode')
        self.assertEqual(rows(self.ledger)[-1]['phase'], 'operator-adopted')
        self.assertEqual(self.draft(wire)['id'], PROVIDER_ID)
        self.assertEqual([c[0] for c in wire.calls], ['GET', 'GET'])

    def test_adopt_accepts_exact_unmarked_body(self):
        args = self.adoption_args()
        wire = Wire([response(BODY)])
        with patch('phase_b.http_for', return_value=wire):
            self.assertIsNone(run(args)['body_marker'])
        self.assertEqual([c[0] for c in wire.calls], ['GET'])

    def test_adopt_rejects_all_invalid_body_forms_without_writing_adoption(self):
        args = self.adoption_args()
        for body in invalid_bodies():
            with self.subTest(body=body):
                wire = Wire([response(body)])
                with patch('phase_b.http_for', return_value=wire):
                    with self.assertRaisesRegex(Hold, 'differs from original payload'):
                        run(args)
                self.assertEqual([c[0] for c in wire.calls], ['GET'])
                self.assertEqual([r['phase'] for r in rows(self.ledger)], ['intent'])

    def test_adopt_rejects_changes_to_other_five_fields(self):
        args = self.adoption_args()
        for field, changed in changed_fields().items():
            with self.subTest(field=field):
                wire = Wire([{**response(), field: changed}])
                with patch('phase_b.http_for', return_value=wire):
                    with self.assertRaisesRegex(Hold, 'differs from original payload'):
                        run(args)
                self.assertEqual([c[0] for c in wire.calls], ['GET'])
                self.assertEqual([r['phase'] for r in rows(self.ledger)], ['intent'])

    def test_adopt_wrong_provider_identity_stays_held(self):
        args = self.adoption_args()
        wire = Wire([{**response(), 'id': 'different-provider-id'}])
        with patch('phase_b.http_for', return_value=wire):
            with self.assertRaisesRegex(Hold, 'exact observed identity'):
                run(args)
        self.assertEqual([r['phase'] for r in rows(self.ledger)], ['intent'])

    def test_send_remains_blocked(self):
        wire = Wire([])
        with self.assertRaises(Hold):
            Buttondown(wire).send(PROVIDER_ID)
        self.assertEqual(wire.calls, [])
