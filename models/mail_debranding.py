import logging
import re

from lxml import etree, html
from markupsafe import Markup
from odoo import api, models

_logger = logging.getLogger(__name__)

_HTML_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")
_ODOO_LINK_RE = re.compile(r"<a\b[^>]*odoo\.com", re.IGNORECASE)
_DEV_ODOO_LINK_RE = re.compile(r"<a\b[^>]*dev\.odoo\.com", re.IGNORECASE)
_POWERED_PREFIX_RE = re.compile(r"(Powered\s+by|using)\s*$", re.IGNORECASE)
_ODOOBOT_TEXT_RE = re.compile(r"\bOdooBot\b", re.IGNORECASE)
_ODOOBOT_EMAIL_RE = re.compile(r"odoobot@example\.com", re.IGNORECASE)


class MailMail(models.Model):
    _inherit = "mail.mail"

    def _prepare_outgoing_body(self):
        body_html = super()._prepare_outgoing_body()
        if not body_html:
            return body_html
        cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
        if not cfg.get("debrand_mail", True):
            return body_html
        return self.env["mail.render.mixin"].debrand_email_html(
            body_html, to_keep=self.body
        )


class MailRenderMixin(models.AbstractModel):
    _inherit = "mail.render.mixin"

    @api.model
    def debrand_email_html(self, value, to_keep=None):
        """Safely replace or remove Odoo branding links in HTML email bodies.

        Fixes bugs from legacy mail_debranding:
        - Guards against plain-text / non-HTML strings so lxml never crashes or wraps text.
        - Preserves bytes / Markup return types and user-authored `to_keep` bodies.
        - Replaces `<a href="...odoo.com">Odoo</a>` with configurable Brand Name & URL
          when `powered_by_mode == 'replace'`, or removes cleanly when `'hide'`.
        """
        if not value:
            return value

        back_to_bytes = isinstance(value, bytes)
        back_to_markup = isinstance(value, Markup)
        text = value.decode("utf-8", errors="replace") if back_to_bytes else str(value)

        if len(text) < 20 or not _HTML_TAG_RE.search(text):
            return value

        cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
        if not cfg.get("debrand_mail", True):
            return value

        has_odoo_link = bool(_ODOO_LINK_RE.search(text)) and not bool(_DEV_ODOO_LINK_RE.search(text))
        has_odoobot = bool(
            cfg.get("debrand_bot", True)
            and (_ODOOBOT_TEXT_RE.search(text) or _ODOOBOT_EMAIL_RE.search(text))
        )
        if not has_odoo_link and not has_odoobot:
            return value

        brand_name = cfg["brand_name"]
        brand_url = cfg["brand_url"]
        mode = cfg["powered_by_mode"]
        bot_name = cfg.get("bot_name") or "SystemBot"
        bot_email = cfg.get("bot_email") or "systembot@localhost"

        keep_str = None
        placeholder = "<!--GW_DEBRAND_KEEP_BODY-->"
        working = text
        if to_keep:
            keep_str = to_keep.decode("utf-8", errors="replace") if isinstance(to_keep, bytes) else str(to_keep)
            if keep_str and keep_str in working:
                working = working.replace(keep_str, placeholder, 1)

        if has_odoo_link:
            try:
                tree = html.fromstring(working)
                odoo_anchors = tree.xpath('//a[contains(translate(@href, "ODOO.COM", "odoo.com"), "odoo.com")]')
                changed = False
                for elem in odoo_anchors:
                    href = (elem.get("href") or "").lower()
                    if "dev.odoo.com" in href:
                        continue
                    parent = elem.getparent()
                    if parent is None:
                        continue
                    changed = True
                    if mode == "replace":
                        elem.set("href", brand_url)
                        for child in list(elem):
                            elem.remove(child)
                        elem.text = brand_name
                    else:
                        previous = elem.getprevious()
                        if previous is not None:
                            if previous.tail:
                                previous.tail = _POWERED_PREFIX_RE.sub("", previous.tail).rstrip()
                        elif parent.text:
                            parent.text = _POWERED_PREFIX_RE.sub("", parent.text).rstrip()
                        parent.remove(elem)

                if changed:
                    working = etree.tostring(tree, method="html", encoding="unicode")
            except Exception as exc:
                _logger.warning("odoo_debranding: skipped HTML email link debranding due to parser error: %s", exc)

        if has_odoobot:
            working = _ODOOBOT_EMAIL_RE.sub(bot_email, working)
            working = _ODOOBOT_TEXT_RE.sub(bot_name, working)

        if keep_str and placeholder in working:
            working = working.replace(placeholder, keep_str, 1)
        text = working

        if back_to_bytes:
            return text.encode("utf-8")
        if back_to_markup:
            return Markup(text)
        return text

    # Backwards-compatible alias for any callers referencing legacy mail_debranding API
    def remove_href_odoo(self, value, to_keep=None):
        return self.debrand_email_html(value, to_keep=to_keep)

    @api.model
    def _render_template(
        self,
        template_src,
        model,
        res_ids,
        engine="inline_template",
        add_context=None,
        options=None,
    ):
        rendered = super()._render_template(
            template_src,
            model,
            res_ids,
            engine=engine,
            add_context=add_context,
            options=options,
        )
        cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
        if not cfg.get("debrand_mail", True):
            return rendered

        for key in res_ids:
            if key in rendered and rendered[key]:
                rendered[key] = self.debrand_email_html(rendered[key])
        return rendered
