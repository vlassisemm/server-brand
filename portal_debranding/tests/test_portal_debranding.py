"""Portal debranding tests.

Validates that this module removes Odoo branding from portal pages.
"""

# Copyright 2024 level4 (https://level4.es)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import html
from markupsafe import Markup

from odoo.tests import HttpCase, common, tagged


class TestPortalOdooDebranding(common.TransactionCase):
    def test_brand_promotion_hidden(self):
        """web.brand_promotion should render nothing after debranding.

        The view sets t-if="False" on the .o_brand_promotion container,
        so the whole block must be skipped at render time.
        """
        html = self.env["ir.ui.view"]._render_template("web.brand_promotion", values={})
        self.assertEqual(html.strip(), "", "Brand promotion block should be removed")

    def test_portal_record_sidebar_no_powered_by(self):
        """The 'Powered by Odoo' notice in portal sidebar must be removed."""
        html = self.env["ir.ui.view"]._render_template(
            "portal.portal_record_sidebar", values={"classes": ""}
        )
        self.assertNotIn("Powered by", html)
        self.assertNotIn("odoo.com?utm_medium=portal", html)

    def test_portal_record_sidebar_preserves_content(self):
        rendered = self.env["ir.ui.view"]._render_template(
            "portal.portal_record_sidebar",
            values={
                "classes": "",
                "title": "Invoice total",
                "entries": Markup('<a href="/my/orders/42">Open record</a>'),
            },
        )
        self.assertIn("Invoice total", rendered)
        self.assertTrue(
            html.fromstring(rendered).xpath('//div[contains(@class, "vr")]')
        )
        self.assertTrue(
            html.fromstring(rendered).xpath(
                '//a[@href="/my/orders/42" and text()="Open record"]'
            )
        )


@tagged("-at_install", "post_install")
class TestPortalDebrandingHttp(HttpCase):
    def test_login_preserves_form_without_branding(self):
        response = self.url_open("/web/login?login=portal-debranding@example.com")
        self.assertEqual(response.status_code, 200)
        page = html.fromstring(response.content)
        self.assertTrue(
            page.xpath('//form[@action="/web/login"]//input[@name="password"]')
        )
        self.assertFalse(
            page.xpath(
                '//a[contains(@href, "odoo.com")'
                ' and contains(@href, "utm_medium=auth")]'
            )
        )
