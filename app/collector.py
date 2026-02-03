from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.graph_client import GraphClient
from app.storage import get_delta_link, set_delta_link


@dataclass
class CollectedBatch:
    endpoint: str
    items: list[dict[str, Any]]


class GraphCollector:
    def __init__(self, client: GraphClient, db_path: str) -> None:
        self.client = client
        self.db_path = db_path

    def collect(self, endpoint: str) -> CollectedBatch:
        delta_link = get_delta_link(self.db_path, endpoint)
        response = self.client.delta_query(endpoint, delta_link)
        if response.delta_link is None and delta_link is not None:
            set_delta_link(self.db_path, endpoint, None)
            response = self.client.delta_query(endpoint, None)
        if response.delta_link:
            set_delta_link(self.db_path, endpoint, response.delta_link)
        return CollectedBatch(endpoint=endpoint, items=response.items)
