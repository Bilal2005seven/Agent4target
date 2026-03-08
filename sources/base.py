"""Abstract base class for all evidence collectors."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import requests
from tenacity import retry, stop_after_attempt, wait_exponential


class BaseCollector(ABC):
    SOURCE_NAME: str = "unknown"

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "Agent4Target/0.1 (drug-target-research)"

    @abstractmethod
    def collect(self, ensembl_id: str, gene_symbol: str) -> dict[str, Any]:
        """Return raw evidence dict keyed by source fields."""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _get(self, url: str, params: dict | None = None) -> requests.Response:
        resp = self.session.get(url, params=params, timeout=self.timeout)
        resp.raise_for_status()
        return resp

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _post(self, url: str, json: dict | None = None) -> requests.Response:
        resp = self.session.post(url, json=json, timeout=self.timeout)
        resp.raise_for_status()
        return resp

    def _graphql(self, endpoint: str, query: str, variables: dict | None = None) -> dict:
        payload: dict[str, Any] = {"query": query}
        if variables:
            payload["variables"] = variables
        resp = self._post(endpoint, json=payload)
        data = resp.json()
        if "errors" in data:
            raise RuntimeError(f"GraphQL errors from {endpoint}: {data['errors']}")
        return data.get("data", {})
