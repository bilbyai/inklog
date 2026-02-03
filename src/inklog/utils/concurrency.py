"""Global concurrency controller for downloads."""

from __future__ import annotations

import asyncio

_max_concurrent = 16
_semaphore = asyncio.Semaphore(_max_concurrent)


def set_max_concurrent(value: int) -> None:
    global _max_concurrent, _semaphore
    if value < 1:
        raise ValueError("max_concurrent must be at least 1")
    _max_concurrent = value
    _semaphore = asyncio.Semaphore(_max_concurrent)


def get_max_concurrent() -> int:
    return _max_concurrent


def get_semaphore() -> asyncio.Semaphore:
    return _semaphore
