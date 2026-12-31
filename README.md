# Odoo 19 Unified White-Label & Debranding (`odoo_debranding`)

[![Odoo Version](https://img.shields.io/badge/Odoo-19.0-714B67?style=flat-square&logo=odoo)](https://github.com/davidguigui29/odoo_debranding)
[![CI](https://github.com/davidguigui29/odoo_debranding/actions/workflows/ci.yml/badge.svg)](https://github.com/davidguigui29/odoo_debranding/actions/workflows/ci.yml)
[![License: LGPL-3](https://img.shields.io/badge/License-LGPL--3-blue?style=flat-square)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/davidguigui29/odoo_debranding?style=flat-square&logo=github)](https://github.com/davidguigui29/odoo_debranding/stargazers)

A unified, production-hardened white-label & debranding addon for **Odoo 19** that consolidates and upgrades backend, system bot, POS, website, portal, email, and QWeb report debranding into **one clean, configurable module**.

---

## Features

- **System Bot Debranding (`<Company Initials>Bot`)**
  - Automatically renames `OdooBot` (`base.partner_root`) to **`<Company Initials>Bot`** (e.g., `Central International School` -> `CISBot`, `GuidasWorld` -> `GWBot`, `Guidasworld` -> `GBot`).
  - **Custom Initials Override** in **Settings -> General Settings** (`odoo_debranding.bot_initials`) to override automatic extraction (e.g., force `GW` -> `GWBot`).
  - Replaces `odoobot@example.com` with `<initials>bot@<your-company-domain>` and generates a crisp **256x256 PNG monogram avatar** matching your company brand color.
  - Auto-syncs whenever your main company name, email, or primary color changes, and rebrands `@OdooBot` / `OdooBot` inside `mail.bot` replies and outgoing emails (never mutating `base.user_root.login = '__system__'`).
- **Point of Sale (POS) Debranding**
  - Replaces *"Powered by Odoo"* on POS receipts and the POS Customer Display with your configured Brand Name (or hides it).
  - Sets POS & Customer Display browser tab titles to `<Company Name> POS` and `<Company Name> Customer Display`.
- **Outgoing Email Debranding**
  - Safely rewrites or removes `odoo.com` / *"Powered by Odoo"* links and `OdooBot` / `odoobot@example.com` in outgoing emails & QWeb mail templates while preserving plain-text emails and user-authored message bodies.
- **Website, Portal & Sale Portal Debranding**
  - Replaces or hides *"Powered by Odoo"* across `web.brand_promotion_message`, `web.login_layout`, and `portal.portal_record_sidebar`.
  - Cleans Odoo branding from the Sale Order Portal UBL/REST connect modal.
- **Backend & QWeb Reports**
  - Replaces browser window title `Odoo` with your Company / Brand Name.
  - Replaces fallback `"Odoo Report"` PDF/HTML titles with `"<Company Name> Report"`.
- **Enterprise Upsell & Odoo Online Binding Removal**
  - Suppresses Community warranty pings (`publisher_warranty.contract`), hides App Store / Theme Store menus, removes Odoo Documentation / Support / My Odoo.com Account items from the user menu, and hides Enterprise `to_buy` apps, payment providers, and upgrade upsells (**enabled by default**, toggleable in Settings).

---

## Installation

1. Clone this repository into your Odoo custom addons directory:
   ```bash
   git clone https://github.com/davidguigui29/odoo_debranding.git /path/to/custom/addons/odoo_debranding
   ```
2. Ensure `odoo_debranding` is in your `addons_path` (and remove any legacy conflicting `server-brand` modules first if migrating).
3. Update your Apps list and install **Odoo Debranding & White-Label**:
   ```bash
   odoo -d your_db -i odoo_debranding --stop-after-init
   ```

---

## Configuration

Go to **Settings -> General Settings -> Debranding & White-Label**:

| Setting | Config Parameter | Default | Description |
|---|---|---|---|
| Brand Name | `odoo_debranding.brand_name` | `Guidasworld` | Brand name shown in *"Powered by &lt;Brand Name&gt;"* |
| Brand Website URL | `odoo_debranding.brand_url` | `https://guidasworld.com` | Target URL for *"Powered by"* links |
| Powered-By Mode | `odoo_debranding.powered_by_mode` | `replace` | `replace` with brand or `hide` completely |
| Debrand System Bot | `odoo_debranding.debrand_bot` | `True` | Renames `OdooBot` to `<Company Initials>Bot` |
| Custom Bot Initials Override | `odoo_debranding.bot_initials` | `""` | Optional override (e.g., `GW` -> `GWBot`) |
| Sync Branded Bot Avatar | `odoo_debranding.bot_sync_avatar` | `True` | Generates circular monogram avatar PNG |
| Debrand Point of Sale | `odoo_debranding.debrand_pos` | `True` | POS receipts, Customer Display, and tab titles |
| Debrand Outgoing Emails | `odoo_debranding.debrand_mail` | `True` | Email footers, templates, and bot strings |
| Disable Odoo Online Bindings | `odoo_debranding.disable_odoo_online` | `True` | Suppresses warranty pings & Odoo links |
| Remove Odoo Enterprise Upsells | `odoo_debranding.remove_enterprise` | `True` | Hides `to_buy` apps, providers & upgrade toggles |

Environment variable fallbacks: `DEBRAND_NAME`, `DEBRAND_URL`, `DEBRAND_BOT_INITIALS`.

---

## Support & Community

If this module saved you time or helped you white-label your Odoo 19 instance:

- **Give us a Star on GitHub:** [github.com/davidguigui29/odoo_debranding](https://github.com/davidguigui29/odoo_debranding) — it helps others discover the project!
- **Add a Feature or Fix a Bug:** Pull Requests and Issues are warmly welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.
- **Follow Guidasworld across our platforms:**
  - Website: [guidasworld.com](https://guidasworld.com)
  - GitHub: [github.com/davidguigui29](https://github.com/davidguigui29)
  - LinkedIn: [linkedin.com/company/guidasworld](https://www.linkedin.com/company/guidasworld)
  - X (Twitter): [x.com/guidasworld](https://x.com/guidasworld)
  - YouTube: [youtube.com/@guidasworld](https://www.youtube.com/@guidasworld)
  - Instagram: [instagram.com/guidasworld](https://www.instagram.com/guidasworld)
  - TikTok: [tiktok.com/@guidasworld](https://www.tiktok.com/@guidasworld)
  - Facebook: [Guidasworld on Facebook](https://web.facebook.com/p/Guidasworld-61559621722290/)

---

## License

Licensed under **LGPL-3** — see [LICENSE](LICENSE).
