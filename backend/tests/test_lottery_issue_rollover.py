import json
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.plugins.lottery.application.services import LotteryService
from app.plugins.lottery.domain.sync import DrawRecord


def add_draw(repo, issue, draw_date):
    repo.upsert_draw(DrawRecord("dlt", issue, draw_date, [1, 2, 3, 4, 5], [1, 2]))
    repo.db.commit()


def saved_ticket(repo, latest, target):
    run = repo.create_random_ticket_run(
        game_code="dlt", latest_issue_no=latest, target_issue_no=target, stage_code=None,
        sample_size=1, requested_sets=1, sample_weight=Decimal("10"),
        input_combinations_json=json.dumps([{"rank": 1, "front_numbers": [1, 2, 3, 4, 5], "back_numbers": [1, 2]}]),
        recommendations_json="[]", sample_summary_json="{}", methodology_json="[]", notes_json="[]",
    )
    repo.db.commit()
    return run


def test_new_year_rollover_uses_draw_dates_for_new_tickets_and_recommendations(db_session: Session):
    service = LotteryService(db_session)
    repo = service.repository
    add_draw(repo, "24151", date(2024, 12, 28))  # Saturday, another Monday in December.
    assert service.get_recommendations(sets=1)["target_issue_no"] == "24152"
    add_draw(repo, "24152", date(2024, 12, 30))
    assert service.get_recommendations(sets=1)["target_issue_no"] == "25001"
    assert service.get_recommendations(issue_no="001", sets=1)["target_issue_no"] == "25001"
    sample = [
        {"front_numbers": [1, 2, 3, 4, 5], "back_numbers": [1, 2]},
        {"front_numbers": [6, 7, 8, 9, 10], "back_numbers": [3, 4]},
    ]
    result = service.analyze_random_ticket_sample(combinations=sample, sets=1)
    assert result["target_issue_no"] == result["comparison"]["target_issue_no"] == "25001"
    assert repo.list_random_ticket_runs()[0].target_issue_no == "25001"


def test_legacy_ticket_is_reconciled_read_only_and_can_settle(db_session: Session):
    service = LotteryService(db_session)
    repo = service.repository
    add_draw(repo, "24152", date(2024, 12, 30))
    run = saved_ticket(repo, "24152", "24153")
    pending = service.list_random_ticket_runs()[0]
    assert pending["target_issue_no"] == pending["comparison"]["target_issue_no"] == "25001"
    assert pending["comparison"]["status"] == "pending"
    add_draw(repo, "25001", date(2025, 1, 1))
    compared = service.list_random_ticket_runs()[0]["comparison"]
    assert compared["target_draw"]["issue_no"] == "25001"
    assert compared["input_items"][0]["front_match_count"] == 5
    assert run.target_issue_no == "24153"
    # A confirmed exceptional draw takes precedence over the normal January rollover.
    add_draw(repo, "24153", date(2024, 12, 31))
    assert service.list_random_ticket_runs()[0]["comparison"]["target_draw"]["issue_no"] == "24153"


def test_exceptional_draw_and_partial_december_history(db_session: Session):
    service = LotteryService(db_session)
    repo = service.repository
    add_draw(repo, "24152", date(2024, 12, 28))
    saved_ticket(repo, "24152", "24153")
    add_draw(repo, "25001", date(2025, 1, 1))
    # A missing final Monday is not proof of a cancellation, even after January data arrives.
    pending = service.list_random_ticket_runs()[0]["comparison"]
    assert pending["target_issue_no"] == "24153"
    assert pending["status"] == "pending"
    add_draw(repo, "24153", date(2024, 12, 31))  # Imported off-schedule draw takes precedence.
    compared = service.list_random_ticket_runs()[0]["comparison"]
    assert compared["target_draw"]["issue_no"] == "24153"
    add_draw(repo, "24144", date(2024, 12, 2))
    saved_ticket(repo, "24144", "24145")
    early = next(run for run in service.list_random_ticket_runs() if run["latest_issue_no"] == "24144")
    assert early["comparison"]["status"] == "pending"
    assert early["target_issue_no"] == "24145"
