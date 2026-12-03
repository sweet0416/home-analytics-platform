import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.plugins.lottery.application.services import LotteryService
from app.plugins.lottery.domain.sync import DrawSourcePage, DrawSyncCommand
from app.plugins.lottery.infrastructure.persistence.models import LotterySyncRunModel
from app.plugins.lottery.infrastructure.persistence.repositories import LotteryRepository
from app.shared.exceptions.base import AppError


def test_live_owner_blocks_sync_then_process_exit_allows_recovery(db_session, monkeypatch):
    database_url = str(db_session.get_bind().url)
    # The child commits its running row and holds the reservation; an abrupt termination
    # must release the OS lock without executing a finally clause or updating that row.
    child = """
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.plugins.lottery.application.services import LotteryService
with Session(create_engine(sys.argv[1])) as db:
    service = LotteryService(db)
    with service.available_sync_slot() as marker:
        service.repository.create_sync_run(game_code='dlt', source='automatic', sync_type='manual',
            requested_page=1, requested_page_size=20, source_url=None, guard_id=marker)
        db.commit()
        print('ready', flush=True)
        sys.stdin.read()
"""
    process = subprocess.Popen(
        [sys.executable, "-c", child, database_url], cwd=Path(__file__).parents[1],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    service = LotteryService(db_session)
    try:
        assert process.stdout.readline().strip() == "ready"
        with pytest.raises(AppError) as error:
            service.sync_draws(DrawSyncCommand())
        assert error.value.status_code == 409
    finally:
        process.kill()
        process.communicate(timeout=10)
    monkeypatch.setattr(service, "_build_dlt_sources", lambda _: [SimpleNamespace(base_url="fixture")])
    monkeypatch.setattr(service, "_fetch_source_page", lambda **_: DrawSourcePage("fixture", "fixture", []))
    assert service.sync_draws(DrawSyncCommand())["status"] == "success"
    rows = db_session.scalars(select(LotterySyncRunModel).order_by(LotterySyncRunModel.id)).all()
    assert [(row.status, row.error_code) for row in rows] == [
        ("failed", "LOTTERY_SYNC_INTERRUPTED"), ("success", None)
    ]


@pytest.mark.parametrize("marker", [None, "another-lock-identity"])
def test_legacy_or_foreign_running_row_cannot_be_reclaimed(db_session: Session, marker):
    repository = LotteryRepository(db_session)
    run = repository.create_sync_run(
        game_code="dlt", source="automatic", sync_type="manual", requested_page=1,
        requested_page_size=20, source_url=None, guard_id=marker,
    )
    db_session.commit()
    with pytest.raises(AppError) as error:
        LotteryService(db_session).sync_draws(DrawSyncCommand())
    assert error.value.status_code == 409
    db_session.refresh(run)
    assert run.status == "running" and run.finished_at is None
