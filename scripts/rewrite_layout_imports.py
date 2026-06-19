#!/usr/bin/env python3
"""Rewrite imports after layout-only restructure (no API versioning)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REWRITES = [
    ("app.profile.services", "app.services.profile"),
    ("app.auth.services", "app.services.auth"),
    ("app.api.services", "app.services.api"),
    ("app.captcha.services", "app.services.captcha"),
    ("app.otp.services", "app.services.otp"),
    ("app.accounts.service", "app.services.accounts.service"),
    ("app.contact_us.service", "app.services.contact_us.service"),
    ("app.profile.helpers", "app.core.validators.profile"),
    ("app.auth.helpers", "app.core.validators.auth"),
    ("app.captcha.helpers", "app.core.validators.captcha"),
    ("app.api.user.validators", "app.core.validators.user"),
    ("app.api.helper.dependencies", "app.api.deps.dependencies"),
    ("app.api.helper", "app.api.deps"),
    ("app.api.repository", "app.repositories"),
    ("app.enums", "app.core.enums"),
    ("app.templates", "templates"),
    ("app.auth.exceptions", "app.core.exceptions.auth_exceptions"),
    ("app.captcha.exceptions", "app.core.exceptions.captcha_exceptions"),
    ("app.otp.exceptions", "app.core.exceptions.otp_exceptions"),
    ("app.contact_us.constants", "app.core.contact_us_constants"),
    ("app.contact_us.email_templates", "templates.contact_us_email"),
    ("app.tests.tests.", "tests."),
    ("app.tests.fixtures", "tests.fixtures"),
    ("app.tests.helpers", "tests.helpers"),
]


def main() -> None:
    changed = 0
    targets = [ROOT / "app", ROOT / "tests", ROOT / "templates", ROOT / "models.py", ROOT / "alembic"]
    for target in targets:
        if not target.exists():
            continue
        paths = [target] if target.is_file() else target.rglob("*.py")
        for path in paths:
            if "__pycache__" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            original = text
            for old, new in REWRITES:
                text = text.replace(old, new)
            if text != original:
                path.write_text(text, encoding="utf-8")
                changed += 1
    print(f"Updated {changed} files")


if __name__ == "__main__":
    main()
