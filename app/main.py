from __future__ import annotations

import logging

import uvicorn

from app.config import load_settings
from app.dashboard_api import create_app
from app.graph_client import GraphClient
from app.collector import GraphCollector
from app.scheduler import start_scheduler
from app.storage import init_db


logging.basicConfig(level=logging.INFO)


def run() -> None:
    settings = load_settings()
    init_db(settings.sqlite_path)
    client = GraphClient(
        settings.graph_base_url,
        settings.tenant_id,
        settings.client_id,
        settings.client_secret,
        mock_mode=settings.graph_mock,
    )
    collector = GraphCollector(client, settings.sqlite_path)
    start_scheduler(settings, collector)
    app = create_app(settings.sqlite_path)
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    run()
