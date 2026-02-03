from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PolicyDecision:
    alert: bool
    reasons: list[str]


def evaluate_policy(summary: dict[str, int]) -> PolicyDecision:
    reasons: list[str] = []
    if summary.get("new_global_admins", 0) > 0:
        reasons.append("New Global Admin added")
    if summary.get("admins_without_mfa", 0) > 0:
        reasons.append("Admin without MFA")
    if summary.get("new_oauth_apps", 0) > 0:
        reasons.append("OAuth app with sensitive permissions")
    if summary.get("risky_signins", 0) > 0:
        reasons.append("Risky sign-in detected")
    return PolicyDecision(alert=bool(reasons), reasons=reasons)
