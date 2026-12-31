/** @odoo-module **/

import { registry } from "@web/core/registry";
import { session } from "@web/session";
// Ensure core user_menu_items register before we prune them
import "@web/webclient/user_menu/user_menu_items";

const cfg = (session && session.debrand_config) || { disable_odoo_online: true };
if (cfg.disable_odoo_online !== false) {
    const userMenuRegistry = registry.category("user_menuitems");
    for (const itemKey of ["documentation", "support", "odoo_account"]) {
        if (userMenuRegistry.contains(itemKey)) {
            userMenuRegistry.remove(itemKey);
        }
    }
}
