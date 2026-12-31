from lxml import etree
from odoo import api, models


class IrModuleModule(models.Model):
    _inherit = "ir.module.module"

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None, **kwargs):
        cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
        if cfg.get("remove_enterprise", True) and not self.env.context.get("skip_debrand_enterprise_filter"):
            domain = list(domain or []) + [("to_buy", "=", False)]
        return super()._search(domain, offset=offset, limit=limit, order=order, **kwargs)


class PaymentProvider(models.Model):
    _inherit = "payment.provider"

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None, **kwargs):
        if "module_to_buy" in self._fields:
            cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
            if cfg.get("remove_enterprise", True) and not self.env.context.get("skip_debrand_enterprise_filter"):
                domain = list(domain or []) + [("module_to_buy", "=", False)]
        return super()._search(domain, offset=offset, limit=limit, order=order, **kwargs)


class ResConfigSettingsEnterpriseDebrand(models.TransientModel):
    _inherit = "res.config.settings"

    @api.model
    def get_views(self, views, options=None):
        ret_val = super().get_views(views, options)
        cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
        if not cfg.get("remove_enterprise", True):
            return ret_val

        form_meta = (ret_val.get("views") or {}).get("form")
        if not form_meta or not form_meta.get("id") or not form_meta.get("arch"):
            return ret_val

        form_view = self.env["ir.ui.view"].sudo().browse(form_meta["id"])
        if form_view.xml_id != "base.res_config_settings_view_form":
            return ret_val

        doc = etree.XML(form_meta["arch"])
        for item in doc.xpath("//setting[field[@widget='upgrade_boolean']]"):
            existing_cls = item.attrib.get("class", "")
            if "d-none" not in existing_cls.split():
                item.attrib["class"] = f"{existing_cls} d-none".strip()

        for block in doc.xpath("//block"):
            visible_settings = block.xpath(
                "setting[not(contains(concat(' ', normalize-space(@class), ' '), ' d-none ')) and not(@invisible='1')]"
            )
            if not visible_settings and block.xpath("setting"):
                block.attrib.pop("title", None)
                block.attrib.pop("tip", None)
                existing_cls = block.attrib.get("class", "")
                if "d-none" not in existing_cls.split():
                    block.attrib["class"] = f"{existing_cls} d-none".strip()

        form_meta["arch"] = etree.tostring(doc, encoding="unicode")
        return ret_val
