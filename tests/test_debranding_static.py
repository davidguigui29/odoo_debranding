import ast
import unittest
from pathlib import Path
from xml.etree import ElementTree

MODULE_DIR = Path(__file__).resolve().parents[1]


def _find_stack_root():
    for parent in MODULE_DIR.parents:
        if (parent / "backend/odoo/entrypoint.sh").is_file():
            return parent
    return None


class OdooDebrandingStaticTest(unittest.TestCase):
    def test_manifest_declares_all_data_and_asset_bundles(self):
        manifest = ast.literal_eval((MODULE_DIR / "__manifest__.py").read_text())

        self.assertEqual(manifest["name"], "Odoo Debranding & White-Label")
        self.assertEqual(manifest.get("post_init_hook"), "post_init_hook")
        for dep in ("base_setup", "web", "mail", "mail_bot", "payment", "portal", "website", "sale", "point_of_sale"):
            self.assertIn(dep, manifest["depends"])

        for data_file in manifest["data"]:
            self.assertTrue((MODULE_DIR / data_file).is_file(), data_file)

        assets = manifest["assets"]
        self.assertIn("web.assets_backend", assets)
        self.assertIn("point_of_sale._assets_pos", assets)
        self.assertIn("point_of_sale.customer_display_assets", assets)
        for bundle_files in assets.values():
            for asset in bundle_files:
                rel_asset = asset.split("odoo_debranding/", 1)[1] if asset.startswith("odoo_debranding/") else asset
                self.assertTrue((MODULE_DIR / rel_asset).is_file(), asset)

    def test_all_xml_views_and_owl_templates_are_well_formed(self):
        for xml_path in sorted((MODULE_DIR / "views").glob("*.xml")):
            ElementTree.parse(xml_path)
        for xml_path in sorted((MODULE_DIR / "static/src/xml").glob("*.xml")):
            ElementTree.parse(xml_path)

    def test_remove_enterprise_and_bot_debranding_defaults_to_true(self):
        cfg_py = (MODULE_DIR / "models/debranding_config.py").read_text()
        self.assertIn('icp.get_param("odoo_debranding.remove_enterprise", default=None), default=True', cfg_py)
        self.assertIn('icp.get_param("odoo_debranding.debrand_bot", default=None), default=True', cfg_py)
        self.assertIn('debrand_bot_initials = fields.Char(', cfg_py)

    def test_open_source_docs_and_bot_debranding_files_exist(self):
        for rel_path in ("models/bot_debranding.py", "README.md", "CONTRIBUTING.md", "LICENSE"):
            self.assertTrue((MODULE_DIR / rel_path).is_file(), rel_path)
        settings_xml = (MODULE_DIR / "views/debranding_settings_views.xml").read_text()
        self.assertIn("debrand_bot_initials", settings_xml)
        self.assertIn("action_sync_debrand_bot", settings_xml)

    def test_pos_templates_replace_powered_by_and_tab_title(self):
        receipt_xml = (MODULE_DIR / "static/src/xml/pos_receipt_debranding.xml").read_text()
        self.assertIn('t-inherit="point_of_sale.OrderReceipt"', receipt_xml)
        self.assertIn("contains(@class, 'pos-receipt-order-data') and contains(@class, 'text-center')", receipt_xml)
        self.assertIn("debrandBrandName", receipt_xml)

        cd_xml = (MODULE_DIR / "static/src/xml/pos_customer_display_debranding.xml").read_text()
        self.assertIn('t-inherit="point_of_sale.CustomerDisplay"', cd_xml)
        self.assertIn("o_customer_display_sidebar", cd_xml)
        self.assertIn("o_customer_display_main", cd_xml)
        self.assertIn("debrandBrandName", cd_xml)

        pos_views = (MODULE_DIR / "views/pos_debranding_views.xml").read_text()
        self.assertIn("point_of_sale.index", pos_views)
        self.assertIn("point_of_sale.customer_display_index", pos_views)
        self.assertIn("' POS'", pos_views)
        self.assertIn("window.__ODOO_DEBRAND__", pos_views)

    def test_entrypoint_uses_odoo_debranding_when_in_host_stack(self):
        stack_root = _find_stack_root()
        if not stack_root:
            self.skipTest("Running standalone outside host stack")
        entrypoint = (stack_root / "backend/odoo/entrypoint.sh").read_text()
        self.assertIn("/mnt/extra-addons/custom", entrypoint)
        # Only assert legacy server-brand removal once thirdparty/server-brand has been removed
        if not (stack_root / "backend/odoo/addons/thirdparty/server-brand/mail_debranding/__manifest__.py").exists():
            self.assertNotIn("server-brand", entrypoint)


if __name__ == "__main__":
    unittest.main()
