from unittest.mock import Mock, call

import pytest

from app.plugins.lottery.jobs import scheduler
from app.shared.exceptions.base import AppError
from app.shared.exceptions.codes import ErrorCode


def test_scheduled_sync_retries_only_contention(monkeypatch: pytest.MonkeyPatch) -> None:
    pause = Mock()
    monkeypatch.setattr(scheduler, "sleep", pause)
    busy = AppError(ErrorCode.lottery_sync_already_running, "busy", 409)
    service, command = Mock(), Mock()
    service.sync_draws.side_effect = [busy, busy, {"status": "success"}]
    assert scheduler._sync_when_available(service, command)["status"] == "success"
    assert service.repository.db.rollback.call_count == 2
    assert pause.call_args_list == [call(2), call(4)]

    service.sync_draws.side_effect = AppError(ErrorCode.internal_error, "other", 500)
    with pytest.raises(AppError):
        scheduler._sync_when_available(service, command)
    assert pause.call_count == 2

    service.sync_draws.side_effect = busy
    with pytest.raises(AppError):
        scheduler._sync_when_available(service, command)
    assert pause.call_count == 8
