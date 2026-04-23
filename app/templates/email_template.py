from pathlib import Path


def password_reset_link_template(reset_link: str) -> tuple[str, str, str]:
    subject = "Password Reset Request"
    text = (
        f"You requested a password reset for your PRetty Bank account.\n"
        f"Click the link below to reset your password:\n"
        f"{reset_link}\n"
        f"This link will expire in 30 minutes and can only be used once.\n"
        f"If you didn't request this, you can safely ignore this email.\n"
        f"Kind regards,\n"
        f"PRetty Bank"
    )

    template_path = Path(__file__).parent / "password_reset_email.html"
    html = template_path.read_text(encoding="utf-8").replace("{{ reset_link }}", reset_link)

    return subject, text, html