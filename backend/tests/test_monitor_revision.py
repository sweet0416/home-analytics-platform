import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from app.core.backup.service import DatabaseBackupService
from app.core.config.settings import Settings
from app.plugins.pve.application.service import PveService
from app.plugins.pve.infrastructure.proxmox_api import ProxmoxApiError
from app.plugins.pve.interfaces.router import get_pve_tasks


def test_listing_and_pruning_do_not_reimport_legacy_after_restart(tmp_path: Path) -> None:
    old = tmp_path / "sqlite" / "backups"
    old.mkdir(parents=True)
    legacy = old / "hap_old.db"
    legacy.write_bytes(b"old")
    os.utime(legacy, (100000, 100000))
    target = tmp_path / "current"
    settings = Settings(
        database_url=f"sqlite:///{old.parent / 'hap.db'}",
        backup_retention_count=1,
        backup_dir=target,
    )
    service = DatabaseBackupService(settings)
    assert service._list_backup_files() == []
    assert not target.exists()
    service._prepare_backup_directory()
    assert (target / legacy.name).read_bytes() == b"old"
    (target / "hap_now.db").write_bytes(b"new")
    assert service.prune_sqlite_backups() == 1
    restarted = DatabaseBackupService(settings)
    restarted._prepare_backup_directory()
    assert [f.file_name for f in restarted._list_backup_files()] == ["hap_now.db"]
    assert legacy.read_bytes() == b"old"


def test_node_fallback_sorts_deduplicates_and_exposes_failures() -> None:
    client = Mock()
    client.get_tasks.side_effect = ProxmoxApiError("unavailable")
    client.get_nodes.return_value = [{"node": n} for n in ("A", "B", "C")]
    client.get_node_tasks.side_effect = [
        [{"upid": "a", "starttime": 4}, {"upid": "b", "starttime": 3}],
        [{"upid": "c", "starttime": 8}, {"upid": "c", "starttime": 8}],
        ProxmoxApiError("timeout"),
    ]
    service = PveService(Settings(pve_tasks_limit=2), client=client)
    response = get_pve_tasks(service).data
    assert response and response.unavailable_nodes == 1
    assert [row["upid"] for row in response.data] == ["c", "a"]
    client.get_node_tasks.side_effect = ProxmoxApiError("timeout")
    with pytest.raises(ProxmoxApiError):
        service.tasks()
    client.get_node_tasks.side_effect = None
    client.get_node_tasks.return_value = []
    assert service.tasks() == []
