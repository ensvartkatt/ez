from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class NormalizedEvent:
    event_type: str
    user: str
    ip: str
    country: str
    mfa: bool
    risk_level: str
    timestamp: str


ADMIN_ROLE_NAMES = {"Company Administrator", "Global Administrator"}
OAUTH_SENSITIVE_PERMISSIONS = {"Mail.ReadWrite", "Directory.Read.All"}


def _parse_timestamp(raw: str | None) -> str:
    if not raw:
        return datetime.utcnow().isoformat() + "Z"
    return raw


def normalize_signins(items: list[dict[str, Any]]) -> list[NormalizedEvent]:
    events: list[NormalizedEvent] = []
    for item in items:
        status = item.get("status", {})
        error_code = status.get("errorCode")
        risk_level = item.get("riskLevelDuringSignIn", "low")
        is_risky = risk_level in {"medium", "high"}
        mfa = any(
            detail.get("authenticationMethod", "").lower() == "mfa"
            for detail in item.get("authenticationDetails", [])
        )
        event_type = "RISKY_SIGNIN" if is_risky else "SIGNIN_FAILURE" if error_code else "SIGNIN_SUCCESS"
        if event_type == "SIGNIN_SUCCESS":
            continue
        events.append(
            NormalizedEvent(
                event_type=event_type,
                user=item.get("userPrincipalName", "unknown"),
                ip=item.get("ipAddress", "unknown"),
                country=item.get("location", {}).get("countryOrRegion", "unknown"),
                mfa=mfa,
                risk_level=risk_level if is_risky else "low",
                timestamp=_parse_timestamp(item.get("createdDateTime")),
            )
        )
    return events


def normalize_directory_audits(items: list[dict[str, Any]]) -> list[NormalizedEvent]:
    events: list[NormalizedEvent] = []
    for item in items:
        activity = item.get("activityDisplayName", "")
        target_resources = item.get("targetResources", [])
        for target in target_resources:
            if target.get("type") == "Role":
                role_name = target.get("displayName", "")
                if role_name in ADMIN_ROLE_NAMES and "add" in activity.lower():
                    user = _find_actor(item)
                    events.append(
                        NormalizedEvent(
                            event_type="PRIV_ROLE_CHANGE",
                            user=user,
                            ip=item.get("ipAddress", "unknown"),
                            country=item.get("location", {}).get("countryOrRegion", "unknown"),
                            mfa=True,
                            risk_level="medium",
                            timestamp=_parse_timestamp(item.get("activityDateTime")),
                        )
                    )
    return events


def normalize_service_principals(items: list[dict[str, Any]]) -> list[NormalizedEvent]:
    events: list[NormalizedEvent] = []
    for item in items:
        permissions = {perm.get("value") for perm in item.get("appRoles", [])}
        sensitive = permissions.intersection(OAUTH_SENSITIVE_PERMISSIONS)
        if not sensitive:
            continue
        events.append(
            NormalizedEvent(
                event_type="OAUTH_APP_ADDED",
                user=item.get("appDisplayName", "unknown"),
                ip="unknown",
                country="unknown",
                mfa=True,
                risk_level="medium",
                timestamp=_parse_timestamp(item.get("createdDateTime")),
            )
        )
    return events


def normalize_admin_users(items: list[dict[str, Any]]) -> list[NormalizedEvent]:
    events: list[NormalizedEvent] = []
    for item in items:
        if not item.get("isAdmin"):
            continue
        if item.get("mfaEnabled", True):
            continue
        events.append(
            NormalizedEvent(
                event_type="MFA_DISABLED",
                user=item.get("userPrincipalName", "unknown"),
                ip="unknown",
                country="unknown",
                mfa=False,
                risk_level="high",
                timestamp=_parse_timestamp(item.get("lastPasswordChangeDateTime")),
            )
        )
    return events


def _find_actor(item: dict[str, Any]) -> str:
    initiator = item.get("initiatedBy", {})
    user = initiator.get("user", {})
    return user.get("userPrincipalName", "unknown")
