"""Process-wide pacing for read-only AniList queries only."""

import math
import time
from collections.abc import Callable
from pathlib import Path
from threading import Lock
from typing import Protocol, TypeVar

T = TypeVar("T")


class Headers(Protocol):
    def get(self, key: str, /) -> str | None: ...


class Limited(Exception):
    def __init__(self, headers: Headers):
        self.headers = headers


class Paused(RuntimeError):
    pass


def number(headers: Headers, key: str) -> float | None:
    try:
        n = float(headers.get(key) or "")
        return n if math.isfinite(n) and n >= 0 else None
    except ValueError:
        return None


def delay(headers: Headers, attempt: int) -> float:
    retry = number(headers, "Retry-After") or 0
    reset = (number(headers, "X-RateLimit-Reset") or 0) - time.time()
    wait = max(retry, reset)
    return math.ceil(wait) + 1 if wait > 0 else 65 * 2**attempt


class Gate:
    def __init__(self) -> None:
        self.lock = Lock()
        self.next_request = 0.0
        self.cooldown = 0.0

    def pause(self, marker: Path, seconds: float) -> None:
        self.cooldown = time.time() + seconds
        tmp = marker.with_suffix(".tmp")
        tmp.write_text(str(self.cooldown), encoding="ascii")
        tmp.replace(marker)

    def read(
        self,
        root: Path,
        send: Callable[[], tuple[T, Headers]],
        progress: Callable[[str], None],
        other: Callable[[], None] | None = None,
    ) -> T:
        marker = root / "anilist.retry"
        with self.lock:
            if marker.exists():
                self.cooldown = max(self.cooldown, float(marker.read_bytes()))
            for attempt in range(4):
                if self.cooldown > time.time():
                    seconds = math.ceil(self.cooldown - time.time())
                    progress(f"AniList 限流，约 {seconds} 秒后自动续采，已保留进度。")
                    if other:
                        other()
                        other = None
                wait = max(
                    self.next_request - time.monotonic(), self.cooldown - time.time()
                )
                if wait > 0:
                    time.sleep(wait)
                if self.cooldown:
                    progress("正在恢复 AniList 采集…")
                    self.cooldown = 0
                    marker.unlink(missing_ok=True)
                self.next_request = time.monotonic() + 3
                try:
                    data, headers = send()
                except Limited as exc:
                    self.pause(marker, delay(exc.headers, attempt))
                    if attempt == 3:
                        raise Paused(
                            "AniList 429，已重试 3 次。进度已保存，请稍后继续。"
                        ) from None
                    continue
                left = number(headers, "X-RateLimit-Remaining")
                limit = number(headers, "X-RateLimit-Limit")
                interval = max(3.0, 60 / limit if limit else 3)
                if left == 0:
                    self.pause(marker, delay(headers, 0))
                elif left is not None and left <= 5:
                    interval = max(interval, 60 / (left + 1))
                self.next_request = time.monotonic() + interval
                return data
        raise AssertionError("unreachable")


gate = Gate()
