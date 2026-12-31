from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.plugins.fund.application.services import FundService
from app.plugins.fund.infrastructure.persistence.repositories import FundRepository
from app.plugins.fund.infrastructure.sources.eastmoney import FundLatestNav
from app.plugins.fund.interfaces.schemas import (
    FundNavHistorySyncRequest,
    FundNavRecordCreate,
    FundNavSyncLatestRequest,
    FundPositionCreate,
)
from app.plugins.fund.jobs import scheduler


def _position(service: FundService, code: str, account: str, nav: str | None = None) -> None:
    service.create_position(
        FundPositionCreate(
            fund_code=code, fund_name=code, fund_type="QDII", account_name=account,
            shares=Decimal("100"), cost_price=Decimal("1"),
            current_nav=Decimal(nav) if nav else None,
        )
    )


def _quote(code: str, day: int, nav: str) -> FundNavRecordCreate:
    return FundNavRecordCreate(
        fund_code=code, fund_name=code, fund_type="QDII",
        unit_nav=Decimal(nav), nav_date=date(2026, 1, day),
    )


def _source_quote(code: str, day: int, nav: str) -> FundLatestNav:
    return FundLatestNav(
        fund_code=code, fund_name=code, fund_type="QDII",
        nav_date=date(2026, 1, day), unit_nav=Decimal(nav), accumulated_nav=None,
        source="test", source_url="https://example.invalid",
    )


def test_positions_follow_latest_remaining_quote_across_ingestion_paths(db_session: Session):
    source = SimpleNamespace(
        fetch_latest=lambda **_: _source_quote("001", 3, "1.1"),
        fetch_history=lambda **_: [_source_quote("001", 1, "1"), _source_quote("001", 2, "1.05")],
    )
    service = FundService(FundRepository(db_session), nav_source=source)
    _position(service, "001", "first")
    _position(service, "001", "second")
    latest = service.create_nav_record(_quote("001", 5, "1.20"))
    service.create_nav_record(_quote("001", 4, "1.15"))
    assert service.get_holding_summary().current_value == 240
    service.sync_latest_nav(FundNavSyncLatestRequest(fund_code="001"))
    assert service.get_holding_summary().current_value == 240
    service.sync_nav_history(FundNavHistorySyncRequest(fund_code="001"))
    assert service.get_holding_summary().current_value == 240
    service.create_nav_record(_quote("001", 5, "1.30"))
    assert service.get_holding_summary().current_value == 260
    service.delete_nav_record(latest.id)
    assert service.get_holding_summary().current_value == 230
    assert all(p.current_nav == Decimal("1.15") for p in service.list_positions())


@pytest.mark.parametrize("delete_latest", [False, True])
def test_delete_quote_only_updates_accounts_matching_removed_price(
    db_session: Session, delete_latest: bool,
):
    service = FundService(FundRepository(db_session))
    _position(service, "001", "cached")
    old = service.create_nav_record(_quote("001", 1, "1.00"))
    latest = service.create_nav_record(_quote("001", 2, "1.20"))
    _position(service, "001", "manual", "1.50")
    _position(service, "001", "empty")
    _position(service, "001", "stale", "1.00")
    service.delete_nav_record(latest.id if delete_latest else old.id)
    remaining = old.unit_nav if delete_latest else latest.unit_nav
    assert {p.account_name: p.current_nav for p in service.list_positions()} == {
        "cached": remaining, "manual": Decimal("1.50"), "empty": None, "stale": remaining,
    }


def test_delete_only_quote_clears_cached_price_but_preserves_manual_price(db_session: Session):
    service = FundService(FundRepository(db_session))
    _position(service, "001", "cached")
    only = service.create_nav_record(_quote("001", 3, "1.20"))
    _position(service, "001", "manual", "1.50")
    _position(service, "002", "other", "2")
    service.delete_nav_record(only.id)
    assert {p.account_name: p.current_nav for p in service.list_positions()} == {
        "cached": None, "manual": Decimal("1.50"), "other": Decimal("2"),
    }
    summary = service.get_holding_summary()
    assert summary.valued_position_count == 2
    assert summary.current_value == 350


@pytest.fixture()
def job(db_session: Session, monkeypatch: pytest.MonkeyPatch):
    settings = SimpleNamespace(fund_nav_sync_max_workers=1, fund_lookthrough_target_links_json="[]")
    monkeypatch.setattr(scheduler, "SessionLocal", sessionmaker(bind=db_session.get_bind()))
    monkeypatch.setattr(scheduler, "get_settings", lambda: settings)
    for name in ("_last_run", "_completed_date", "_pending"):
        monkeypatch.setattr(scheduler, name, None)
    monkeypatch.setattr(FundService, "get_daily_report", Mock(return_value=object()))
    snapshot = Mock(return_value=SimpleNamespace(report_date=date(2026, 1, 5)))
    monkeypatch.setattr(scheduler, "_save_daily_report_snapshot", snapshot)
    notify = Mock(return_value="sent")
    monkeypatch.setattr(scheduler, "_send_daily_report_notification", notify)
    calls = Counter()

    def fetch(self, code, fund_type):
        calls[code] += 1
        if code == "002" and calls[code] == 1:
            raise TimeoutError("fixture")
        return _source_quote(code, 5, "1.20")

    monkeypatch.setattr(FundService, "_fetch_latest_nav", fetch)
    repo = FundRepository(db_session)
    service = FundService(repo)
    _position(service, "001", "first")
    _position(service, "002", "second")
    service.create_nav_record(_quote("002", 5, "1.20"))
    return SimpleNamespace(
        calls=calls, notify=notify, snapshot=snapshot, repo=repo,
        now=datetime.now(ZoneInfo(scheduler.TIMEZONE)),
    )


@pytest.mark.parametrize("restart", [False, True])
def test_partial_retry_with_no_new_dates_finishes_once(job, restart: bool) -> None:
    scheduler._run_scheduled_fund_nav_sync()
    assert scheduler._last_run["status"] == "partial"
    assert scheduler._last_run["updated"] == 1
    assert scheduler._completed_date is None
    job.notify.assert_not_called()
    job.snapshot.assert_not_called()
    if restart:
        scheduler._restore_runs(job.repo, job.now.date())
        assert scheduler._completed_date is None
    scheduler._run_scheduled_fund_nav_sync()
    assert job.calls == {"001": 2 if restart else 1, "002": 2}
    assert scheduler._last_run["status"] == "succeeded"
    assert scheduler._last_run["succeeded"] == 2
    assert scheduler._last_run["updated"] == 0
    for _ in range(2):
        scheduler._restore_runs(job.repo, job.now.date())
        scheduler._run_scheduled_fund_nav_sync()
        assert scheduler._last_run["skipped"] is True
    job.notify.assert_called_once()
    job.snapshot.assert_called_once()


def test_legacy_skipped_run_does_not_hide_partial_or_duplicate_push(job) -> None:
    for skipped in (False, True):
        job.repo.create_nav_sync_run(
            trigger_type="scheduled", status="succeeded" if skipped else "partial",
            started_at=job.now, finished_at=job.now,
            total=0 if skipped else 2, succeeded=int(not skipped), failed=int(not skipped),
            updated=int(not skipped), skipped=skipped,
            message="skipped" if skipped else "Daily report notification: bark sent.",
        )
    job.repo.commit()
    scheduler._restore_runs(job.repo, job.now.date())
    assert scheduler._last_run["status"] == "partial"
    assert scheduler._completed_date is None
    scheduler._run_scheduled_fund_nav_sync()
    scheduler._run_scheduled_fund_nav_sync()
    assert job.calls == {"001": 1, "002": 2}
    assert scheduler._completed_date == job.now.date()
    job.notify.assert_not_called()
