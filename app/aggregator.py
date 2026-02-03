from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.normalizer import NormalizedEvent


@dataclass
class AggregateResult:
    window_start: str
    window_end: str
    summary: dict[str, int]
    notable_events: list[str]


def aggregate(events: list[NormalizedEvent]) -> AggregateResult:
    window_end = datetime.now(timezone.utc)
    window_start = window_end - timedelta(minutes=60)

    summary = {
        "failed_logins": 0,
        "risky_signins": 0,
        "new_global_admins": 0,
        "admins_without_mfa": 0,
        "new_oauth_apps": 0,
    }
    notable: list[str] = []

    for event in events:
        if event.event_type == "SIGNIN_FAILURE":
            summary["failed_logins"] += 1
        if event.event_type == "RISKY_SIGNIN":
            summary["risky_signins"] += 1
            notable.append(f"Risky sign-in: {event.user} ({event.ip})")
        if event.event_type == "PRIV_ROLE_CHANGE":
            summary["new_global_admins"] += 1
            notable.append(f"New Global Admin added: {event.user}")
        if event.event_type == "MFA_DISABLED":
            summary["admins_without_mfa"] += 1
            notable.append(f"Admin without MFA: {event.user}")
        if event.event_type == "OAUTH_APP_ADDED":
            summary["new_oauth_apps"] += 1
            notable.append(f"OAuth app '{event.user}' granted sensitive permissions")

    return AggregateResult(
        window_start=window_start.isoformat(),
        window_end=window_end.isoformat(),
        summary=summary,
        notable_events=notable,
    )
