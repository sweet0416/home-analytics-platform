"""Persist a batch alongside its page history without changing the application schema."""

import json
from datetime import timedelta

from app.core.time import utcnow
from app.plugins.lottery.infrastructure.persistence.models import LotterySyncRunModel

ACTIVE = {"queued", "running"}
# An abandoned worker must not keep the UI polling or prevent another backfill indefinitely.
# This is a per-page inactivity limit, not a limit on the overall number of pages.
STALE_AFTER = timedelta(minutes=15)


def expired(job: LotterySyncRunModel) -> bool:
    return job.status in ACTIVE and utcnow() - job.updated_at >= STALE_AFTER


def interrupt(job: LotterySyncRunModel) -> None:
    job.status = (
        "partial_success" if json.loads(job.raw_metadata_json)["executed_pages"] else "failed"
    )
    job.error_message = "回填中断，请检查已提交的页数后重试。"
    job.updated_at = job.finished_at = utcnow()
    job.failed_count += 1


def advance(job: LotterySyncRunModel, run: LotterySyncRunModel) -> None:
    """Called inside the same transaction that writes the page and its result."""
    meta = json.loads(job.raw_metadata_json)
    meta["executed_pages"] += 1
    job.raw_metadata_json = json.dumps(meta)
    job.updated_at = utcnow()
    job.fetched_count += run.fetched_count
    job.inserted_count += run.inserted_count
    job.updated_count += run.updated_count
    job.skipped_count += run.skipped_count
    job.failed_count += run.failed_count
    if run.status == "failed":
        job.status = "failed" if meta["executed_pages"] == 1 else "partial_success"
        job.error_message = f"第 {run.requested_page} 页未提交，请检查同步明细。"
    elif not run.fetched_count or meta["executed_pages"] >= meta["page_count"]:
        job.status = "partial_success" if job.failed_count else "success"
    if job.status not in ACTIVE:
        job.finished_at = job.updated_at


def describe(job: LotterySyncRunModel) -> dict[str, object]:
    meta = json.loads(job.raw_metadata_json)
    status = job.status
    message = (
        job.error_message
        or {
            "queued": "历史回填已排队。",
            "running": f"正在回填第 {job.requested_page + meta['executed_pages']} 页。",
            "success": "历史回填完成。",
            "partial_success": "部分页面回填失败。",
            "failed": "回填失败，请检查同步明细。",
        }[status]
    )
    if expired(job):
        status = "partial_success" if meta["executed_pages"] else "failed"
        message = "回填长时间没有进度，请检查已提交的页数后重试。"
    return {
        "job_id": job.id,
        "status": status,
        "message": message,
        "start_page": job.requested_page,
        "page_size": job.requested_page_size,
        "inserted_count": job.inserted_count,
        "updated_count": job.updated_count,
        "skipped_count": job.skipped_count,
        "failed_count": job.failed_count,
        **meta,
    }
