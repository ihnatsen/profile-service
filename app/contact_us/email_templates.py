from __future__ import annotations


def inquiry_confirmation_template() -> tuple[str, str, str]:
    subject = "We received your message"
    text = (
        "Message sent.\n\n"
        "Our team will get back to you within 24 hours with a response.\n\n"
        "Kind regards,\n"
        "PRetty Bank"
    )
    html = """
    <html>
      <body>
        <h3>Message sent</h3>
        <p>Our team will get back to you within 24 hours with a response.</p>
        <p>Kind regards,<br/>PRetty Bank</p>
      </body>
    </html>
    """
    return subject, text, html


def inquiry_team_notification_template(
    *,
    user_id: str | None,
    name: str,
    email: str,
    subject_line: str,
    message: str,
    submitted_at_iso: str,
    marketing_consent: bool,
) -> tuple[str, str, str]:
    subject = f"New customer inquiry: {subject_line}"
    user_id_text = user_id or "N/A"
    consent_text = "checked" if marketing_consent else "unchecked"
    text = (
        "A new customer inquiry has been submitted.\n\n"
        f"User ID: {user_id_text}\n"
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Subject: {subject_line}\n"
        f"Message: {message}\n"
        f"Submitted at: {submitted_at_iso}\n"
        f"Marketing consent: {consent_text}\n"
    )
    html = f"""
    <html>
      <body>
        <h3>New customer inquiry</h3>
        <ul>
          <li><b>User ID:</b> {user_id_text}</li>
          <li><b>Name:</b> {name}</li>
          <li><b>Email:</b> {email}</li>
          <li><b>Subject:</b> {subject_line}</li>
          <li><b>Submitted at:</b> {submitted_at_iso}</li>
          <li><b>Marketing consent:</b> {consent_text}</li>
        </ul>
        <p><b>Message</b></p>
        <pre style="white-space: pre-wrap;">{message}</pre>
      </body>
    </html>
    """
    return subject, text, html

