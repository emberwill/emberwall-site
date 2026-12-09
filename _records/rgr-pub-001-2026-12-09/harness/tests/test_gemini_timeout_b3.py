"""Offline B3 transport-scope and single-use prospective recovery regressions."""
from contextlib import nullcontext
from copy import deepcopy
import os
from types import SimpleNamespace
from unittest.mock import patch

from test_b2 import B2Fixture, Wire
from pubharness.core import ROOT, Hold, digest, file_hash, read_json, rows, stamp, write_json
from pubharness.gemini_b2 import (B3_AMENDMENT, B3_RULING_ID, build_request,
                                role_pin, safe_context)
from pubharness.inbox_b import SMTPInbox
from pubharness.transport_b import (ALL_SUBSCRIBERS_FILTERS, Ambiguous, HTTP,
                                    GEMINI_EXECUTOR_TIMEOUT_SECONDS)


class TimeoutScopeTests(B2Fixture):
    def test_only_generate_content_post_uses_600_seconds(self):
        body, _, _ = build_request(self.projected, self.config())
        email = {'subject': 'test', 'body': 'test', 'slug': 'rgr-qual-test', 'status': 'draft',
                 'archival_mode': 'disabled', 'filters': ALL_SUBSCRIBERS_FILTERS}
        cases = [
            ('https://generativelanguage.googleapis.com', 'POST',
             '/v1beta/models/gemini-4-neon:generateContent', body, 600),
            ('https://generativelanguage.googleapis.com', 'GET', '/v1beta/models?pageSize=1000', None, 120),
            ('https://sandbox.zenodo.org', 'POST', '/api/deposit/depositions', {'metadata': {}}, 120),
            ('https://zenodo.org', 'GET', '/api/records/123', None, 120),
            ('https://api.buttondown.com', 'POST', '/v1/emails', email, 120),
            ('https://api.mistral.ai', 'POST', '/v1/chat/completions', {'messages': []}, 120),
            ('https://api.mistral.ai', 'GET', '/v1/models', None, 120),
            ('http://127.0.0.1:11434', 'POST', '/api/chat', {'stream': False}, 120),
        ]
        self.assertEqual(GEMINI_EXECUTOR_TIMEOUT_SECONDS, 600)
        for base, method, path, data, expected in cases:
            with self.subTest(base=base, path=path):
                timeouts = []
                class Opener:
                    def open(self, req, **kwargs):
                        timeouts.append(kwargs['timeout'])
                        return nullcontext(SimpleNamespace(read=lambda n: b'{}'))
                key = 'GEMINI_API_KEY' if 'googleapis' in base else None
                http = HTTP(base, operator='Will', allow_live=True, key=key)
                http.opener = Opener()
                with patch.dict(os.environ, {'GEMINI_API_KEY': 'FAKE_TEST_ONLY'}):
                    http.request(method, path, data)
                self.assertEqual(timeouts, [expected])

    def test_smtp_remains_120_seconds_without_reading_local_config(self):
        captured = []
        class SMTP:
            def __init__(self, *args, **kwargs): captured.append(kwargs['timeout'])
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def ehlo(self): pass
            def starttls(self, **kwargs): pass
            def login(self, *args): pass
            def send_message(self, message): return {}
        config = {'host': 'smtp.gmail.com', 'port': 587, 'username': 'test@example.invalid',
                  'sender': 'test@example.invalid', 'recipient': 'test@example.invalid'}
        with patch('pubharness.inbox_b.read_json', return_value=config), \
             patch('pubharness.inbox_b.format_notice', return_value='Mock notice'), \
             patch.dict(os.environ, {'RGR_SMTP_PASSWORD': 'FAKE_TEST_ONLY'}):
            inbox = SMTPInbox(self.d/'smtp', ROOT/'local-config/not-read.json',
                              operator='Will', allow_live=True, smtp_factory=SMTP)
            inbox.deliver({'incident': 'mock'}, None)
        self.assertEqual(captured, [120])

    def test_timeout_does_not_change_role_pin_sampling_or_output_limit(self):
        config = self.config()
        original = deepcopy(config)
        pin = role_pin(config)
        body, _, _ = build_request(self.projected, config)
        self.assertEqual(config, original)
        self.assertEqual(pin['settings'], 'gemini-api-b2/config-sha256:' + digest(original))
        self.assertEqual(body['generationConfig']['thinkingConfig']['thinkingLevel'], 'HIGH')
        self.assertEqual(body['generationConfig']['maxOutputTokens'], original['max_output_tokens'])
        self.assertEqual((body['generationConfig']['temperature'], body['generationConfig']['topP'],
                          body['generationConfig']['topK'], body['generationConfig']['seed']),
                         (original['temperature'], original['top_p'], original['top_k'], original['seed']))
        self.assertNotIn('timeout', config)


class RecoveryTests(B2Fixture):
    def seed_uncertain_initial(self):
        wire = Wire([Ambiguous('mock response lost')])
        ledger = self.budget()
        executor = self.executor(wire, ledger=ledger)
        with self.assertRaises(Ambiguous):
            executor.call('initial', self.projected)
        return executor, wire, ledger

    def authorize(self, executor):
        hold = executor.state/'executor-hold.json'
        job_digest = digest(safe_context(self.projected))
        body, _, _ = build_request(self.projected, self.config())
        ruling = {'kind': 'B3_SINGLE_PROSPECTIVE_INITIAL_RECOVERY', 'ruling_id': B3_RULING_ID,
            'principal': 'Will', 'adoption_words': 'B3 adopted', 'adopted_at': stamp(),
            'amendment_file': B3_AMENDMENT.relative_to(ROOT.parent).as_posix(),
            'amendment_sha256': file_hash(B3_AMENDMENT),
            'hold_file': hold.relative_to(ROOT).as_posix(), 'hold_sha256': file_hash(hold),
            'action_id': 'initial', 'job_digest': job_digest,
            'original_job_sha256': file_hash(executor.state/'jobs'/(job_digest+'.jsonl')),
            'request_sha256': digest(body), 'configuration_sha256': digest(self.config()),
            'executor_directory': executor.directory.relative_to(ROOT).as_posix(),
            'authorized_extra_initial_attempts': 1}
        path = executor.state/'rulings'/(B3_RULING_ID+'.json')
        write_json(path, ruling, exclusive=True)
        return path, ruling

    def test_hold_without_ruling_still_blocks(self):
        executor, wire, ledger = self.seed_uncertain_initial()
        charged = ledger.spent()
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 1)
        self.assertEqual(ledger.spent(), charged)

    def test_wrong_hold_hash_does_not_release(self):
        executor, wire, ledger = self.seed_uncertain_initial()
        path, ruling = self.authorize(executor)
        ruling['hold_sha256'] = '0'*64
        write_json(path, ruling)
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 1)
        self.assertEqual(len(rows(ledger.path)), 1)

    def test_each_ruling_binding_and_exact_one_limit_is_required(self):
        executor, wire, ledger = self.seed_uncertain_initial()
        path, original = self.authorize(executor)
        changes = {'principal': 'Someone Else', 'adoption_words': 'pending',
            'amendment_sha256': '0'*64, 'job_digest': '0'*64, 'original_job_sha256': '0'*64,
            'request_sha256': '0'*64, 'configuration_sha256': '0'*64,
            'executor_directory': 'work/different-executor', 'authorized_extra_initial_attempts': 2,
            'action_id': 'other', 'adopted_at': '2000-01-01T00:00:00Z'}
        for key, value in changes.items():
            with self.subTest(key=key):
                write_json(path, {**original, key: value})
                with self.assertRaises(Hold): executor.call('initial', self.projected)
                self.assertEqual(len(wire.calls), 1)
                self.assertEqual(len(rows(ledger.path)), 1)

    def test_malformed_ruling_holds_without_a_call(self):
        executor, wire, _ = self.seed_uncertain_initial()
        path, ruling = self.authorize(executor)
        for malformed in ([], {**ruling, 'adopted_at': 'bad timestamp'},
                          {**ruling, 'authorized_extra_initial_attempts': True}):
            with self.subTest(malformed=type(malformed).__name__):
                write_json(path, malformed)
                with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 1)

    def test_ruling_permits_one_submission_and_second_attempt_holds(self):
        executor, wire, ledger = self.seed_uncertain_initial()
        self.authorize(executor)
        hold_hash = file_hash(executor.state/'executor-hold.json')
        old_intent_hash = file_hash(executor.directory/'intents/initial.jsonl')
        wire.responses = [self.response()]
        result = executor.call('initial', self.projected)
        self.assertEqual(result['reported_model_version'], 'gemini-4-neon-20261118')
        self.assertEqual(len(wire.calls), 2)
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        with self.assertRaises(Hold): executor.call('different-id', self.projected)
        self.assertEqual(len(wire.calls), 2)
        self.assertEqual(len(rows(ledger.path)), 2)
        self.assertEqual(file_hash(executor.state/'executor-hold.json'), hold_hash)
        self.assertEqual(file_hash(executor.directory/'intents/initial.jsonl'), old_intent_hash)
        self.assertTrue((executor.directory/'intents'/B3_RULING_ID/'initial.jsonl').is_file())
        self.assertEqual(read_json(result['handoff'])['provenance']['transport_attempts'][0]['attempt'], 2)

    def test_new_hold_even_before_use_blocks_the_old_ruling(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        write_json(executor.state/'executor-hold-followup.json',
                   {'at': stamp(), 'action_id': 'initial', 'reason': 'new hold'}, exclusive=True)
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 1)

    def test_second_timeout_preserves_old_hold_and_blocks_again(self):
        executor, wire, ledger = self.seed_uncertain_initial()
        self.authorize(executor)
        old_hash = file_hash(executor.state/'executor-hold.json')
        wire.responses = [Ambiguous('mock second timeout')]
        with self.assertRaises(Ambiguous): executor.call('initial', self.projected)
        self.assertTrue((executor.state/'executor-hold-followup.json').is_file())
        self.assertEqual(file_hash(executor.state/'executor-hold.json'), old_hash)
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 2)
        self.assertEqual(len(rows(ledger.path)), 2)

    def test_missing_reported_version_creates_new_hold_without_overwriting_old(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        old_hash = file_hash(executor.state/'executor-hold.json')
        wire.responses = [self.response(version=None)]
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        followup = read_json(executor.state/'executor-hold-followup.json')
        self.assertEqual(followup['reason'], 'missing-or-changed-reported-model-version')
        self.assertEqual(file_hash(executor.state/'executor-hold.json'), old_hash)
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 2)

    def test_original_charge_retained_and_new_reservation_and_use_precede_submission(self):
        executor, wire, ledger = self.seed_uncertain_initial()
        self.authorize(executor)
        original_charge = rows(ledger.path)[0]
        charged = ledger.spent()
        wire.responses = [self.response()]
        original_request = wire.request
        def observed(method, path, body):
            self.assertGreater(ledger.spent(), charged)
            self.assertEqual(rows(ledger.path)[0], original_charge)
            self.assertEqual(rows(ledger.path)[-1]['action_id'], 'gemini-b2:initial:'+B3_RULING_ID)
            used = read_json(executor.state/'rulings'/(B3_RULING_ID+'-used.json'))
            self.assertEqual(used['job_digest'], digest(safe_context(self.projected)))
            self.assertEqual(rows(executor.directory/'attempts.jsonl')[-1]['attempt'], 2)
            return original_request(method, path, body)
        wire.request = observed
        executor.call('initial', self.projected)
        self.assertEqual(rows(ledger.path)[0], original_charge)

    def test_budget_denial_never_submits_or_consumes_ruling(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        class NoBudget:
            def reserve(self, *args): raise Hold('budget denied')
        executor.ledger = NoBudget()
        with self.assertRaisesRegex(Hold, 'budget denied'): executor.call('initial', self.projected)
        self.assertFalse((executor.state/'rulings'/(B3_RULING_ID+'-used.json')).exists())
        self.assertEqual(len(wire.calls), 1)

    def test_changed_fixed_input_job_cannot_use_ruling(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        with self.assertRaises(Hold): executor.call('initial', self.changed_context())
        self.assertEqual(len(wire.calls), 1)

    def test_changed_config_cannot_use_ruling(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        executor.config = {**self.config(), 'temperature': 0.5}
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 1)

    def test_repair_is_not_authorized_as_the_one_extra_initial(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        repair = {'failed_checks': [{'check_id': 'C28'}], 'initial_payloads': {}}
        with self.assertRaises(Hold): executor.call('initial', self.projected, repair=repair)
        self.assertEqual(len(wire.calls), 1)

    def test_changed_original_job_ledger_does_not_release(self):
        executor, wire, _ = self.seed_uncertain_initial()
        self.authorize(executor)
        job = executor.state/'jobs'/(digest(safe_context(self.projected))+'.jsonl')
        with job.open('a', encoding='utf-8') as stream: stream.write('\n')
        with self.assertRaises(Hold): executor.call('initial', self.projected)
        self.assertEqual(len(wire.calls), 1)

    def test_ruling_never_resets_an_unheld_job_cap(self):
        wire = Wire([self.response()])
        executor = self.executor(wire)
        executor.call('initial', self.projected)
        with self.assertRaises(Hold): executor.call('different-id', self.projected)
        self.assertEqual(len(wire.calls), 1)
