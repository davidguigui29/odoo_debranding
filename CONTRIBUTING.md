# Contributing to `odoo_debranding`

Thank you for helping make **Odoo 19 Unified White-Label & Debranding** better! Pull Requests for new debranding surfaces, bug fixes, translations, and tests are warmly welcome.

## How to Contribute

1. **Star & Fork** [davidguigui29/odoo_debranding](https://github.com/davidguigui29/odoo_debranding).
2. Create a feature branch:
   ```bash
   git checkout -b feat/my-improvement
   ```
3. Optional: install pre-commit hooks locally:
   ```bash
   pip install pre-commit ruff
   pre-commit install
   ```
4. Make your changes and add/update unit tests in `tests/`.
5. Run linting and the standalone static verification suite (no running Odoo server required):
   ```bash
   ruff check .
   python3 -m unittest discover -s tests -p "test_*_static.py"
   ```
6. If you have an Odoo 19 environment available, run the full integration suite:
   ```bash
   odoo -d your_test_db --workers=0 --stop-after-init --test-enable --test-tags /odoo_debranding
   ```
7. Open a **Pull Request** describing what your change does and how it was tested.

## Guidelines

- Never mutate `base.user_root.login` (`__system__`), core XML IDs, or technical field names (`odoobot_state`).
- Keep all QWeb XML views well-formed and guard optional dependencies cleanly.
- Preserve LGPL-3 license compatibility.
