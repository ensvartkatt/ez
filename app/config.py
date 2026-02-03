from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class Settings:
    tenant_id: str
    client_id: str
    client_secret: str
    graph_base_url: str
    poll_interval_minutes: int
    sqlite_path: str
    dashboard_base_url: str
    email_from: str
    email_to: str
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    ai_mode: str
    openai_api_key: str
    openai_model: str
    tenant_size: int
    graph_mock: bool

    @property
    def poll_interval(self) -> timedelta:
        return timedelta(minutes=self.poll_interval_minutes)


def load_settings() -> Settings:
    return Settings(
        tenant_id=os.getenv("TENANT_ID", "example-tenant-id"),
        client_id=os.getenv("CLIENT_ID", "example-client-id"),
        client_secret=os.getenv("CLIENT_SECRET", "example-client-secret"),
        graph_base_url=os.getenv("GRAPH_BASE_URL", "https://graph.microsoft.com/v1.0"),
        poll_interval_minutes=int(os.getenv("POLL_INTERVAL_MINUTES", "60")),
        sqlite_path=os.getenv("SQLITE_PATH", "./soc_light.db"),
        dashboard_base_url=os.getenv("DASHBOARD_BASE_URL", "http://localhost:8000"),
        email_from=os.getenv("EMAIL_FROM", "soc-light@example.com"),
        email_to=os.getenv("EMAIL_TO", "security@example.com"),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=os.getenv("SMTP_USERNAME", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        ai_mode=os.getenv("AI_MODE", "mock"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        tenant_size=int(os.getenv("TENANT_SIZE", "180")),
        graph_mock=os.getenv("GRAPH_MOCK", "false").lower() == "true",
    )
