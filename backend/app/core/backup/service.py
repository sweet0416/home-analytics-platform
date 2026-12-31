import os
import shutil
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from loguru import logger

from app.core.backup.models import DatabaseRestoreRunModel
from app.core.backup.repository import DatabaseRestoreRunRepository
from app.core.backup.schemas import (
    DatabaseBackupListRead,
    DatabaseBackupRead,
    DatabaseRestoreRead,
    DatabaseRestoreRunRead,
)
from app.core.config.settings import Settings
from app.core.database.session import SessionLocal
from app.shared.exceptions.base import AppError
from app.shared.exceptions.codes import ErrorCode


class DatabaseBackupService:
    RESTORE_CONFIRMATION = "RESTORE HAP DATABASE"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_sqlite_backup(
        self, label: str | None = None, *, prune: bool = True,
    ) -> DatabaseBackupRead:
        source_path = self._get_sqlite_database_path()
        if not source_path.exists():
            raise AppError(
                code=ErrorCode.not_found,
                message=f"SQLite database not found: {source_path}",
                status_code=404,
            )

        self._prepare_backup_directory()
        target_path = self._settings.backup_dir / self._build_backup_name(label=label)

        source = sqlite3.connect(str(source_path))
        target = sqlite3.connect(str(target_path))
        try:
            with target:
                source.backup(target)
        finally:
            target.close()
            source.close()

        backup = self._read_backup_file(target_path)
        logger.info(
            "SQLite backup created: {} ({} bytes)",
            target_path,
            backup.size_bytes,
        )
        if prune:
            self.prune_sqlite_backups()
        return backup

    def restore_sqlite_backup(self, file_name: str, confirmation: str) -> DatabaseRestoreRead:
        from app.core.backup.restore import restore_database

        if confirmation != self.RESTORE_CONFIRMATION:
            raise AppError(
                code=ErrorCode.validation_error,
                message=f"Type '{self.RESTORE_CONFIRMATION}' to confirm database restore.",
                status_code=400,
            )

        return restore_database(self, file_name)

    def list_sqlite_backups(
        self,
        scheduler_status: dict[str, object] | None = None,
    ) -> DatabaseBackupListRead:
        backups = self._list_backup_files()
        restore_runs = self._list_restore_runs()
        return DatabaseBackupListRead(
            items=backups,
            directory=str(self._settings.backup_dir),
            database_engine="sqlite",
            retention_count=self._settings.backup_retention_count,
            total_size_bytes=sum(item.size_bytes for item in backups),
            scheduler=scheduler_status or {},
            latest_restore=restore_runs[0] if restore_runs else None,
            restore_runs=restore_runs,
        )

    def prune_sqlite_backups(self) -> int:
        backups = self._list_backup_files()
        expired = backups[self._settings.backup_retention_count :]
        deleted_count = 0
        for backup in expired:
            path = self._settings.backup_dir / backup.file_name
            try:
                path.unlink(missing_ok=True)
                deleted_count += 1
                logger.info("Expired SQLite backup removed: {}", path)
            except OSError as exc:
                logger.warning("Failed to remove expired SQLite backup {}: {}", path, exc)
        return deleted_count

    def get_sqlite_backup_path(self, file_name: str) -> Path:
        if Path(file_name).name != file_name or not file_name.startswith("hap_"):
            raise AppError(
                code=ErrorCode.validation_error,
                message="Invalid backup file name.",
                status_code=400,
            )
        if not file_name.endswith(".db"):
            raise AppError(
                code=ErrorCode.validation_error,
                message="Only SQLite backup files can be downloaded.",
                status_code=400,
            )

        path = self._settings.backup_dir / file_name
        if not path.exists() or not path.is_file():
            raise AppError(
                code=ErrorCode.not_found,
                message=f"Backup file not found: {file_name}",
                status_code=404,
            )
        return path

    def _list_backup_files(self) -> list[DatabaseBackupRead]:
        backup_dir = self._settings.backup_dir
        return sorted(
            [self._read_backup_file(path) for path in backup_dir.glob("hap_*.db")],
            key=lambda item: item.created_at,
            reverse=True,
        )

    def _prepare_backup_directory(self) -> Path:
        backup_dir = self._settings.backup_dir
        backup_dir.mkdir(parents=True, exist_ok=True)

        # Only a writer performs this one-time upgrade. Listing backups never
        # recreates files removed by retention. Keep the legacy source untouched.
        legacy_dir = self._get_sqlite_database_path().parent / "backups"
        marker = backup_dir / ".legacy-sqlite-imported-v1"
        if marker.exists() or not legacy_dir.is_dir() or legacy_dir.resolve() == backup_dir.resolve():
            return backup_dir

        try:
            retained = self._list_backup_files()
            limit = self._settings.backup_retention_count
            cutoff = retained[limit - 1].created_at.timestamp() if len(retained) >= limit else None
            for source in legacy_dir.glob("hap_*.db"):
                dest = backup_dir / source.name
                if dest.exists() or (cutoff is not None and source.stat().st_mtime < cutoff):
                    continue
                # A crash must never leave a half-copied backup in the restore list.
                with tempfile.TemporaryDirectory(dir=backup_dir) as scratch:
                    staged = Path(scratch) / source.name
                    shutil.copy2(source, staged)
                    try:
                        os.link(staged, dest)
                    except FileExistsError:
                        continue
            marker.touch()
        except OSError as exc:
            logger.warning("Legacy backup import incomplete; retry on next backup: {}", exc)
        return backup_dir

    def _get_sqlite_database_path(self) -> Path:
        database_url = self._settings.database_url
        if not database_url.startswith("sqlite:///"):
            raise AppError(
                code=ErrorCode.validation_error,
                message="Database backup currently supports SQLite only.",
                status_code=400,
            )

        raw_path = database_url.replace("sqlite:///", "", 1)
        return Path(unquote(raw_path))

    @staticmethod
    def _list_restore_runs(limit: int = 10) -> list[DatabaseRestoreRunRead]:
        db = SessionLocal()
        try:
            models = DatabaseRestoreRunRepository(db).list_recent_runs(limit=limit)
            return [DatabaseBackupService._to_restore_run_read(model) for model in models]
        finally:
            db.close()

    @staticmethod
    def _to_restore_run_read(model: DatabaseRestoreRunModel) -> DatabaseRestoreRunRead:
        return DatabaseRestoreRunRead(
            source_file_name=model.source_file_name,
            safety_backup_file_name=model.safety_backup_file_name,
            status=model.status,
            message=model.message,
            started_at=model.started_at,
            finished_at=model.finished_at,
            created_at=model.created_at,
        )

    @staticmethod
    def _build_backup_name(label: str | None = None) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        if label:
            normalized = "".join(char for char in label if char.isalnum() or char in {"_", "-"})
            return f"hap_{normalized}_{timestamp}.db"
        return f"hap_{timestamp}.db"

    @staticmethod
    def _read_backup_file(path: Path) -> DatabaseBackupRead:
        stat = path.stat()
        return DatabaseBackupRead(
            file_name=path.name,
            size_bytes=stat.st_size,
            created_at=datetime.fromtimestamp(stat.st_mtime),
        )
