"""Download helpers shared by publisher modules.

Every retrieval returns a :class:`DownloadResult` with one of the statuses
``downloaded``, ``cached``, ``manual_download_required`` or ``failed``.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any

import requests

DOWNLOADED = "downloaded"
CACHED = "cached"
MANUAL = "manual_download_required"
FAILED = "failed"
STATUSES = (DOWNLOADED, CACHED, MANUAL, FAILED)


@dataclass
class DownloadResult:
    source_id: str
    status: str
    message: str = ""
    paths: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"invalid status {self.status!r}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SourceUnavailable(RuntimeError):
    """Raised when an official endpoint cannot be reached (timeout/403/5xx)."""


def make_session(cfg: dict[str, Any]) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": cfg["sources"]["http"]["user_agent"]})
    return s


def http_request(session: requests.Session, cfg: dict[str, Any], method: str, url: str,
                 **kwargs: Any) -> requests.Response:
    """Polite request with timeout, bounded retries and backoff.

    4xx responses other than 429 are not retried (access controls are respected,
    never circumvented).
    """
    http = cfg["sources"]["http"]
    timeout = kwargs.pop("timeout", http["timeout_seconds"])
    last_exc: Exception | None = None
    for attempt in range(1, int(http["retries"]) + 1):
        try:
            resp = session.request(method, url, timeout=timeout, **kwargs)
            if resp.status_code == 429 or resp.status_code >= 500:
                last_exc = SourceUnavailable(f"HTTP {resp.status_code} from {url}")
            elif resp.status_code >= 400:
                raise SourceUnavailable(f"HTTP {resp.status_code} from {url} (access refused; not retried)")
            else:
                return resp
        except requests.RequestException as exc:
            last_exc = exc
        if attempt < int(http["retries"]):
            time.sleep(float(http["backoff_seconds"]) * attempt)
    raise SourceUnavailable(f"{url}: {last_exc}")
