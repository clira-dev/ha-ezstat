"""Tiny client for the documented EzStat v1 API (https://ezstat.dev/docs)."""
from __future__ import annotations

import logging
from urllib.parse import quote

import aiohttp

from .const import API_BASE

_LOGGER = logging.getLogger(__name__)
TIMEOUT = aiohttp.ClientTimeout(total=10)


class EzStatAuthError(Exception):
    """Key rejected."""


class EzStatClient:
    def __init__(self, session: aiohttp.ClientSession, api_key: str) -> None:
        self._session = session
        self._headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async def validate(self) -> None:
        """GET /api/v1/stats: 200 means the key works."""
        async with self._session.get(f"{API_BASE}/api/v1/stats", headers=self._headers, timeout=TIMEOUT) as r:
            if r.status in (401, 403):
                raise EzStatAuthError
            r.raise_for_status()

    async def send(self, stat: str, *, value: float | None = None, count: int | None = None) -> bool:
        kind, body = ("value", {"value": value}) if value is not None else ("count", {"count": count or 1})
        url = f"{API_BASE}/api/v1/stats/{quote(stat, safe='')}/{kind}"
        try:
            async with self._session.post(url, json=body, headers=self._headers, timeout=TIMEOUT) as r:
                if r.status >= 400:
                    _LOGGER.warning("EzStat rejected %s: %s %s", stat, r.status, (await r.text())[:200])
                    return False
                return True
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.warning("EzStat send failed for %s: %s", stat, err)
            return False
