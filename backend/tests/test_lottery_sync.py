import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.plugins.lottery.application import services
from app.plugins.lottery.application.services import LotteryService
from app.plugins.lottery.domain.constants import DLT_GAME_CODE
from app.plugins.lottery.domain.sync import (
    DrawRecord,
    DrawSourcePage,
    DrawSyncCommand,
    DrawValidator,
)
from app.plugins.lottery.infrastructure.persistence.repositories import LotteryRepository
from app.plugins.lottery.infrastructure.sources.five_hundred import FiveHundredDrawSource
from app.plugins.lottery.infrastructure.sources.sporttery import SportteryDrawSource
from app.shared.exceptions.base import AppError
from app.shared.exceptions.codes import ErrorCode


class FakeSportteryDrawSource:
    source = "sporttery"
    base_url = "https://example.test/dlt"

    def __init__(self, timeout_seconds: int = 30, base_url: str | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.base_url = base_url or type(self).base_url

    def fetch_page(self, page: int, page_size: int) -> DrawSourcePage:
        return DrawSourcePage(
            source=self.source,
            source_url=self.base_url,
            records=[
                DrawRecord(
                    game_code=DLT_GAME_CODE,
                    issue_no="25082",
                    draw_date=date(2026, 7, 14),
                    front_numbers=[1, 2, 3, 4, 5],
                    back_numbers=[6, 7],
                    sales_amount=Decimal("123456.78"),
                    pool_amount=Decimal("987654.32"),
                    source_url=self.base_url,
                    raw_data={"issue": "25082"},
                )
            ],
            raw_metadata={"fixture": True},
        )


class FailingSportteryDrawSource:
    source = "sporttery"
    base_url = "https://example.test/dlt"

    def __init__(self, timeout_seconds: int = 30, base_url: str | None = None) -> None:
        self.timeout_seconds = timeout_seconds
        self.base_url = base_url or type(self).base_url

    def fetch_page(self, page: int, page_size: int) -> DrawSourcePage:
        raise AppError(
            code=ErrorCode.lottery_sync_source_unavailable,
            message="source unavailable",
            status_code=502,
        )


class FakeFiveHundredDrawSource(FakeSportteryDrawSource):
    source = "500_lottery"
    base_url = "https://example.test/500-dlt"


class PagedFakeSportteryDrawSource(FakeSportteryDrawSource):
    def fetch_page(self, page: int, page_size: int) -> DrawSourcePage:
        issue_number = 25090 - page
        return DrawSourcePage(
            source=self.source,
            source_url=f"{self.base_url}?page={page}&pageSize={page_size}",
            records=[
                DrawRecord(
                    game_code=DLT_GAME_CODE,
                    issue_no=str(issue_number),
                    draw_date=date(2026, 7, page),
                    front_numbers=[1, 2, 3, 4, 5],
                    back_numbers=[6, 7],
                    sales_amount=Decimal("123456.78"),
                    pool_amount=Decimal("987654.32"),
                    source_url=self.base_url,
                    raw_data={"page": page},
                )
            ],
            raw_metadata={"page": page},
        )


def test_sync_draws_inserts_and_skips_existing_data(
    db_session: Session,
    monkeypatch,
) -> None:
    monkeypatch.setattr(services, "SportteryDrawSource", FakeSportteryDrawSource)
    LotteryRepository(db_session).ensure_dlt_seed_data()
    service = LotteryService(db_session)

    first = service.sync_draws(DrawSyncCommand(page=1, page_size=100))
    second = service.sync_draws(DrawSyncCommand(page=1, page_size=100))

    assert first["status"] == "success"
    assert first["inserted_count"] == 1
    assert first["latest_issue_no"] == "25082"
    assert second["status"] == "success"
    assert second["skipped_count"] == 1
    assert service.get_latest_draw()["issue_no"] == "25082"


def test_backfill_draws_runs_multiple_pages(
    db_session: Session,
    monkeypatch,
) -> None:
    monkeypatch.setattr(services, "SportteryDrawSource", PagedFakeSportteryDrawSource)
    LotteryRepository(db_session).ensure_dlt_seed_data()
    service = LotteryService(db_session)

    result = service.backfill_draws(start_page=1, page_count=3, page_size=50)

    assert result["status"] == "success"
    assert result["executed_pages"] == 3
    assert result["fetched_count"] == 3
    assert result["inserted_count"] == 3
    assert result["page_size"] == 50
    assert [run["requested_page"] for run in result["runs"]] == [1, 2, 3]


def test_sync_draws_returns_failed_run_when_source_is_unavailable(
    db_session: Session,
    monkeypatch,
) -> None:
    monkeypatch.setattr(services, "SportteryDrawSource", FailingSportteryDrawSource)
    monkeypatch.setattr(services, "FiveHundredDrawSource", FailingSportteryDrawSource)
    LotteryRepository(db_session).ensure_dlt_seed_data()
    service = LotteryService(db_session)

    result = service.sync_draws(DrawSyncCommand(page=1, page_size=100))

    assert result["status"] == "failed"
    assert result["failed_count"] == 1
    assert result["error_code"] == "LOTTERY_SYNC_SOURCE_UNAVAILABLE"


def test_sync_draws_uses_fallback_source_when_official_source_fails(
    db_session: Session,
    monkeypatch,
) -> None:
    monkeypatch.setattr(services, "SportteryDrawSource", FailingSportteryDrawSource)
    monkeypatch.setattr(services, "FiveHundredDrawSource", FakeFiveHundredDrawSource)
    LotteryRepository(db_session).ensure_dlt_seed_data()

    result = LotteryService(db_session).sync_draws(DrawSyncCommand(page=1, page_size=100))

    assert result["status"] == "success"
    assert result["source"] == "500_lottery"
    assert result["inserted_count"] == 1
    assert result["error_code"] is None


def test_five_hundred_source_parses_history_table() -> None:
    html = """
    <table id="tablelist">
      <tr><td>期号</td></tr>
      <tr>
        <td>26078</td>
        <td class="cfont2">02</td><td class="cfont2">13</td>
        <td class="cfont2">20</td><td class="cfont2">25</td>
        <td class="cfont2">32</td><td class="cfont4">08</td>
        <td class="cfont4">11</td><td>818,797,138</td>
        <td>5</td><td>8,216,073</td><td>181</td><td>70,136</td>
        <td>302,935,941</td><td>2026-07-13</td>
      </tr>
    </table>
    """

    records = FiveHundredDrawSource().parse_html(
        html,
        "https://datachart.500.com/dlt/history/newinc/history.php?limit=30&sort=0",
    )

    assert len(records) == 1
    assert records[0].issue_no == "26078"
    assert records[0].front_numbers == [2, 13, 20, 25, 32]
    assert records[0].back_numbers == [8, 11]
    assert records[0].pool_amount == Decimal("818797138")
    assert records[0].sales_amount == Decimal("302935941")
    assert records[0].draw_date == date(2026, 7, 13)


def test_latest_sync_run_without_data_returns_domain_error(client: TestClient) -> None:
    response = client.get("/api/v1/lottery/dlt/sync/latest")

    assert response.status_code == 404
    assert response.json()["code"] == "LOTTERY_SYNC_RUN_NOT_FOUND"


def test_confirmed_end_of_official_archive_finishes_backfill_without_fallback(db_session, monkeypatch):
    def fetch(request, timeout):
        assert "pageNo=31" in request.full_url
        return BytesIO(json.dumps({
            "success": True, "value": {"list": [], "pageNo": 31, "pages": 30}
        }).encode())

    monkeypatch.setattr("urllib.request.urlopen", fetch)
    monkeypatch.setattr(services, "FiveHundredDrawSource", FakeFiveHundredDrawSource)
    result = LotteryService(db_session).backfill_draws(start_page=31, page_count=5, page_size=100)
    assert result["executed_pages"] == 1
    assert result["status"] == "success"
    assert result["fetched_count"] == result["failed_count"] == 0
    assert result["runs"][0]["source"] == "sporttery"


@pytest.mark.parametrize("items", [[], ["invalid"]])
def test_empty_or_corrupt_first_page_is_not_accepted(monkeypatch, items):
    source = SportteryDrawSource()
    body = {"success": True, "value": {"list": items, "pageNo": 1, "pages": 30}}
    monkeypatch.setattr("urllib.request.urlopen", lambda *_, **__: BytesIO(json.dumps(body).encode()))
    with pytest.raises(AppError) as error:
        source.fetch_page(page=1, page_size=100)
    assert error.value.code == ErrorCode.lottery_sync_parse_failed


def test_malformed_numbers_and_issue_ids_are_rejected():
    with pytest.raises(AppError):
        SportteryDrawSource()._parse_numbers({"lotteryDrawResult": "01 02 03 04 05 06 07 08"})
    record = FakeSportteryDrawSource().fetch_page(1, 1).records[0]
    for issue in ("broken", "215", "26-014", "26000"):
        with pytest.raises(AppError):
            DrawValidator().validate_dlt_record(replace(record, issue_no=issue))


def test_duplicate_official_issues_trigger_fallback_before_writing(db_session, monkeypatch):
    class DuplicateSource(FakeSportteryDrawSource):
        def fetch_page(self, page, page_size):
            result = super().fetch_page(page, page_size)
            return replace(result, records=result.records * 2)

    monkeypatch.setattr(services, "SportteryDrawSource", DuplicateSource)
    monkeypatch.setattr(services, "FiveHundredDrawSource", FakeFiveHundredDrawSource)
    result = LotteryService(db_session).sync_draws(DrawSyncCommand())
    assert result["status"] == "success"
    assert result["source"] == "500_lottery"
    assert result["inserted_count"] == LotteryRepository(db_session).count_draws() == 1


def test_corrected_official_draw_updates_once_and_survives_retry(db_session, monkeypatch):
    class CorrectedSource(FakeSportteryDrawSource):
        def fetch_page(self, page, page_size):
            original = super().fetch_page(page, page_size)
            return replace(original, records=[replace(original.records[0], back_numbers=[7, 8])])

    repository = LotteryRepository(db_session)
    repository.ensure_dlt_seed_data()
    service = LotteryService(db_session)
    command = DrawSyncCommand(page=1, page_size=100)
    monkeypatch.setattr(services, "SportteryDrawSource", FakeSportteryDrawSource)
    assert service.sync_draws(command)["inserted_count"] == 1
    original_id = repository.get_draw_by_issue("25082").id

    monkeypatch.setattr(services, "SportteryDrawSource", CorrectedSource)
    assert service.sync_draws(command)["updated_count"] == 1
    assert service.sync_draws(command)["skipped_count"] == 1
    db_session.expire_all()
    assert repository.count_draws() == 1
    assert repository.get_draw_by_issue("25082").id == original_id
    assert service.get_latest_draw()["back_numbers"] == [7, 8]
