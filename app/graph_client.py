from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests


@dataclass
class GraphResponse:
    items: list[dict[str, Any]]
    delta_link: str | None


class GraphClient:
    def __init__(
        self,
        base_url: str,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        mock_mode: bool = False,
        mock_data_path: str = "./data/sample_graph",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.tenant_id = tenant_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.mock_mode = mock_mode
        self.mock_data_path = Path(mock_data_path)
        self._token: str | None = None

    def _get_token(self) -> str:
        if self.mock_mode:
            return "mock-token"
        if self._token:
            return self._token
        token_url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        }
        resp = requests.post(token_url, data=data, timeout=30)
        resp.raise_for_status()
        self._token = resp.json()["access_token"]
        return self._token

    def _mock_delta(self, endpoint: str) -> GraphResponse:
        filename = endpoint.replace("/", "_") + ".json"
        path = self.mock_data_path / filename
        payload = json.loads(path.read_text(encoding="utf-8"))
        return GraphResponse(items=payload.get("value", []), delta_link=payload.get("@odata.deltaLink"))

    def delta_query(self, endpoint: str, delta_link: str | None) -> GraphResponse:
        if self.mock_mode:
            return self._mock_delta(endpoint)

        url = delta_link or f"{self.base_url}/{endpoint}/delta"
        token = self._get_token()
        headers = {"Authorization": f"Bearer {token}"}
        backoff = 5
        for attempt in range(5):
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 429:
                time.sleep(backoff)
                backoff *= 2
                continue
            if resp.status_code in {400, 410}:
                data = resp.json()
                error_code = data.get("error", {}).get("code", "")
                if "Invalid" in error_code or "delta" in error_code.lower():
                    return GraphResponse(items=[], delta_link=None)
            resp.raise_for_status()
            payload = resp.json()
            return GraphResponse(items=payload.get("value", []), delta_link=payload.get("@odata.deltaLink"))
        raise RuntimeError("Graph API throttling: retries exhausted")
