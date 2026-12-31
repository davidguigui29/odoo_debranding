{
    "name": "Odoo Debranding & White-Label",
    "summary": "Unified white-label debranding for System Bot, POS, Website, Portal, Emails, Reports, and Backend.",
    "description": (
        "Consolidates and improves Odoo online binding removal, System Bot (<Company Initials>Bot) "
        "debranding with optional initials override & branded monogram avatar, email debranding, "
        "website/portal/sale-portal debranding, POS receipt/customer-display/tab-title "
        "debranding, QWeb report metadata debranding, and Enterprise upsell removal "
        "(enabled by default) into a single configurable module."
    ),
    "version": "19.0.1.0.0",
    "category": "Hidden/Tools",
    "author": "Guidasworld",
    "website": "https://guidasworld.com",
    "license": "LGPL-3",
    "depends": [
        "base_setup",
        "web",
        "mail",
        "mail_bot",
        "payment",
        "portal",
        "website",
        "sale",
        "point_of_sale",
    ],
    "data": [
        "views/debranding_settings_views.xml",
        "views/ir_ui_menu.xml",
        "views/web_portal_debranding.xml",
        "views/sale_portal_debranding.xml",
        "views/pos_debranding_views.xml",
        "views/report_debranding_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "odoo_debranding/static/src/js/user_menu_items.js",
            "odoo_debranding/static/src/js/webclient_title.js",
        ],
        "point_of_sale._assets_pos": [
            "odoo_debranding/static/src/js/pos_receipt_debranding.js",
            "odoo_debranding/static/src/xml/pos_receipt_debranding.xml",
        ],
        "point_of_sale.customer_display_assets": [
            "odoo_debranding/static/src/js/pos_customer_display_debranding.js",
            "odoo_debranding/static/src/xml/pos_customer_display_debranding.xml",
        ],
    },
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "auto_install": False,
}
