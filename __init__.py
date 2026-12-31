from . import models


def post_init_hook(env):
    """Immediately sync base.partner_root to <Company Initials>Bot on install."""
    env["res.company"].sudo()._sync_debrand_bot_partner()
