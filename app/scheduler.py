from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.aggregator import aggregate
from app.ai_engine import run_ai_engine
from app.alerts import AlertPayload, send_alert, should_send_alert
from app.collector import GraphCollector
from app.config import Settings
from app.normalizer import (
    normalize_admin_users,
    normalize_directory_audits,
    normalize_service_principals,
    normalize_signins,
)
from app.policy import evaluate_policy
from app.storage import insert_aggregate, insert_ai_output

logger = logging.getLogger(__name__)

ENDPOINTS = [
    "auditLogs/signIns",
    "auditLogs/directoryAudits",
    "servicePrincipals",
    "users",
]


def run_polling_cycle(settings: Settings, collector: GraphCollector) -> None:
    events = []
    for endpoint in ENDPOINTS:
        batch = collector.collect(endpoint)
        if endpoint == "auditLogs/signIns":
            events.extend(normalize_signins(batch.items))
        elif endpoint == "auditLogs/directoryAudits":
            events.extend(normalize_directory_audits(batch.items))
        elif endpoint == "servicePrincipals":
            events.extend(normalize_service_principals(batch.items))
        elif endpoint == "users":
            events.extend(normalize_admin_users(batch.items))

    aggregate_result = aggregate(events)
    aggregate_id = insert_aggregate(
        settings.sqlite_path,
        aggregate_result.window_start,
        aggregate_result.window_end,
        aggregate_result.summary,
        aggregate_result.notable_events,
    )

    policy = evaluate_policy(aggregate_result.summary)

    ai_input = {
        "tenant_size": settings.tenant_size,
        "time_window": "60m",
        "security_summary": aggregate_result.summary,
        "notable_events": aggregate_result.notable_events,
    }
    ai_output = run_ai_engine(
        settings.ai_mode,
        settings.openai_api_key,
        settings.openai_model,
        ai_input,
    )
    insert_ai_output(settings.sqlite_path, aggregate_id, ai_output.__dict__)

    reasons = policy.reasons or ai_output.reasons
    force_alert = policy.alert or ai_output.confidence < 0.4

    if force_alert and should_send_alert(settings.sqlite_path):
        payload = AlertPayload(
            title="SOC-light Alert",
            risk_level=ai_output.risk_level,
            reasons=reasons,
            recommended_action=ai_output.recommended_action,
            dashboard_url=settings.dashboard_base_url,
        )
        send_alert(
            settings.sqlite_path,
            aggregate_id,
            payload,
            settings.email_from,
            settings.email_to,
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_username,
            settings.smtp_password,
        )
        logger.info("Alert sent")
    else:
        logger.info("No alert required")


def start_scheduler(settings: Settings, collector: GraphCollector) -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_polling_cycle,
        "interval",
        minutes=settings.poll_interval_minutes,
        args=[settings, collector],
        next_run_time=datetime.now(timezone.utc),
    )
    scheduler.start()
    return scheduler
