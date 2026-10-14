# Copyright 2017 Tecnativa - Pedro M. Baeza
# Copyright 2020 Onestein - Andrea Stirpe
# Copyright 2021-22 Sodexis
# Copyright 2021 Tecnativa - João Marques
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from lxml import html

from odoo.tests import common


class TestMailDebrand(common.TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.mail = cls.env["mail.mail"].create(
            {
                "email_from": "customer@example.com",
                "subject": "Hello",
                "email_to": "contact@example.com",
                "reply_to": "contact@example.com",
            }
        )
        lang_nl = cls.env.ref("base.lang_nl")
        if not lang_nl.active:
            lang_nl.action_unarchive()

    def test_debrand_binary_value(self):
        """
        Regression test: ensure binary input is gracefully handled
        """
        try:
            self.env["mail.template"].remove_href_odoo(
                b"Binary value with more than 20 characters"
            )
        except TypeError:
            self.fail("Debranding binary string raised TypeError")

    def _test_debrand_by_lang(self, template_ref, lang, term):
        body = self.env["ir.qweb"]._render(
            template_ref,
            {
                "message": self.mail,
                "company": self.env.company,
                "email_notification_force_footer": True,
            },
            lang=lang.code,
            minimal_qcontext=True,
        )
        self.assertIn(term, body)
        body_cleaned = self.env["mail.render.mixin"].remove_href_odoo(body)
        self.assertNotIn(term, body_cleaned)

    def test_default_debrand(self):
        self._test_debrand_by_lang(
            "mail.mail_notification_layout",
            self.env.ref("base.lang_en"),
            "Powered by",
        )

    def test_default_debrand_translated(self):
        self._test_debrand_by_lang(
            "mail.mail_notification_layout",
            self.env.ref("base.lang_nl"),
            "Aangeboden door",
        )

    def test_light_debrand(self):
        self._test_debrand_by_lang(
            "mail.mail_notification_light",
            self.env.ref("base.lang_en"),
            "Powered by",
        )

    def test_light_debrand_translated(self):
        self._test_debrand_by_lang(
            "mail.mail_notification_light",
            self.env.ref("base.lang_nl"),
            "Aangeboden door",
        )

    def test_body_intact(self):
        """The message body should never be changed"""
        MailMessage = self.env["mail.mail"]
        original_body = (
            "<p>And if I send odoo.example.com<br><br>And odoo.com"
            '<br><br>And <a target="_blank" rel="noreferrer noopener" '
            'href="https://odoo.com">https://odoo.com</a><br><br>And '
            '<a target="_blank" rel="noreferrer noopener" '
            'href="https://odoo.example.com">https://odoo.example.com</a></p>'
        )
        email_values = {
            "email_from": "customer@example.com",
            "subject": "Hello",
            "email_to": "contact@example.com",
            "reply_to": "contact@example.com",
            "body": original_body,
            "body_html": (
                "\n<div>\n\n\n<div><p>And if I send odoo.example.com<br><br>"
                'And odoo.com<br><br>And <a target="_blank" '
                'rel="noreferrer noopener" href="https://odoo.com">'
                'https://odoo.com</a><br><br>And <a target="_blank" '
                'rel="noreferrer noopener" href="https://odoo.example.com">'
                "https://odoo.example.com</a></p></div>\n\n"
                '<div style="font-size: 13px;"><span data-o-mail-quote="1">-- '
                '<br data-o-mail-quote="1">\nAdministrator</span></div>\n'
                '<p style="color: #555555; margin-top:32px;">\n    Sent\n    '
                '<span>\n    by\n    <a style="text-decoration:none; '
                'color: #875A7B;" href="http://www.example.com">\n        '
                "<span>YourCompany</span>\n    </a>\n    \n    </span>\n    "
                'using\n    <a target="_blank" '
                'href="https://www.odoo.com?utm_source=db&amp;utm_medium=email"'
                ' style="text-decoration:none; color: #875A7B;">Odoo'
                "</a>.\n</p>\n</div>\n        "
            ),
        }
        # No exception expected
        message = MailMessage.create(email_values)
        self.assertTrue(original_body in message._prepare_outgoing_body())

    def test_body_link_preserved_with_transformed_mention(self):
        original_body = (
            '<p>Hello <a class="o_mail_redirect" '
            'href="https://example.com/odoo/contacts/42" '
            'data-oe-model="res.partner" data-oe-id="42">A contact</a>. '
            'See <a href="https://odoo.com">Requested link</a>.</p>'
        )
        self._assert_body_link_preserved(original_body)

    def test_body_link_preserved_with_multiple_paragraphs(self):
        self._assert_body_link_preserved(
            '<p>Hello <a class="o_mail_redirect" '
            'href="https://example.com/odoo/contacts/42">A contact</a>.</p>'
            '<p>See <a href="https://odoo.com">Requested link</a>.</p>'
        )

    def test_body_link_preserved_inside_authored_div(self):
        rendered = self._assert_body_link_preserved(
            '<div class="user-content"><p>Hello <a class="o_mail_redirect" '
            'href="https://example.com/odoo/contacts/42">A contact</a>.</p>'
            '<p>See <a href="https://odoo.com">Requested link</a>.</p></div>'
        )
        self.assertTrue(rendered.xpath('//div[@class="user-content"]'))

    def test_body_link_preserved_with_mention_in_signature(self):
        self._assert_body_link_preserved(
            '<p>See&nbsp;<a href="https://odoo.com">Requested link</a>.</p>',
            signature=(
                '<p>Signed by <a class="o_mail_redirect" '
                'href="https://example.com/odoo/contacts/42">A contact</a>.</p>'
            ),
        )

    def test_body_link_preserved_with_entities_without_mentions(self):
        self._assert_body_link_preserved(
            '<p>See&nbsp;<a href="https://odoo.com">Requested link</a>.</p>'
        )

    def _assert_body_link_preserved(self, original_body, signature=""):
        message = self.mail.copy(
            {
                "body": original_body,
                "body_html": (
                    f'<div><div style="font-size:13px;">{original_body}</div>'
                    f"{signature}"
                    '<p>Powered by <a href="https://www.odoo.com?utm_medium=email">'
                    "Odoo</a></p></div>"
                ),
            }
        )
        rendered = html.fromstring(message._prepare_outgoing_body())
        self.assertTrue(
            rendered.xpath('//a[@href="https://odoo.com" and text()="Requested link"]')
        )
        self.assertFalse(rendered.xpath('//a[contains(@href, "utm_medium=email")]'))
        self.assertFalse(
            rendered.xpath('//a[@href="https://example.com/odoo/contacts/42"]')
        )
        return rendered
