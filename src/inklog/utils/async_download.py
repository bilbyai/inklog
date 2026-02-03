"""Async download helpers."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path

import aiofiles
import httpx

from inklog.models import DocumentInfo, DownloadResult, DownloadStatus
from inklog.utils.concurrency import get_semaphore


async def _download_one(
    client: httpx.AsyncClient,
    document: DocumentInfo,
    output_dir: Path,
    semaphore: asyncio.Semaphore,
) -> DownloadResult:
    async with semaphore:
        try:
            file_path = output_dir / document.local_path
            if file_path.exists():
                return DownloadResult(
                    document=document,
                    success=True,
                    status=DownloadStatus.SKIPPED,
                    file_size=file_path.stat().st_size,
                )

            response = await client.get(document.url, follow_redirects=True)
            if response.status_code == 404:
                return DownloadResult(
                    document=document,
                    success=False,
                    status=DownloadStatus.NOT_FOUND,
                    error="Document not found (404)",
                )
            response.raise_for_status()

            content = response.content
            if len(content) < 100 or not content.startswith(b"%PDF"):
                error_msg = content.decode("utf-8", errors="ignore").strip()
                normalized_error = error_msg.lower()
                if "file does not exist" in normalized_error:
                    return DownloadResult(
                        document=document,
                        success=False,
                        status=DownloadStatus.NOT_FOUND,
                        error="Document not found",
                    )
                return DownloadResult(
                    document=document,
                    success=False,
                    status=DownloadStatus.FAILED,
                    error=f"Not a valid PDF (server returned: {error_msg[:100]})",
                )

            file_path.parent.mkdir(parents=True, exist_ok=True)

            async with aiofiles.open(file_path, "wb") as handle:
                await handle.write(content)

            return DownloadResult(
                document=document,
                success=True,
                status=DownloadStatus.SUCCESS,
                file_size=len(content),
            )
        except httpx.HTTPStatusError as exc:
            return DownloadResult(
                document=document,
                success=False,
                status=DownloadStatus.FAILED,
                error=f"HTTP {exc.response.status_code}",
            )
        except Exception as exc:
            error_msg = str(exc) if str(exc) else f"{type(exc).__name__}: {repr(exc)}"
            return DownloadResult(
                document=document,
                success=False,
                status=DownloadStatus.FAILED,
                error=error_msg,
            )


async def download_documents(
    documents: list[DocumentInfo],
    output_dir: Path,
    verify_ssl: bool = True,
    on_result: Callable[[DownloadResult], None] | None = None,
    semaphore: asyncio.Semaphore | None = None,
) -> list[DownloadResult]:
    timeout_config = httpx.Timeout(connect=60.0, read=60.0, write=60.0, pool=60.0)
    if semaphore is None:
        semaphore = get_semaphore()

    async with httpx.AsyncClient(timeout=timeout_config, verify=verify_ssl) as client:
        tasks = [
            asyncio.create_task(_download_one(client, document, output_dir, semaphore))
            for document in documents
        ]
        results: list[DownloadResult] = []
        for task in asyncio.as_completed(tasks):
            result = await task
            if on_result:
                on_result(result)
            results.append(result)
        return results
