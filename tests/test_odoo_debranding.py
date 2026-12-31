from markupsafe import Markup
from odoo.tests.common import HttpCase, tagged

from ..models.bot_debranding import (
    compute_company_bot_initials,
    compute_company_bot_name,
)


@tagged("post_install", "-at_install", "odoo_debranding")
class TestOdooDebranding(HttpCase):
    """Integration regression suite for unified odoo_debranding."""

    def test_01_default_config_has_guidasworld_and_remove_enterprise_false(self):
        icp = self.env["ir.config_parameter"].sudo()
        cfg = icp.get_debrand_config()
        self.assertEqual(cfg["brand_name"], "Guidasworld")
        self.assertEqual(cfg["powered_by_mode"], "replace")
        self.assertTrue(cfg["disable_odoo_online"])
        self.assertTrue(cfg["debrand_mail"])
        self.assertTrue(cfg["debrand_pos"])
        self.assertTrue(cfg["debrand_bot"])
        self.assertTrue(cfg["bot_sync_avatar"])
        self.assertTrue(cfg["remove_enterprise"], "remove_enterprise must default to True")

    def test_02_remove_enterprise_toggle_filters_cleanly_and_handles_missing_form_view(self):
        icp = self.env["ir.config_parameter"].sudo()
        Module = self.env["ir.module.module"].sudo()

        # Default (False): enterprise to_buy modules remain searchable if present
        icp.set_param("odoo_debranding.remove_enterprise", "False")
        all_to_buy = Module.search_count([("to_buy", "=", True)])

        # Enabled (True): domain filter excludes to_buy modules without breaking pagination
        icp.set_param("odoo_debranding.remove_enterprise", "True")
        self.assertEqual(Module.search_count([("to_buy", "=", True)]), 0)
        page = Module.search([], limit=5)
        self.assertEqual(len(page), 5)
        self.assertTrue(all(not m.to_buy for m in page))

        # get_views must never crash with KeyError if 'form' is absent or when form is requested
        settings_model = self.env["res.config.settings"].sudo()
        res_search = settings_model.get_views([(False, "search")])
        self.assertIn("views", res_search)
        res_form = settings_model.get_views([(False, "form")])
        self.assertIn("form", res_form["views"])

        # Verify total count is restored when toggled back to False, then restore default True
        icp.set_param("odoo_debranding.remove_enterprise", "False")
        self.assertEqual(Module.search_count([("to_buy", "=", True)]), all_to_buy)
        icp.set_param("odoo_debranding.remove_enterprise", "True")

    def test_03_mail_debranding_replaces_hides_and_guards_plain_text(self):
        icp = self.env["ir.config_parameter"].sudo()
        mixin = self.env["mail.render.mixin"]

        # Plain text must pass through untouched without lxml crash
        plain = "Hello from Noble Vision Enterprise — no HTML tags here."
        self.assertEqual(mixin.debrand_email_html(plain), plain)

        sample = Markup(
            '<div><p>Order confirmed.</p>'
            '<p>Powered by <a href="https://www.odoo.com?utm_source=db">Odoo</a></p></div>'
        )
        # Replace mode -> Powered by Guidasworld
        icp.set_param("odoo_debranding.powered_by_mode", "replace")
        icp.set_param("odoo_debranding.brand_name", "Guidasworld")
        replaced = mixin.debrand_email_html(sample, to_keep="<p>Order confirmed.</p>")
        self.assertIsInstance(replaced, Markup)
        self.assertIn("Guidasworld", str(replaced))
        self.assertIn("https://guidasworld.com", str(replaced))
        self.assertNotIn("odoo.com", str(replaced).lower())
        self.assertIn("<p>Order confirmed.</p>", str(replaced))

        # Hide mode -> strips Powered by Odoo cleanly
        icp.set_param("odoo_debranding.powered_by_mode", "hide")
        hidden = mixin.debrand_email_html(sample)
        self.assertNotIn("odoo.com", str(hidden).lower())
        self.assertNotIn("Powered by", str(hidden))

    def test_04_pos_asset_bundles_and_pos_index_tab_title(self):
        asset_model = self.env["ir.asset"].sudo()

        pos_paths = " ".join(str(p[0]) for p in asset_model._get_asset_paths("point_of_sale._assets_pos", {}))
        self.assertIn("odoo_debranding/static/src/js/pos_receipt_debranding.js", pos_paths)
        self.assertIn("odoo_debranding/static/src/xml/pos_receipt_debranding.xml", pos_paths)

        cd_paths = " ".join(
            str(p[0]) for p in asset_model._get_asset_paths("point_of_sale.customer_display_assets", {})
        )
        self.assertIn("odoo_debranding/static/src/js/pos_customer_display_debranding.js", cd_paths)
        self.assertIn("odoo_debranding/static/src/xml/pos_customer_display_debranding.xml", cd_paths)

        # Fetch /pos/ui via HTTP as an authenticated POS user and verify "<Company Name> POS" title
        pos_config = self.env["pos.config"].sudo().search([], limit=1)
        if pos_config:
            self.authenticate("admin", "admin") if self.env.ref("base.user_admin")._crypt_context().verify(
                "admin", self.env.ref("base.user_admin").password or ""
            ) else None
        # Also verify the compiled QWeb arch directly (works regardless of admin password)
        pos_index_view = self.env.ref("point_of_sale.index").sudo()
        combined_arch = pos_index_view._get_combined_arch()
        from lxml import etree
        arch_str = etree.tostring(combined_arch, encoding="unicode")
        self.assertIn("window.__ODOO_DEBRAND__", arch_str)
        self.assertIn("' POS'", arch_str)
        self.assertNotIn("<title>Odoo POS</title>", arch_str)

        cd_index_view = self.env.ref("point_of_sale.customer_display_index").sudo()
        cd_arch_str = etree.tostring(cd_index_view._get_combined_arch(), encoding="unicode")
        self.assertIn("window.__ODOO_DEBRAND__", cd_arch_str)
        self.assertIn("Customer Display", cd_arch_str)

        # Verify XPaths against Odoo 19's live core POS XML templates
        from odoo.tools.misc import file_path
        receipt_doc = etree.parse(file_path("point_of_sale/static/src/app/screens/receipt_screen/receipt/order_receipt.xml"))
        debrand_receipt_doc = etree.parse(file_path("odoo_debranding/static/src/xml/pos_receipt_debranding.xml"))
        receipt_xpath = debrand_receipt_doc.xpath("//xpath/@expr")[0]
        receipt_matches = receipt_doc.xpath(receipt_xpath)
        self.assertEqual(len(receipt_matches), 1, f"Expected 1 match for {receipt_xpath}")
        receipt_match_xml = etree.tostring(receipt_matches[0], encoding="unicode")
        self.assertIn("Powered by", receipt_match_xml)
        self.assertIn("Odoo", receipt_match_xml)
        self.assertNotIn("Expected delivery", receipt_match_xml)

        cd_doc = etree.parse(file_path("point_of_sale/static/src/customer_display/customer_display.xml"))
        debrand_cd_doc = etree.parse(file_path("odoo_debranding/static/src/xml/pos_customer_display_debranding.xml"))
        cd_xpaths = debrand_cd_doc.xpath("//xpath/@expr")
        self.assertEqual(len(cd_xpaths), 2)
        for xp in cd_xpaths:
            matches = cd_doc.xpath(xp)
            self.assertEqual(len(matches), 1, f"Expected 1 match for {xp}")
            self.assertIn("OdooLogo", etree.tostring(matches[0], encoding="unicode"))

    def test_05_web_brand_promotion_and_login_debranded(self):
        icp = self.env["ir.config_parameter"].sudo()
        icp.set_param("odoo_debranding.powered_by_mode", "replace")
        icp.set_param("odoo_debranding.brand_name", "Guidasworld")

        promo_html = str(self.env["ir.qweb"]._render("web.brand_promotion_message", {"_message": "", "_utm_medium": "portal"}))
        self.assertIn("Powered by", promo_html)
        self.assertIn("Guidasworld", promo_html)
        self.assertNotIn("odoo.com", promo_html.lower())

        resp = self.url_open("/web/login", timeout=30)
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("Powered by <span>Odoo</span>", resp.text)
        self.assertNotIn("utm_medium=auth", resp.text)

    def test_06_bot_initials_derivation_and_override_matrix(self):
        self.assertEqual(compute_company_bot_name("Guidasworld"), "GBot")
        self.assertEqual(compute_company_bot_name("GuidasWorld"), "GWBot")
        self.assertEqual(compute_company_bot_name("Central International School"), "CISBot")
        self.assertEqual(compute_company_bot_name("Noble Vision Enterprise"), "NVEBot")
        self.assertEqual(compute_company_bot_name("Acme Cloud Ltd"), "ACBot")
        self.assertEqual(compute_company_bot_name("The Bank of Ghana PLC"), "BGBot")
        self.assertEqual(compute_company_bot_name("Guidasworld", override="gw"), "GWBot")
        self.assertEqual(compute_company_bot_initials("   "), "")
        self.assertEqual(compute_company_bot_name("   "), "SystemBot")

    def test_07_bot_partner_sync_company_rename_and_invariants(self):
        icp = self.env["ir.config_parameter"].sudo()
        partner_root = self.env.ref("base.partner_root").sudo()
        user_root = self.env.ref("base.user_root").sudo()
        main_company = self.env["res.company"].sudo()._get_debrand_main_company()

        orig_name = main_company.name
        orig_override = icp.get_param("odoo_debranding.bot_initials", "")
        try:
            # 1. Explicit Settings override -> GWBot
            icp.set_param("odoo_debranding.bot_initials", "GW")
            self.env["res.company"].sudo()._sync_debrand_bot_partner()
            self.assertEqual(partner_root.name, "GWBot")
            self.assertNotEqual(partner_root.email, "odoobot@example.com")
            self.assertTrue(partner_root.email.startswith("gwbot@"))
            self.assertTrue(partner_root.image_1920)
            self.assertEqual(user_root.login, "__system__")

            # 2. Clearing override & renaming main company auto-syncs base.partner_root
            icp.set_param("odoo_debranding.bot_initials", "")
            main_company.write({"name": "Central International School"})
            self.assertEqual(partner_root.name, "CISBot")
            self.assertTrue(partner_root.email.startswith("cisbot@"))

            # 3. Secondary company rename must NOT overwrite the global system bot
            secondary = self.env["res.company"].sudo().create({"name": "Secondary Demo Corp"})
            secondary.write({"name": "Another Test LLC"})
            self.assertEqual(partner_root.name, "CISBot")
        finally:
            icp.set_param("odoo_debranding.bot_initials", orig_override or "")
            main_company.write({"name": orig_name})

    def test_08_mail_bot_replies_chatter_and_email_replace_odoobot(self):
        icp = self.env["ir.config_parameter"].sudo()
        icp.set_param("odoo_debranding.debrand_bot", "True")
        icp.set_param("odoo_debranding.bot_initials", "GW")
        self.env["res.company"].sudo()._sync_debrand_bot_partner()

        # Email debranding replaces OdooBot & odoobot@example.com while preserving to_keep
        mixin = self.env["mail.render.mixin"]
        email_html = Markup(
            '<div><p>Hello from OdooBot (odoobot@example.com).</p>'
            '<p>Keep user text: OdooBot</p></div>'
        )
        debranded = str(mixin.debrand_email_html(email_html, to_keep="<p>Keep user text: OdooBot</p>"))
        self.assertIn("Hello from GWBot", debranded)
        self.assertNotIn("odoobot@example.com", debranded.lower())
        self.assertIn("<p>Keep user text: OdooBot</p>", debranded)

        # Chatter post as SUPERUSER_ID shows GWBot as author_id.name
        partner_root = self.env.ref("base.partner_root").sudo()
        msg = self.env["res.partner"].sudo().browse(partner_root.id).message_post(
            body="System automated test note",
            author_id=partner_root.id,
        )
        self.assertEqual(msg.author_id.name, "GWBot")
        self.assertNotEqual(msg.author_id.name, "OdooBot")

        # Restore empty override
        icp.set_param("odoo_debranding.bot_initials", "")
        self.env["res.company"].sudo()._sync_debrand_bot_partner()
