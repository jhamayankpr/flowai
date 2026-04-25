from __future__ import annotations

import json
import smtplib
import ssl
from email.message import EmailMessage
import os

from app.core.logging_config import get_logger

log = get_logger("flowai.tools.email_sender")


def send_email_smtp(
    to_address: str,
    subject: str,
    body: str,
) -> str:
    """
    Send an email using SMTP from environment variables. Never hardcode credentials in tool calls.
    Required env: SMTP_HOST, SMTP_USER, SMTP_PASS, optional SMTP_PORT, SMTP_FROM.
    """
    host = os.environ.get("SMTP_HOST", "")
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASS", "")
    from_addr = os.environ.get("SMTP_FROM", user)
    port = int(os.environ.get("SMTP_PORT", "587"))
    if not (host and user and password and from_addr):
        return json.dumps(
            {
                "ok": False,
                "error": "Configure SMTP_HOST, SMTP_USER, SMTP_PASS, SMTP_FROM in the worker environment to enable email send.",
            }
        )
    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_address
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(user, password)
            server.send_message(msg)
    except Exception as e:  # noqa: BLE001
        return json.dumps({"ok": False, "error": str(e)})
    return json.dumps({"ok": True, "to": to_address, "subject": subject})
