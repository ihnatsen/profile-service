"""Email copy based on the current US-3.9.1B acceptance criteria."""

from datetime import datetime


def account_closure_requested_template(
    *, account_id: str, requested_at: datetime, expires_at: datetime
) -> tuple[str, str, str]:
    subject = "Your account closure request has been received"
    text = (
        "We received your request to close your PRetty Bank account "
        f"{account_id}. The account is no longer available for transactions and "
        "will be closed in 48 hours. You can cancel the closure request before "
        f"{expires_at.isoformat()} from Account Management. Request received at "
        f"{requested_at.isoformat()}."
    )
    html = (
        "<html><body><p>We received your request to close your PRetty Bank "
        f"account <strong>{account_id}</strong>.</p>"
        "<p>The account is no longer available for transactions and will be "
        "closed in 48 hours.</p>"
        "<p>You can cancel the closure request from Account Management before "
        f"{expires_at.isoformat()}.</p>"
        f"<p>Request received at {requested_at.isoformat()}.</p></body></html>"
    )
    return subject, text, html
