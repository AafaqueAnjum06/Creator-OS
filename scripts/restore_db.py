"""
Production-grade PostgreSQL restore script.

Restores a database from a pg_dump file stored in the backups/ directory.
Supports restoring by file name or by selecting the most recent backup.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings

BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"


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


def list_backups() -> list[Path]:
    return sorted(
        [f for f in BACKUP_DIR.iterdir() if f.suffix == ".sql"],
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )


def restore_backup(file_path: Path) -> bool:
    if not file_path.exists():
        print(f"Backup file not found: {file_path}")
        return False

    db_info = parse_db_url(settings.DATABASE_URL)

    env = os.environ.copy()
    if db_info["password"]:
        env["PGPASSWORD"] = db_info["password"]

    cmd = [
        "psql",
        "-h", db_info["host"],
        "-p", db_info["port"],
        "-U", db_info["user"],
        "-d", db_info["database"],
        "-f", str(file_path),
    ]

    result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)

    if result.returncode != 0:
        print(f"Restore failed: {result.stderr}")
        return False

    print(f"Restore completed successfully from: {file_path.name}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Restore PostgreSQL database from backup")
    parser.add_argument("file", nargs="?", help="Backup filename in backups/ directory")
    parser.add_argument("--list", action="store_true", help="List available backups")
    parser.add_argument("--latest", action="store_true", help="Restore from latest backup")

    args = parser.parse_args()

    if args.list:
        backups = list_backups()
        if not backups:
            print("No backup files found in backups/")
            return
        print("Available backups:")
        for i, b in enumerate(backups, 1):
            size = b.stat().st_size
            print(f"  {i}. {b.name} ({size} bytes)")
        return

    if args.latest:
        backups = list_backups()
        if not backups:
            print("No backup files found in backups/")
            sys.exit(1)
        file_path = backups[0]
    elif args.file:
        file_path = BACKUP_DIR / args.file
    else:
        parser.print_help()
        sys.exit(1)

    success = restore_backup(file_path)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
