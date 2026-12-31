import os

from odoo import api, fields, models

from .bot_debranding import (
    compute_company_bot_email,
    compute_company_bot_initials,
    compute_company_bot_name,
)

DEFAULT_BRAND_NAME = "Guidasworld"
DEFAULT_BRAND_URL = "https://guidasworld.com"


def _str_to_bool(val, default=False):
    if val is None or val == "":
        return default
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("1", "true", "yes", "on")


class IrConfigParameter(models.Model):
    _inherit = "ir.config_parameter"

    @api.model
    def get_debrand_config(self):
        """Return normalized debranding configuration dictionary for templates & JS."""
        icp = self.sudo()
        brand_name = (
            (icp.get_param("odoo_debranding.brand_name") or "").strip()
            or (os.environ.get("DEBRAND_NAME") or "").strip()
            or DEFAULT_BRAND_NAME
        )
        brand_url = (
            (icp.get_param("odoo_debranding.brand_url") or "").strip()
            or (os.environ.get("DEBRAND_URL") or "").strip()
            or DEFAULT_BRAND_URL
        )
        mode = (icp.get_param("odoo_debranding.powered_by_mode") or "replace").strip().lower()
        if mode not in ("replace", "hide"):
            mode = "replace"

        bot_initials_override = (
            (icp.get_param("odoo_debranding.bot_initials") or "").strip()
            or (os.environ.get("DEBRAND_BOT_INITIALS") or "").strip()
        )
        main_company = self.env["res.company"].sudo()._get_debrand_main_company()
        company_name = (main_company.name if main_company else "") or brand_name
        resolved_initials = compute_company_bot_initials(company_name, override=bot_initials_override)
        bot_name = compute_company_bot_name(company_name, override=bot_initials_override)
        bot_email = compute_company_bot_email(
            main_company, resolved_initials, env=self.env, brand_url=brand_url
        )

        return {
            "brand_name": brand_name,
            "brand_url": brand_url,
            "powered_by_mode": mode,
            "disable_odoo_online": _str_to_bool(
                icp.get_param("odoo_debranding.disable_odoo_online", default=None), default=True
            ),
            "debrand_mail": _str_to_bool(
                icp.get_param("odoo_debranding.debrand_mail", default=None), default=True
            ),
            "debrand_pos": _str_to_bool(
                icp.get_param("odoo_debranding.debrand_pos", default=None), default=True
            ),
            "debrand_bot": _str_to_bool(
                icp.get_param("odoo_debranding.debrand_bot", default=None), default=True
            ),
            "bot_initials": bot_initials_override,
            "bot_sync_avatar": _str_to_bool(
                icp.get_param("odoo_debranding.bot_sync_avatar", default=None), default=True
            ),
            "bot_name": bot_name,
            "bot_email": bot_email,
            "remove_enterprise": _str_to_bool(
                icp.get_param("odoo_debranding.remove_enterprise", default=None), default=True
            ),
        }


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        try:
            cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
            company_name = (self.env.company.name or cfg["brand_name"]).strip()
            info["debrand_config"] = {
                **cfg,
                "company_name": company_name,
            }
        except Exception:
            pass
        return info


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    debrand_name = fields.Char(
        string="Brand Name",
        default=DEFAULT_BRAND_NAME,
        config_parameter="odoo_debranding.brand_name",
        help="Brand name used in 'Powered by <Brand Name>' across POS, Emails, Portal, and Website.",
    )
    debrand_url = fields.Char(
        string="Brand Website URL",
        default=DEFAULT_BRAND_URL,
        config_parameter="odoo_debranding.brand_url",
        help="Target URL when clickable 'Powered by' links are rendered.",
    )
    debrand_powered_by_mode = fields.Selection(
        selection=[
            ("replace", "Replace with Brand Name (e.g. Powered by Guidasworld)"),
            ("hide", "Hide 'Powered by' Completely"),
        ],
        string="Powered-By Display Mode",
        default="replace",
        required=True,
        config_parameter="odoo_debranding.powered_by_mode",
    )
    debrand_disable_odoo_online = fields.Boolean(
        string="Disable Odoo Online Bindings",
        default=True,
        config_parameter="odoo_debranding.disable_odoo_online",
        help="Suppresses Community warranty pings and hides Odoo Documentation/Support/Account links.",
    )
    debrand_mail = fields.Boolean(
        string="Debrand Outgoing Emails",
        default=True,
        config_parameter="odoo_debranding.debrand_mail",
        help="Replaces or removes 'Powered by Odoo' and odoo.com links in outgoing emails and templates.",
    )
    debrand_pos = fields.Boolean(
        string="Debrand Point of Sale",
        default=True,
        config_parameter="odoo_debranding.debrand_pos",
        help="Replaces 'Powered by Odoo' on POS receipts and Customer Display, and uses '<Company Name> POS' as the browser title.",
    )
    debrand_bot = fields.Boolean(
        string="Debrand System Bot (<Company Initials>Bot)",
        default=True,
        config_parameter="odoo_debranding.debrand_bot",
        help="Renames OdooBot to <Company Initials>Bot, replaces odoobot@example.com, and debrands bot replies & emails.",
    )
    debrand_bot_initials = fields.Char(
        string="Custom Bot Initials Override",
        default="",
        config_parameter="odoo_debranding.bot_initials",
        help="Optional override for automatic company initials (e.g. 'GW' -> 'GWBot'). Leave blank to auto-derive from the main company name.",
    )
    debrand_bot_sync_avatar = fields.Boolean(
        string="Sync Branded Bot Avatar",
        default=True,
        config_parameter="odoo_debranding.bot_sync_avatar",
        help="Replaces Odoo's purple robot icon with a clean monogram badge matching your company initials and brand color.",
    )
    debrand_bot_name_preview = fields.Char(
        string="Resolved System Bot Name",
        compute="_compute_debrand_bot_name_preview",
        readonly=True,
    )
    debrand_remove_enterprise = fields.Boolean(
        string="Remove Odoo Enterprise Upsells",
        default=True,
        config_parameter="odoo_debranding.remove_enterprise",
        help="Enabled by default. Hides Enterprise 'to_buy' apps, payment providers, and upgrade settings.",
    )

    @api.depends("debrand_bot_initials", "debrand_name")
    def _compute_debrand_bot_name_preview(self):
        main_company = self.env["res.company"].sudo()._get_debrand_main_company()
        for rec in self:
            company_name = (main_company.name if main_company else "") or rec.debrand_name or DEFAULT_BRAND_NAME
            rec.debrand_bot_name_preview = compute_company_bot_name(
                company_name, override=(rec.debrand_bot_initials or "").strip()
            )

    def action_sync_debrand_bot(self):
        self.set_values()
        self.env["res.company"].sudo()._sync_debrand_bot_partner()
        return {"type": "ir.actions.client", "tag": "reload"}

    def set_values(self):
        res = super().set_values()
        self.env["res.company"].sudo()._sync_debrand_bot_partner()
        self.env.registry.clear_cache("templates")
        return res
