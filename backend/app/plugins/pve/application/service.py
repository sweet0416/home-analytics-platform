from typing import Any

from app.core.config.settings import Settings
from app.plugins.pve.infrastructure.proxmox_api import ProxmoxApiClient, ProxmoxApiError


class PveService:
    def __init__(self, settings: Settings, client: ProxmoxApiClient | None = None) -> None:
        self.settings = settings
        self.client = client or ProxmoxApiClient(settings)

    def status(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "plugin": "pve",
            "version": "0.1.0",
            "enabled": self.settings.pve_enabled,
            "configured": self.client.configured,
            "reachable": False,
            "pve_version": None,
            "error": None,
        }
        if not self.client.configured:
            return result
        try:
            version = self.client.get_version()
        except Exception as exc:  # noqa: BLE001
            result["error"] = str(exc)
            return result
        result["reachable"] = True
        result["pve_version"] = version.get("version")
        return result

    def nodes(self) -> list[dict[str, Any]]:
        return self.client.get_nodes()

    def guests(self) -> list[dict[str, Any]]:
        return self.client.get_guests()

    def storage(self) -> list[dict[str, Any]]:
        return self.client.get_storage()

    def tasks(self, *, unavailable: list[str] | None = None) -> list[dict[str, Any]]:
        limit = self.settings.pve_tasks_limit
        try:
            return self.client.get_tasks(limit)
        except ProxmoxApiError:
            # A restricted cluster endpoint can still allow node-local reads.
            nodes = self.client.get_nodes()

        tasks: list[dict[str, Any]] = []
        seen: set[str] = set()
        succeeded = 0
        for node in nodes:
            name = node.get("node")
            if not isinstance(name, str) or not name:
                continue
            try:
                batch = self.client.get_node_tasks(name, limit)
            except ProxmoxApiError:
                if unavailable is not None:
                    unavailable.append(name)
                continue
            succeeded += 1
            for item in batch:
                upid = item.get("upid")
                if isinstance(upid, str) and upid:
                    if upid in seen:
                        continue
                    seen.add(upid)
                tasks.append(item)
        if not succeeded:
            raise ProxmoxApiError("No PVE node task list was available")

        def start_time(task: dict[str, Any]) -> int:
            try:
                return int(task.get("starttime") or 0)
            except (ValueError, TypeError):
                return 0

        return sorted(tasks, key=start_time, reverse=True)[:limit]
