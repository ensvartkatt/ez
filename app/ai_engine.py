from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class AIRiskOutput:
    risk_level: str
    confidence: float
    reasons: list[str]
    recommended_action: str


def run_ai_engine(
    mode: str,
    api_key: str,
    model: str,
    payload: dict[str, Any],
) -> AIRiskOutput:
    if mode == "mock" or not api_key:
        return _mock_ai(payload)
    return _openai_ai(api_key, model, payload)


def _mock_ai(payload: dict[str, Any]) -> AIRiskOutput:
    summary = payload.get("security_summary", {})
    score = 0
    score += summary.get("risky_signins", 0) * 2
    score += summary.get("new_global_admins", 0) * 3
    score += summary.get("admins_without_mfa", 0) * 3
    score += summary.get("new_oauth_apps", 0) * 2
    if score >= 6:
        risk = "HIGH"
    elif score >= 3:
        risk = "MEDIUM"
    else:
        risk = "LOW"
    reasons = payload.get("notable_events", [])[:3]
    return AIRiskOutput(
        risk_level=risk,
        confidence=0.6,
        reasons=reasons or ["No major anomalies"],
        recommended_action="Notify customer" if risk != "LOW" else "No action",
    )


def _openai_ai(api_key: str, model: str, payload: dict[str, Any]) -> AIRiskOutput:
    url = "https://api.openai.com/v1/chat/completions"
    system = (
        "You are a SOC-light risk assessor. Return STRICT JSON with keys: "
        "risk_level, confidence, reasons, recommended_action."
    )
    response = requests.post(
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload)},
            ],
            "response_format": {"type": "json_object"},
        },
        timeout=30,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    data = json.loads(content)
    return AIRiskOutput(
        risk_level=data.get("risk_level", "LOW"),
        confidence=float(data.get("confidence", 0.0)),
        reasons=data.get("reasons", []),
        recommended_action=data.get("recommended_action", "No action"),
    )
