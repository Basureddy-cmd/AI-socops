"""
Restore a PostgreSQL backup created by db_backup.py.

Usage:
  python backend/scripts/db_restore.py --file /path/to/soc_backup.dump

Required env:
  DATABASE_URL
"""
import argparse
import os
import pathlib
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="Path to .dump file")
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise SystemExit("DATABASE_URL is required for restore.")

    dump_file = pathlib.Path(args.file).resolve()
    if not dump_file.exists():
        raise SystemExit(f"Backup file not found: {dump_file}")

    cmd = [
        "pg_restore",
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-privileges",
        f"--dbname={database_url}",
        str(dump_file),
    ]
    print("Running restore command against DATABASE_URL...")
    subprocess.run(cmd, check=True)
    print("Restore completed.")


if __name__ == "__main__":
    main()
