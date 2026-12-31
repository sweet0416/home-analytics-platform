"""Batch status must stay distinct from the page history, including on rollback."""

import json
from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy.orm import Session

from app.plugins.lottery.application import backfill
from app.plugins.lottery.application.services import LotteryService
from app.plugins.lottery.domain.sync import DrawRecord, DrawSourcePage, DrawSyncCommand
from app.plugins.lottery.interfaces import router as endpoints
from app.shared.exceptions.base import AppError
from app.shared.exceptions.codes import ErrorCode


def draw(issue: int) -> DrawRecord:
    return DrawRecord(
        game_code="dlt",
        issue_no=str(25011 + issue),
        draw_date=date(2025, 2, issue),
        front_numbers=[1, 2, 3, 4, 5],
        back_numbers=[6, 7],
    )


@pytest.fixture()
def service(db_session, monkeypatch):
    svc = LotteryService(db_session)
    svc.repository.ensure_dlt_seed_data()
    monkeypatch.setattr(
        LotteryService,
        "_build_dlt_sources",
        staticmethod(lambda settings: [SimpleNamespace(base_url="fixture")]),
    )
    monkeypatch.setattr(
        LotteryService,
        "_fetch_source_page",
        staticmethod(lambda *, page, **kw: DrawSourcePage("fixture", "fixture", [draw(page)])),
    )
    return svc


def enqueue(service):
    return service.queue_backfill(start_page=2, page_count=3, page_size=20, force=False)


def test_batch_queue_identity_and_progress_survive_refresh(service, db_session, monkeypatch):
    queued = enqueue(service)
    job_id = queued["job_id"]
    assert queued["status"] == "queued"
    assert service.repository.get_latest_sync_run() is None
    with pytest.raises(AppError) as exc:
        enqueue(service)
    assert exc.value.status_code == 409

    # A queued aggregate is not itself a page writer. Regular sync may still acquire its slot.
    assert service.sync_draws(DrawSyncCommand(sync_type="scheduled"))["status"] == "success"
    observed = []

    def read_progress(*, page, **kw):
        with Session(db_session.get_bind()) as reader:
            latest = LotteryService(reader).repository.get_backfill_job()
            info = backfill.describe(latest)
            observed.append((info["status"], info["executed_pages"], info["inserted_count"]))
            with pytest.raises(AppError) as busy:
                LotteryService(reader).sync_draws(DrawSyncCommand(sync_type="scheduled"))
            assert busy.value.status_code == 409
        return DrawSourcePage("fixture", "fixture", [draw(page)])

    monkeypatch.setattr(service, "_fetch_source_page", read_progress)
    service.run_backfill_job(job_id)
    service.run_backfill_job(job_id)
    assert observed == [("running", 0, 0), ("running", 1, 1), ("running", 2, 2)]
    first = backfill.describe(service.repository.get_backfill_job(job_id))
    assert first["status"] == "success"
    assert first["executed_pages"] == first["inserted_count"] == 3
    rows, total = service.repository.list_sync_runs()
    assert total == 4
    assert all(row.sync_type in ("scheduled", "backfill") for row in rows)
    assert enqueue(service)["job_id"] != job_id
    assert backfill.describe(service.repository.get_backfill_job(job_id)) == first


@pytest.mark.parametrize("failure", ["source", "unexpected"])
def test_rollback_excludes_uncommitted_counts_and_preserves_first_page(
    service,
    db_session,
    monkeypatch,
    failure,
):
    queued = enqueue(service)
    monkeypatch.setattr(
        service,
        "_fetch_source_page",
        lambda *, page, **kw: DrawSourcePage(
            "fixture", "fixture", [draw(2)] if page == 2 else [draw(3), draw(4)]
        ),
    )
    upsert = service.repository.upsert_draw

    def fail_second_write(record, **kw):
        if record.issue_no == draw(4).issue_no:
            if failure == "source":
                raise AppError(ErrorCode.lottery_sync_source_unavailable, "fixture error", 502)
            raise RuntimeError("fixture error")
        return upsert(record, **kw)

    monkeypatch.setattr(service.repository, "upsert_draw", fail_second_write)
    service.run_backfill_job(queued["job_id"])
    with Session(db_session.get_bind()) as reader:
        fresh = LotteryService(reader)
        assert fresh.repository.get_draw_by_issue(draw(2).issue_no) is not None
        assert fresh.repository.get_draw_by_issue(draw(3).issue_no) is None
        job = backfill.describe(fresh.repository.get_backfill_job())
        assert job["status"] == "partial_success"
        assert (job["executed_pages"], job["inserted_count"]) == (2, 1)
        row = fresh.repository.get_latest_sync_run()
        result = fresh.get_latest_sync_run()
        assert result["status"] == "failed" and result["latest_issue_no"] is None
        assert result["inserted_count"] == result["updated_count"] == 0
        assert [item["action"] for item in result["details"]] == ["failed", "failed"]
        assert json.loads(row.raw_metadata_json)["attempted"][0]["action"] == "inserted"


@pytest.mark.parametrize("claimed", [False, True])
def test_stale_batch_becomes_retryable_without_replaying_old_work(service, db_session, claimed):
    job_id = enqueue(service)["job_id"]
    if claimed:
        assert service.repository.claim_backfill_job(job_id, backfill.STALE_AFTER)
    job = service.repository.get_backfill_job(job_id)
    job.updated_at -= backfill.STALE_AFTER
    db_session.commit()
    assert backfill.describe(job)["status"] == "failed"
    replacement = enqueue(service)
    assert replacement["job_id"] != job_id
    service.run_backfill_job(job_id)
    assert service.repository.get_latest_sync_run() is None
    assert service.repository.get_backfill_job(job_id).status == "failed"


def test_status_reports_queued_batch_even_before_first_page(
    client,
    service,
    monkeypatch,
):
    monkeypatch.setattr(endpoints, "_run_backfill_task", lambda job_id: None)
    url = "/api/v1/lottery/dlt/sync"
    queued = client.post(f"{url}/backfill/start", json={"start_page": 2}).json()["data"]
    assert queued["status"] == "queued"
    assert client.get(f"{url}/status").json()["data"]["backfill_job"] == queued
    assert client.post(f"{url}/backfill/start", json={}).status_code == 409
    service.run_backfill_job(queued["job_id"])
    status = client.get(f"{url}/status", params={"backfill_job_id": queued["job_id"]})
    job = status.json()["data"]["backfill_job"]
    assert job["job_id"] == queued["job_id"]
    assert job["status"] == "success" and job["executed_pages"] == 3
    assert client.get(f"{url}/runs").json()["data"]["pagination"]["total"] == 3


def test_queued_worker_defers_to_an_existing_sync_writer(service, db_session):
    job_id = enqueue(service)["job_id"]
    with Session(db_session.get_bind()) as writer:
        with LotteryService(writer).available_sync_slot():
            service.run_backfill_job(job_id)
        job = backfill.describe(service.repository.get_backfill_job(job_id))
        assert job["status"] == "failed"
        assert job["executed_pages"] == 0
    assert enqueue(service)["job_id"] != job_id
