"""One SMTP inbox channel, durable uncertain-send handling, private address."""
import os
import smtplib
import ssl
from email.message import EmailMessage
from .core import ROOT, Hold, append, digest, read_json, stamp, writable
from .transport_b import Intent
from .notices import format_notice


class SMTPInbox:
    name = 'email-inbox-SMTP'

    def __init__(self, directory, config_path, *, operator=None, allow_live=False, smtp_factory=None):
        if operator != 'Will' or not allow_live:
            raise Hold('Only Will launches inbox qualification')
        path = writable(config_path)
        if not path.is_relative_to((ROOT / 'local-config').resolve()):
            raise Hold('Inbox address belongs only in harness/local-config')
        self.config = read_json(path)
        self.directory, self.smtp_factory = writable(directory), smtp_factory or smtplib.SMTP
        c = self.config
        if set(c) != {'host', 'port', 'username', 'sender', 'recipient'} or c['port'] != 587 or c['host'] not in ('smtp.gmail.com', 'smtp-relay.brevo.com', 'smtp.resend.com'):
            raise Hold('Explicit approved STARTTLS SMTP config required')
        if any('\r' in c[k] or '\n' in c[k] or '@' not in c[k] for k in ('sender', 'recipient')):
            raise Hold('Invalid private inbox envelope')

    def deliver(self, alert, at):
        text = format_notice(alert)
        identity = digest(alert)
        c = self.config
        def submit():
            if 'RGR_SMTP_PASSWORD' not in os.environ:
                raise Hold('RGR_SMTP_PASSWORD missing')
            msg = EmailMessage()
            msg['From'], msg['To'] = c['sender'], c['recipient']
            msg['Subject'] = 'RGR qualification / operator alert'
            msg['Message-ID'] = '<rgr-' + identity + '@qualification.invalid>'
            msg.set_content(text)
            try:
                with self.smtp_factory(c['host'], c['port'], timeout=120) as smtp:
                    smtp.ehlo()
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.ehlo()
                    smtp.login(c['username'], os.environ['RGR_SMTP_PASSWORD'])
                    rejected = smtp.send_message(msg)
                    if rejected:
                        raise Hold('Inbox rejected; pending notice retained')
            except (smtplib.SMTPException, OSError):
                raise Hold('SMTP uncertain or rejected; inspect inbox before retry, no automatic resend') from None
            result = {'channel': self.name, 'provider_acknowledgement': 'accepted', 'human_receipt': 'unknown',
                      'delivered_at': stamp(at), 'alert_id': identity, 'real_email_sent': True}
            append(self.directory / 'smtp-receipts.jsonl', result)
            return result
        def reconcile(prior):
            ack = next((r['observation'] for r in prior if r.get('observation', {}).get('provider_acknowledgement') == 'accepted'), None)
            if not ack:
                raise Hold('SMTP has no idempotency guarantee; operator must reconcile uncertain send')
            return ack
        return Intent(self.directory / 'smtp-intents', identity, {'alert': alert, 'config': c}).run(submit, reconcile)
