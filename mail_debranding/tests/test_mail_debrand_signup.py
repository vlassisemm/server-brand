from urllib.parse import parse_qs, urlparse

from lxml import html

from odoo.tests import tagged

from odoo.addons.mail.tests.common import MailCase


@tagged("-at_install", "post_install")
class TestMailDebrandSignup(MailCase):
    def _has_module(self):
        module = self.env["ir.module.module"].search([("name", "=", "auth_signup")])
        self.assertTrue(module)
        return module.state == "installed"

    def test_debrand_auth_signup_set_password_email(self):
        if not self._has_module():
            self.skipTest("auth_signup is not installed")
        template = self.env.ref(
            "auth_signup.set_password_email",
        )
        self.assertIn("www.odoo.com", template.body_html)
        self.assertIn("Accept invitation", template.body_html)
        self.assertIn("to discover the tool", template.body_html)

        mail_id = template.send_mail(self.env.user.id)
        body = self.env["mail.mail"].browse(mail_id).body_html

        # The essential button is preserved
        self.assertIn("Accept invitation", body)
        # But at least part of the branding was removed
        self.assertNotIn("www.odoo.com", body)
        self.assertNotIn("to discover the tool", body)

    def test_password_reset_preserves_action_link(self):
        self._has_module()
        user = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Reset Recipient",
                    "login": "reset-recipient@example.com",
                    "email": "reset-recipient@example.com",
                    "active": True,
                }
            )
        )
        with self.mock_mail_gateway():
            user.action_reset_password()

        self.assertEqual(len(self._mails), 1)
        body = self._mails[0]["body"]
        self.assertIn("Reset Recipient", body)
        self.assertNotIn("Powered by", body)
        action_links = html.fromstring(body).xpath(
            '//a[normalize-space()="Change password"]'
        )
        self.assertEqual(len(action_links), 1)
        reset_url = urlparse(action_links[0].get("href"))
        self.assertEqual(reset_url.path, "/web/reset_password")
        self.assertTrue(parse_qs(reset_url.query).get("token"))
