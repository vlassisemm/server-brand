# Copyright 2019 O4SB - Graeme Gellatly
# Copyright 2019 Tecnativa - Ernesto Tejeda
# Copyright 2020 Onestein - Andrea Stirpe
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from lxml import html

from odoo import models


class MailMail(models.AbstractModel):
    _inherit = "mail.mail"

    def _prepare_outgoing_body(self):
        body_html = super()._prepare_outgoing_body()
        render_mixin = self.env["mail.render.mixin"]
        source_html = self.body_html or ""
        body_to_keep = self.body or ""
        if self._transform_mention_links_for_email(source_html) != source_html:
            # Unwrap only our own div, preserving authored divs and HTML fragments.
            wrapped = self._transform_mention_links_for_email(
                f"<div>{body_to_keep}</div>"
            )
            wrapped = html.tostring(
                html.fromstring(wrapped), encoding="unicode", method="html"
            )
            body_to_keep = wrapped.removeprefix("<div>").removesuffix("</div>")
        body_to_keep = render_mixin._replace_local_links(body_to_keep)
        return render_mixin.remove_href_odoo(body_html or "", to_keep=body_to_keep)
