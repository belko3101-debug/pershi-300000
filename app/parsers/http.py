"""Polite HTTP client: one request at a time per client, random pauses, normal UA.

It does NOT try to get around anti-bot protection: if a site answers with a
challenge page, BlockedError is raised and the admin is notified.
"""
from __future__ import annotations

import asyncio
import random

import httpx

from app.config import settings

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Version/18.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0",
]

CHALLENGE_MARKERS = (
    "cf-chl",
    "challenge-platform",
    "Just a moment...",
    "Csak egy gyors ellenőrzés",
    "awswaf",
    "captcha-delivery",
)


def looks_like_challenge(resp: httpx.Response) -> bool:
    if resp.headers.get("cf-mitigated") == "challenge":
        return True
    if resp.headers.get("x-amzn-waf-action") in {"challenge", "captcha"}:
        return True
    if resp.status_code in (202, 403, 429, 503):
        head = resp.text[:20000]
        return any(m in head for m in CHALLENGE_MARKERS) or not head.strip()
    return False


class PoliteClient:
    def __init__(self, delay_min: float | None = None, delay_max: float | None = None):
        self.delay_min = settings.request_delay_min if delay_min is None else delay_min
        self.delay_max = settings.request_delay_max if delay_max is None else delay_max
        self._lock = asyncio.Lock()
        self._first = True
        self._client = httpx.AsyncClient(
            headers={
                "User-Agent": random.choice(USER_AGENTS),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "hu-HU,hu;q=0.9,en;q=0.8",
            },
            timeout=httpx.Timeout(30.0),
            follow_redirects=True,
            http2=False,
        )

    async def get_html(self, url: str) -> str:
        # Lazy import to avoid a cycle (base imports http)
        from app.parsers.base import BlockedError, ParserError

        async with self._lock:
            if not self._first:
                await asyncio.sleep(random.uniform(self.delay_min, self.delay_max))
            self._first = False
            try:
                resp = await self._client.get(url)
            except httpx.HTTPError as e:
                raise ParserError(f"network error for {url}: {e!r}") from e
        if looks_like_challenge(resp):
            raise BlockedError(f"anti-bot challenge (HTTP {resp.status_code}) at {url}")
        if resp.status_code >= 400:
            raise ParserError(f"HTTP {resp.status_code} for {url}")
        return resp.text

    async def page_status(self, url: str) -> tuple[int, str]:
        """(HTTP status, final URL after redirects) of a page; network errors raise ParserError."""
        from app.parsers.base import BlockedError, ParserError

        async with self._lock:
            if not self._first:
                await asyncio.sleep(random.uniform(self.delay_min, self.delay_max))
            self._first = False
            try:
                resp = await self._client.get(url)
            except httpx.HTTPError as e:
                raise ParserError(f"network error for {url}: {e!r}") from e
        if looks_like_challenge(resp):
            raise BlockedError(f"anti-bot challenge (HTTP {resp.status_code}) at {url}")
        return resp.status_code, str(resp.url)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        await self.aclose()
