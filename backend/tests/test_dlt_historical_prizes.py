import json
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.plugins.lottery.application.services import LotteryService
from app.plugins.lottery.domain.constants import DLT_GAME_CODE
from app.plugins.lottery.domain.prizes import prize_tier
from app.plugins.lottery.domain.sync import DrawRecord
from app.plugins.lottery.infrastructure.persistence.models import LotteryReplayRunModel
from app.plugins.lottery.infrastructure.persistence.repositories import LotteryRepository

REPLAY = "/api/v1/lottery/dlt/analysis/replay"


@pytest.mark.parametrize(
    ("issues", "tiers"),
    [
        (("07001", "14051"), ("52", "51", "50", "42", "41", "40 32", "31 22", "30 21 12 02")),
        (("14052", "19018"), ("52", "51", "50 42", "41 32", "40 31 22", "30 21 12 02")),
        (("19019", "26013"), ("52", "51", "50", "42", "41", "32", "40", "31 22", "30 21 12 02")),
        (("26014", "26100"), ("52", "51", "50 42", "41", "40 32", "31 22", "30 21 12 02")),
    ],
    ids=["original-eight", "2014-six", "2019-nine", "2026-seven"],
)
def test_all_front_and_back_matches_at_rule_boundaries(issues, tiers) -> None:
    # Each pair specifies the front and back matches for this tier, from first down.
    expected = {pair: tier for tier, pairs in enumerate(tiers, start=1) for pair in pairs.split()}
    for issue_no in issues:
        for front in range(6):
            for back in range(3):
                assert prize_tier(issue_no, front, back) == expected.get(f"{front}{back}"), (
                    issue_no,
                    front,
                    back,
                )


def seed_draws(db_session: Session) -> None:
    repo = LotteryRepository(db_session)
    repo.ensure_dlt_seed_data()
    for issue_no, draw_date in [
        ("18019", date(2018, 2, 14)),
        ("19018", date(2019, 2, 18)),
        ("19019", date(2019, 2, 20)),
    ]:
        repo.upsert_draw(
            DrawRecord(
                game_code=DLT_GAME_CODE,
                issue_no=issue_no,
                draw_date=draw_date,
                front_numbers=[1, 2, 3, 4, 5],
                back_numbers=[1, 2],
            )
        )
    db_session.commit()


def ticket(front_hits: int, back_hits: int, rank: int) -> dict:
    return {
        "rank": rank,
        "front_numbers": list(range(1, front_hits + 1)) + list(range(10, 15 - front_hits)),
        "back_numbers": list(range(1, back_hits + 1)) + list(range(9, 11 - back_hits)),
    }


@pytest.mark.parametrize(
    ("inputs", "candidates", "best", "candidate_best", "summary_phrase"),
    [
        ([(2, 0), (0, 2)], [(2, 0)], ("0+2", 9), ("2+0", None), "高于二次候选"),
        ([(4, 0)], [(4, 0), (3, 2)], ("4+0", 7), ("3+2", 6), "高于老板原始票"),
        ([(0, 2)], [(3, 0)], ("0+2", 9), ("3+0", 9), "奖级相同"),
        ([(1, 0)], [(2, 0)], ("1+0", None), ("2+0", None), "均未中奖"),
    ],
)
def test_saved_random_tickets_settle_by_award(
    db_session: Session, inputs, candidates, best, candidate_best, summary_phrase
) -> None:
    seed_draws(db_session)
    LotteryRepository(db_session).create_random_ticket_run(
        game_code=DLT_GAME_CODE,
        target_issue_no="19019",
        latest_issue_no="19018",
        stage_code=None,
        sample_size=2,
        requested_sets=len(candidates),
        sample_weight=Decimal(1),
        input_combinations_json=json.dumps([ticket(*hits, i) for i, hits in enumerate(inputs, 1)]),
        recommendations_json=json.dumps([ticket(*hits, i) for i, hits in enumerate(candidates, 1)]),
        sample_summary_json="{}",
        methodology_json="[]",
        notes_json="[]",
    )
    db_session.commit()
    comparison = LotteryService(db_session).list_random_ticket_runs()[0]["comparison"]
    assert comparison["status"] == "settled"
    for name, expected in (("input_best", best), ("recommendation_best", candidate_best)):
        assert (comparison[name]["match_key"], comparison[name]["prize_tier"]) == expected
    assert summary_phrase in comparison["summary"]


def test_saved_ticket_survives_request_close_and_settles_after_draw(
    client: TestClient, db_session: Session
) -> None:
    seed_draws(db_session)
    endpoint = "/api/v1/lottery/dlt/analysis/random-ticket"
    saved = client.post(
        endpoint, json={"combinations": [ticket(2, 0, 1), ticket(0, 2, 2)], "sets": 1}
    )
    assert saved.status_code == 200, saved.text
    receipt = saved.json()["data"]
    assert receipt["run_id"] and receipt["comparison"]["status"] == "pending"
    # The app closes its request-scoped session after every HTTP response.
    db_session.close()
    response = client.get(f"{endpoint}/runs")
    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["data"]] == [receipt["run_id"]]

    LotteryRepository(db_session).upsert_draw(
        DrawRecord(
            game_code=DLT_GAME_CODE,
            issue_no=receipt["target_issue_no"],
            draw_date=date(2019, 2, 23),
            front_numbers=[1, 2, 3, 4, 5],
            back_numbers=[1, 2],
        )
    )
    db_session.commit()
    db_session.close()
    response = client.get(f"{endpoint}/runs")
    assert response.status_code == 200, response.text
    comparison = response.json()["data"][0]["comparison"]
    assert comparison["status"] == "settled"
    assert (comparison["input_best"]["match_key"], comparison["input_best"]["prize_tier"]) == (
        "0+2",
        9,
    )


@pytest.fixture
def saved_replay(client: TestClient, db_session: Session) -> dict:
    seed_draws(db_session)
    response = client.post(
        REPLAY,
        json={
            "target_issue_no": "19019",
            "sets": 2,
            "sample_limit": 20,
            "same_period_count": 4,
            "baseline_simulations": 100,
            "seed": 42,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_reopened_replay_keeps_baseline_and_actual_same_period_sample(
    client: TestClient, saved_replay: dict
) -> None:
    response = client.get(f"{REPLAY}/runs/{saved_replay['run_id']}")
    assert response.status_code == 200, response.text
    detail = response.json()["data"]
    assert saved_replay["baseline"]["average_front_match"] > 0
    assert saved_replay["baseline"]["average_back_match"] > 0
    assert saved_replay["baseline"]["any_prize_rate"] > 0
    assert detail["baseline"] == saved_replay["baseline"]
    assert detail["same_period_count"] == saved_replay["same_period_count"] == 1
    assert detail["same_period_deviation"] == saved_replay["same_period_deviation"]


@pytest.mark.parametrize("old_average", [None, 0.0, 1.5])
def test_legacy_replay_keeps_unknowns_and_resettles_historical_awards(
    client: TestClient, db_session: Session, saved_replay: dict, old_average
) -> None:
    run_id = saved_replay["run_id"]
    run = db_session.get(LotteryReplayRunModel, run_id)
    run.result_summary_json = json.dumps(
        {
            "best_match_key": "4+0",
            "best_baseline_percentile": 87.0,
            "baseline_average_score": old_average,
        }
    )
    # A historical nine-tier draw. Legacy cached awards could be stale or absent.
    ordered = sorted(run.generated_sets, key=lambda item: item.rank)
    for row, front, back, stale_tier in zip(ordered, [4, 3], [0, 2], [4, None], strict=True):
        numbers = ticket(front, back, row.rank)
        row.front_numbers_json = json.dumps(numbers["front_numbers"])
        row.back_numbers_json = json.dumps(numbers["back_numbers"])
        row.front_match_count, row.back_match_count = front, back
        row.prize_tier, row.baseline_percentile = stale_tier, None
    db_session.commit()

    detail_response = client.get(f"{REPLAY}/runs/{run_id}")
    list_response = client.get(f"{REPLAY}/runs")
    assert detail_response.status_code == list_response.status_code == 200
    detail = detail_response.json()["data"]
    for summary in (detail, list_response.json()["data"][0]):
        assert (summary["best_match_key"], summary["best_prize_tier"]) == ("3+2", 6)
        assert summary["result_summary"]["best_match_key"] == "3+2"
        assert summary["result_summary"]["best_baseline_percentile"] is None
    assert [item["prize_tier"] for item in detail["generated_sets"]] == [7, 6]
    assert all(item["baseline_percentile"] is None for item in detail["generated_sets"])
    baseline = detail["baseline"]
    assert baseline["average_score"] == old_average
    assert baseline["seed"] == 42 and baseline["simulations"] == 100
    assert all(
        baseline[key] is None
        for key in ("average_front_match", "average_back_match", "any_prize_rate")
    )
