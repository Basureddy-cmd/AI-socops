"""
Migrate alert_read_status.json → PostgreSQL AlertReadStatus table
Run once: python backend/migrate_fp_to_postgres.py
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))

from database.db_config import SessionLocal
from database.models import AlertReadStatus
from datetime import datetime

json_file = os.path.join(os.path.dirname(__file__), '..', 'alert_read_status.json')
if not os.path.exists(json_file):
    json_file = 'alert_read_status.json'

if not os.path.exists(json_file):
    print("No alert_read_status.json found — nothing to migrate.")
    sys.exit(0)

with open(json_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

db = SessionLocal()
migrated = 0
skipped = 0

for alert_id, info in data.items():
    existing = db.query(AlertReadStatus).filter(AlertReadStatus.alert_id == alert_id).first()
    if existing:
        skipped += 1
        continue
    record = AlertReadStatus(
        alert_id=alert_id,
        read_by=info.get('read_by', 'migrated'),
        action=info.get('action', 'unknown'),
        read_at=datetime.utcnow()
    )
    db.add(record)
    migrated += 1

db.commit()
db.close()
print(f"Migration complete: {migrated} migrated, {skipped} already existed.")
