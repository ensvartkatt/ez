from __future__ import annotations

from fastapi import FastAPI

from app.storage import aggregates_last_24h, latest_ai_output, latest_alert, latest_aggregate


def create_app(db_path: str) -> FastAPI:
    app = FastAPI(title="SOC-light Dashboard API")

    @app.get("/status")
    def status() -> dict[str, str]:
        ai_output = latest_ai_output(db_path)
        if not ai_output:
            return {"status": "green"}
        risk = ai_output.get("risk_level", "LOW")
        if risk == "HIGH":
            return {"status": "red"}
        if risk == "MEDIUM":
            return {"status": "yellow"}
        return {"status": "green"}

    @app.get("/alerts/latest")
    def alerts_latest() -> dict:
        return latest_alert(db_path) or {}

    @app.get("/summary/latest")
    def summary_latest() -> dict:
        return latest_aggregate(db_path) or {}

    @app.get("/summary/24h")
    def summary_24h() -> dict:
        return {"aggregations": aggregates_last_24h(db_path)}

    return app
