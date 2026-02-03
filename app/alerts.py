from __future__ import annotations

import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.storage import alerts_within, insert_alert


@dataclass
class AlertPayload:
    title: str
    risk_level: str
    reasons: list[str]
    recommended_action: str
    dashboard_url: str


def should_send_alert(db_path: str) -> bool:
    from datetime import datetime, timezone, timedelta

    since = datetime.now(timezone.utc) - timedelta(hours=1)
    return len(alerts_within(db_path, since)) == 0


def send_alert(
    db_path: str,
    aggregate_id: int,
    payload: AlertPayload,
    email_from: str,
    email_to: str,
    smtp_host: str,
    smtp_port: int,
    smtp_username: str,
    smtp_password: str,
) -> None:
    message = EmailMessage()
    message["Subject"] = payload.title
    message["From"] = email_from
    message["To"] = email_to
    body = (
        f"Risknivå: {payload.risk_level}\n"
        f"Varför: {', '.join(payload.reasons)}\n"
        f"Rekommenderad åtgärd: {payload.recommended_action}\n"
        f"Dashboard: {payload.dashboard_url}\n"
    )
    message.set_content(body)

    if smtp_host:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            if smtp_username:
                server.login(smtp_username, smtp_password)
            server.send_message(message)

    insert_alert(
        db_path,
        aggregate_id,
        {
            "title": payload.title,
            "risk_level": payload.risk_level,
            "reasons": payload.reasons,
            "recommended_action": payload.recommended_action,
            "dashboard_url": payload.dashboard_url,
            "email_to": email_to,
        },
    )
