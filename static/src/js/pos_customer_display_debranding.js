/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { CustomerDisplay } from "@point_of_sale/customer_display/customer_display";

function readDebrandConfig() {
    const cfg = (typeof window !== "undefined" && window.__ODOO_DEBRAND__) || {};
    return {
        brand_name: cfg.brand_name || "Guidasworld",
        powered_by_mode: cfg.powered_by_mode || "replace",
        debrand_pos: cfg.debrand_pos !== false,
    };
}

patch(CustomerDisplay.prototype, {
    get debrandConfig() {
        return readDebrandConfig();
    },
    get debrandBrandName() {
        return this.debrandConfig.brand_name;
    },
    get showDebrandPoweredBy() {
        const cfg = this.debrandConfig;
        if (!cfg.debrand_pos) {
            return true;
        }
        return cfg.powered_by_mode !== "hide";
    },
});
