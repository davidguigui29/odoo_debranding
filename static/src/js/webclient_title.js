/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { session } from "@web/session";
import { WebClient } from "@web/webclient/webclient";

patch(WebClient.prototype, {
    setup() {
        super.setup();
        const cfg = (session && session.debrand_config) || {};
        const brandTitle = cfg.company_name || cfg.brand_name || "Guidasworld";
        if (this.title && typeof this.title.setParts === "function") {
            this.title.setParts({ zopenerp: brandTitle });
        }
    },
});
