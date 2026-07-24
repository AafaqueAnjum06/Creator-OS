import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.backup_log import BackupLog
from app.repositories.backup_log_repository import BackupLogRepository


class TestBackupLogModel:
    def test_backup_log_fields(self, db: Session):
        entry = BackupLogRepository.create(db, "test_backup.sql", 1024, "completed")
        assert entry.id is not None
        assert entry.file_name == "test_backup.sql"
        assert entry.file_size == 1024
        assert entry.status == "completed"
        assert entry.created_at is not None

    def test_backup_log_default_file_size(self, db: Session):
        entry = BackupLog(file_name="test.sql", status="completed")
        db.add(entry)
        db.flush()
        assert entry.file_size == 0


class TestBackupLogRepository:
    def test_create_backup_log(self, db: Session):
        entry = BackupLogRepository.create(db, "backup.sql", 2048, "completed")
        assert entry.id is not None
        assert entry.file_name == "backup.sql"
        assert entry.file_size == 2048
        assert entry.status == "completed"

    def test_create_failed_backup_log(self, db: Session):
        entry = BackupLogRepository.create(db, "failed_backup.sql", 0, "failed")
        assert entry.status == "failed"
        assert entry.file_size == 0

    def test_get_recent_returns_ordered_results(self, db: Session):
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        BackupLogRepository.create(db, "old.sql", 100, "completed")
        BackupLogRepository.create(db, "new.sql", 200, "completed")
        logs = db.query(BackupLog).order_by(BackupLog.id).all()
        logs[0].created_at = now - timedelta(seconds=10)
        logs[1].created_at = now
        db.flush()
        recent = BackupLogRepository.get_recent(db)
        assert len(recent) >= 2
        assert recent[0].file_name == "new.sql"

    def test_get_recent_respects_limit(self, db: Session):
        for i in range(5):
            BackupLogRepository.create(db, f"backup_{i}.sql", 100, "completed")
        recent = BackupLogRepository.get_recent(db, limit=3)
        assert len(recent) <= 3

    def test_get_recent_empty(self, db: Session):
        recent = BackupLogRepository.get_recent(db)
        assert recent == []

    def test_get_latest_successful_returns_most_recent_completed(self, db: Session):
        BackupLogRepository.create(db, "old.sql", 100, "completed")
        BackupLogRepository.create(db, "failed.sql", 0, "failed")
        BackupLogRepository.create(db, "latest.sql", 200, "completed")
        latest = BackupLogRepository.get_latest_successful(db)
        assert latest is not None
        assert latest.file_name == "latest.sql"
        assert latest.status == "completed"

    def test_get_latest_successful_returns_none_when_no_completed(self, db: Session):
        BackupLogRepository.create(db, "failed.sql", 0, "failed")
        latest = BackupLogRepository.get_latest_successful(db)
        assert latest is None

    def test_get_latest_successful_returns_none_when_empty(self, db: Session):
        latest = BackupLogRepository.get_latest_successful(db)
        assert latest is None


class TestParseDbUrl:
    def test_parse_standard_url(self):
        from scripts.backup_db import parse_db_url
        result = parse_db_url("postgresql://user:pass@host:5432/dbname")
        assert result["host"] == "host"
        assert result["port"] == "5432"
        assert result["user"] == "user"
        assert result["password"] == "pass"
        assert result["database"] == "dbname"

    def test_parse_url_with_psycopg2(self):
        from scripts.backup_db import parse_db_url
        result = parse_db_url("postgresql+psycopg2://user:pass@host:5432/dbname")
        assert result["host"] == "host"
        assert result["database"] == "dbname"

    def test_parse_url_with_psycopg(self):
        from scripts.backup_db import parse_db_url
        result = parse_db_url("postgresql+psycopg://user:pass@host:5432/dbname")
        assert result["host"] == "host"

    def test_parse_url_without_password(self):
        from scripts.backup_db import parse_db_url
        result = parse_db_url("postgresql://user@host:5432/dbname")
        assert result["user"] == "user"
        assert result["password"] == ""
        assert result["database"] == "dbname"

    def test_parse_url_default_port(self):
        from scripts.backup_db import parse_db_url
        result = parse_db_url("postgresql://user:pass@host/dbname")
        assert result["port"] == "5432"
        assert result["database"] == "dbname"


class TestRestoreScript:
    def test_parse_db_url_restore(self):
        from scripts.restore_db import parse_db_url
        result = parse_db_url("postgresql://user:pass@host:5432/dbname")
        assert result["host"] == "host"
        assert result["port"] == "5432"
        assert result["user"] == "user"
        assert result["password"] == "pass"
        assert result["database"] == "dbname"

    def test_parse_db_url_restore_without_password(self):
        from scripts.restore_db import parse_db_url
        result = parse_db_url("postgresql://user@host:5432/dbname")
        assert result["password"] == ""
