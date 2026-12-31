import base64
import io
import logging
import re
from urllib.parse import urlparse

from markupsafe import Markup
from odoo import api, fields, models

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = ImageDraw = ImageFont = None

_logger = logging.getLogger(__name__)

_LEGAL_SUFFIXES = frozenset({
    "ltd", "limited", "llc", "llp", "inc", "incorporated", "corp",
    "corporation", "plc", "co", "gmbh", "sa", "sarl", "sas", "pty", "bv", "nv",
})
_CONNECTOR_WORDS = frozenset({
    "of", "and", "the", "for", "in", "on", "at", "by", "de", "du", "la", "le", "des",
})
_HEX_COLOR_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
_DEFAULT_AVATAR_BG = "#079786"


def compute_company_bot_initials(company_name, override=None):
    """Derive clean uppercase initials from a company name, honoring any explicit override."""
    if override:
        cleaned_override = re.sub(r"[^A-Za-z0-9]", "", str(override).strip()).upper()[:6]
        if cleaned_override:
            return cleaned_override

    raw = (company_name or "").strip()
    if not raw:
        return ""

    tokens = [re.sub(r"[^A-Za-z0-9]", "", t) for t in re.split(r"[\s/&_,.-]+", raw)]
    tokens = [t for t in tokens if t]

    while len(tokens) > 1 and tokens[-1].lower() in _LEGAL_SUFFIXES:
        tokens.pop()

    if not tokens:
        return ""

    if len(tokens) > 1:
        sig = [t for t in tokens if t.lower() not in _CONNECTOR_WORDS] or tokens
        return "".join(t[0].upper() for t in sig[:4])

    word = tokens[0]
    capitals = [ch for ch in word if ch.isupper()]
    if 2 <= len(capitals) <= 4 and not word.isupper():
        return "".join(capitals)
    if word.isupper() and 2 <= len(word) <= 4:
        return word
    return word[0].upper()


def compute_company_bot_name(company_name, override=None):
    """Return '<Company Initials>Bot' (or 'SystemBot' if no initials can be extracted)."""
    initials = compute_company_bot_initials(company_name, override=override)
    return f"{initials}Bot" if initials else "SystemBot"


def _extract_domain_from_company(company, env=None, brand_url=None):
    """Pick the best non-example domain for the system bot email address."""
    candidates = []
    if company:
        if company.email and "@" in company.email:
            candidates.append(company.email.split("@", 1)[1])
        alias_domain = getattr(company, "alias_domain_id", False)
        if alias_domain and getattr(alias_domain, "name", None):
            candidates.append(alias_domain.name)
        if company.website:
            parsed = urlparse(company.website if "://" in company.website else f"https://{company.website}")
            if parsed.hostname:
                candidates.append(parsed.hostname)
    if env is not None:
        catchall = (env["ir.config_parameter"].sudo().get_param("mail.catchall.domain") or "").strip()
        if catchall:
            candidates.append(catchall)
    if brand_url:
        parsed = urlparse(brand_url if "://" in brand_url else f"https://{brand_url}")
        if parsed.hostname:
            candidates.append(parsed.hostname)

    for raw_dom in candidates:
        dom = (raw_dom or "").strip().lower().lstrip(".")
        if dom.startswith("www."):
            dom = dom[4:]
        if dom and "." in dom and not dom.endswith("example.com") and dom != "odoo.com":
            return dom
    return "localhost"


def compute_company_bot_email(company, initials, env=None, brand_url=None):
    """Build a clean debranded bot email such as 'gbot@guidasworld.com' or 'gwbot@guidasworld.com'."""
    local = f"{initials.lower()}bot" if initials else "systembot"
    domain = _extract_domain_from_company(company, env=env, brand_url=brand_url)
    return f"{local}@{domain}"


def _parse_hex_rgb(color_hex):
    match = _HEX_COLOR_RE.match((color_hex or "").strip())
    if not match:
        match = _HEX_COLOR_RE.match(_DEFAULT_AVATAR_BG)
    hx = match.group(1)
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def render_bot_monogram_avatar_b64(initials, bg_hex=_DEFAULT_AVATAR_BG):
    """Render a crisp 256x256 PNG monogram avatar for the system bot; returns base64 str or None."""
    if not (Image and ImageDraw and ImageFont):
        return None

    size = 256
    bg_rgb = _parse_hex_rgb(bg_hex)
    ring_rgb = tuple(max(0, int(c * 0.78)) for c in bg_rgb)

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((6, 6, size - 6, size - 6), fill=bg_rgb + (255,), outline=ring_rgb + (255,), width=8)

    label = (initials or "SB")[:4].upper()
    font_size = 112 if len(label) <= 1 else (92 if len(label) == 2 else (72 if len(label) == 3 else 58))
    font = None
    for font_path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ):
        try:
            font = ImageFont.truetype(font_path, font_size)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), label, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (size - text_w) / 2 - bbox[0]
    y = (size - text_h) / 2 - bbox[1]
    draw.text((x, y), label, fill=(255, 255, 255, 255), font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


class ResCompanyBotDebrand(models.Model):
    _inherit = "res.company"

    @api.model
    def _get_debrand_main_company(self):
        main = self.env.ref("base.main_company", raise_if_not_found=False)
        if main and main.exists():
            return main.sudo()
        return self.sudo().search([], order="id asc", limit=1)

    @api.model
    def _sync_debrand_bot_partner(self):
        """Sync base.partner_root (name, email, avatar) to <Company Initials>Bot when debrand_bot is enabled."""
        icp = self.env["ir.config_parameter"].sudo()
        cfg = icp.get_debrand_config()
        if not cfg.get("debrand_bot", True):
            return False

        partner_root = self.env.ref("base.partner_root", raise_if_not_found=False)
        if not partner_root or not partner_root.exists():
            return False

        main_company = self._get_debrand_main_company()
        company_name = (main_company.name if main_company else "") or cfg.get("brand_name") or ""
        override = cfg.get("bot_initials") or ""

        initials = compute_company_bot_initials(company_name, override=override)
        bot_name = compute_company_bot_name(company_name, override=override)
        bot_email = compute_company_bot_email(
            main_company, initials, env=self.env, brand_url=cfg.get("brand_url")
        )

        vals = {}
        if partner_root.sudo().name != bot_name:
            vals["name"] = bot_name
        if partner_root.sudo().email != bot_email:
            vals["email"] = bot_email

        if cfg.get("bot_sync_avatar", True):
            primary_color = (getattr(main_company, "primary_color", None) or "").strip() if main_company else ""
            avatar_b64 = render_bot_monogram_avatar_b64(initials or "SB", bg_hex=primary_color or _DEFAULT_AVATAR_BG)
            if avatar_b64:
                vals["image_1920"] = avatar_b64

        if vals:
            partner_root.sudo().with_context(
                mail_notrack=True,
                tracking_disable=True,
                no_vat_validation=True,
            ).write(vals)
            _logger.info("odoo_debranding: synced system bot partner_root -> %s <%s>", bot_name, bot_email)
        return True

    def write(self, vals):
        res = super().write(vals)
        if any(k in vals for k in ("name", "email", "primary_color", "website")):
            main_company = self._get_debrand_main_company()
            if main_company and main_company.id in self.ids:
                try:
                    self._sync_debrand_bot_partner()
                except Exception as exc:
                    _logger.warning("odoo_debranding: auto-sync system bot skipped: %s", exc)
        return res


class MailBotDebrand(models.AbstractModel):
    _inherit = "mail.bot"

    def _get_answer(self, record, body, values, command=False):
        answer = super()._get_answer(record, body, values, command=command)
        if not answer:
            return answer
        cfg = self.env["ir.config_parameter"].sudo().get_debrand_config()
        if not cfg.get("debrand_bot", True):
            return answer

        bot_name = cfg.get("bot_name") or "SystemBot"
        is_markup = isinstance(answer, Markup)
        text = str(answer)
        if "OdooBot" in text or "odoobot" in text.lower():
            text = re.sub(r"@OdooBot\b", f"@{bot_name}", text, flags=re.IGNORECASE)
            text = re.sub(r"\bOdooBot\b", bot_name, text, flags=re.IGNORECASE)
            return Markup(text) if is_markup else text
        return answer


class ResUsersBotLabelDebrand(models.Model):
    _inherit = "res.users"

    odoobot_state = fields.Selection(string="System Bot Status")
