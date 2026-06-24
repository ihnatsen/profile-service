import pytest

from app.templates.email_template import temporary_password_template


@pytest.mark.asyncio
async def test_temporary_password_template_escapes_html_password():
    password = '7$<Aa1&">'

    _, text, html = await temporary_password_template(
        "2026-05-06 16:59 UTC", password
    )

    assert f"Your temporary password is: {password}" in text
    assert "Your temporary password is: 7$&lt;Aa1&amp;&quot;&gt;" in html
    assert f"Your temporary password is: {password}" not in html


