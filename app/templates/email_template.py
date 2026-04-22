def otp_email_template(otp: str) -> tuple[str, str, str]:
    subject = "Confirm Your PRetty Bank Email"

    text = (
        f"To set up your PRetty Bank profile, we need to make sure this email address is yours. "
        f"To verify your email use this confirmation code: {otp}.\n"
        f"If you didn't request the code, you can safely ignore this email.\n"
        f"Kind regards,\n"
        f"PRetty Bank"
    )

    html = f"""
    <html>
        <body>
            <p>To set up your PRetty Bank profile, we need to make sure this email address is yours.</p>
            <p>To verify your email, use this confirmation code:</p>
            <h2>{otp}</h2>
            <p>If you didn't request the code, you can safely ignore this email.</p>
            <p>Kind regards,<br>PRetty Bank</p>
        </body>
    </html>
    """

    return subject, text, html


async def temporary_password_template(
    date: str, temporary_password: str
) -> tuple[str, str, str]:
    subject = "Your One-Time Password"
    text = f"""
   
    Dear customer,

    Welcome to PRetty Bank! Your new profile has been successfully created.

    For your security, we have generated a one-time temporary password for you to use on your first login.
    It expires in 24 hours.

    Your temporary password is: {temporary_password}
    Expires: {date}

    To activate your profile and set a permanent password, please click the button below.
    You will be prompted to create your new password immediately after logging in.

    Important Security Information:
    This is a one-time-use password. If you did not request this email, please disregard it
    and contact our support team immediately. Do not share this password with anyone.

    If you have any questions, please contact us via email: hello@pretty.com or Infoline: 800 802 802.

    Thank you for using our services.

    Sincerely yours,
    PRetty Bank
    """
    html = f"""
    <html>
        <body>
            <p>Dear Customer<p>
            <p>Welcome to <b>PRetty Bank</b>! Your new profile has been successfully created.</p>
            <p>For your security, we have generated a one-time temporary password for you to use on your first login.<br>
            It expires in 24 hours.</p>
            <p><b>Your temporary password is: {temporary_password}</b><br>
            Expires: {date}</p>
            <p>To activate your profile and set a permanent password, please click the button below. 
            You will be prompted to create your new password immediately after logging in.</p>
            <p><b>Important Security Information:</b><br>
            This is a one-time-use password. If you did not request this email, please disregard it 
            and contact our support team immediately. Do not share this password with anyone.</p>
            <p>If you have any questions, please contact us via email: <a href="mailto:hello@pretty.com">hello@pretty.com</a> 
            or Infoline: 800 802 802.</p>
            <p>Thank you for using our services.</p>
            <p>Sincerely yours,<br>
            PRetty Bank</p>
        </body>
    </html>
    """
    return subject, text, html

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
    html = f"""
    <html>
        <body>
            <p>You requested a password reset for your <b>PRetty Bank</b> account.</p>
            <p>Click the link below to reset your password:</p>
            <p><a href="{reset_link}">Reset Password</a></p>
            <p>This link will expire in <b>30 minutes</b> and can only be used once.</p>
            <p>If you didn't request this, you can safely ignore this email.</p>
            <p>Kind regards,<br>PRetty Bank</p>
        </body>
    </html>
    """
    return subject, text, html
