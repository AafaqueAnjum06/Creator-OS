"""
Production-grade PostgreSQL backup script.

Creates daily dumps using pg_dump, stores them in backups/,
and enforces a retention policy of keeping the 30 most recent backups.
"""

import os
import sys
import subprocess
import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings

BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"
RETENTION_COUNT = 30


def parse_db_url(url: str) -> dict:
    url = url.replace("postgresql+psycopg2://", "postgresql://")
    url = url.replace("postgresql+psycopg://", "postgresql://")

    rest = url.split("://", 1)[1]
    user_pass, host_port_db = rest.split("@", 1)
    if ":" in user_pass:
        user, password = user_pass.split(":", 1)
    else:
        user, password = user_pass, ""

    host_port, database = host_port_db.split("/", 1)
    if ":" in host_port:
        host, port = host_port.split(":", 1)
    else:
        host, port = host_port, "5432"

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
    }


def run_backup() -> bool:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    file_name = f"creator_analytics_backup_{timestamp}.sql"
    file_path = BACKUP_DIR / file_name

    db_info = parse_db_url(settings.DATABASE_URL)

    env = os.environ.copy()
    if db_info["password"]:
        env["PGPASSWORD"] = db_info["password"]

    cmd = [
        "pg_dump",
        "-h", db_info["host"],
        "-p", db_info["port"],
        "-U", db_info["user"],
        "-d", db_info["database"],
        "--no-owner",
        "--no-acl",
        "-F", "p",
        "-f", str(file_path),
    ]

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            print(f"Backup failed: {result.stderr}")
            return False

        file_size = file_path.stat().st_size
        print(f"Backup created: {file_name} ({file_size} bytes)")

        _enforce_retention()

        return True
    except Exception as e:
        print(f"Backup error: {e}")
        return False


def _enforce_retention():
    backups = sorted(BACKUP_DIR.glob("creator_analytics_backup_*.sql"))
    if len(backups) <= RETENTION_COUNT:
        return

    to_delete = backups[:-RETENTION_COUNT]
    for f in to_delete:
        f.unlink()
        print(f"Removed old backup: {f.name}")


if __name__ == "__main__":
    success = run_backup()
    sys.exit(0 if success else 1)
