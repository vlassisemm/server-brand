import "@disable_odoo_online/js/user_menu_items.esm";
import {expect, test} from "@odoo/hoot";
import {registry} from "@web/core/registry";

test("online support menu is removed and local controls remain", () => {
    const items = registry.category("user_menuitems");
    expect(items.contains("support")).toBe(false);
    for (const name of ["preferences", "log_out", "shortcuts"]) {
        expect(items.contains(name)).toBe(true);
    }
});
