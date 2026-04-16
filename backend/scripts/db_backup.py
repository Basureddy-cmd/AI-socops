"""
Create a PostgreSQL backup using pg_dump.

Usage:
  python backend/scripts/db_backup.py

Required env:
  DATABASE_URL
Optional env:
  BACKUP_DIR (default: ./backups)
"""
import os
import pathlib
import subprocess
from datetime import datetime


def main():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise SystemExit("DATABASE_URL is required for backup.")

    backup_dir = pathlib.Path(os.getenv("BACKUP_DIR", "backups")).resolve()
    backup_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%SZ")
    out_file = backup_dir / f"soc_backup_{ts}.dump"

    cmd = [
        "pg_dump",
        "--format=custom",
        "--no-owner",
        "--no-privileges",
        f"--file={out_file}",
        database_url,
    ]
    print("Running:", " ".join(cmd[:-1]) + " <DATABASE_URL>")
    subprocess.run(cmd, check=True)
    print(f"Backup created: {out_file}")


if __name__ == "__main__":
    main()
