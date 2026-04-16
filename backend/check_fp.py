import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))

# 1. PostgreSQL AlertReadStatus
try:
    from database.db_config import SessionLocal
    from database.models import AlertReadStatus
    db = SessionLocal()
    fps = db.query(AlertReadStatus).filter(AlertReadStatus.action == 'false_positive').all()
    print(f"False positives in PostgreSQL AlertReadStatus: {len(fps)}")
    for fp in fps:
        print(f"  alert_id={fp.alert_id} | by={fp.read_by} | at={fp.read_at}")
    db.close()
except Exception as e:
    print(f"PostgreSQL error: {e}")

# 2. JSON file
try:
    f = 'alert_read_status.json'
    if os.path.exists(f):
        data = json.load(open(f))
        fps_json = {k: v for k, v in data.items() if v.get('action') == 'false_positive'}
        print(f"False positives in JSON file: {len(fps_json)}")
        for k, v in fps_json.items():
            by = v.get('read_by', '')
            print(f"  alert_id={k} | by={by}")
    else:
        print("JSON file not found")
except Exception as e:
    print(f"JSON error: {e}")

# 3. SQLite FP patterns
try:
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), '..', 'backend', 'false_positive_patterns.db')
    if not os.path.exists(db_path):
        db_path = 'false_positive_patterns.db'
    if not os.path.exists(db_path):
        db_path = os.path.join(os.path.dirname(__file__), 'false_positive_patterns.db')
    conn = sqlite3.connect(db_path)
    patterns = conn.execute(
        'SELECT pattern_id, rule_id, source_ip, confidence, confirmation_count, created_by FROM false_positive_patterns WHERE is_active=1'
    ).fetchall()
    print(f"FP patterns in SQLite: {len(patterns)}")
    for p in patterns:
        pid = p[0][:12] if p[0] else 'N/A'
        print(f"  pattern={pid} rule={p[1]} ip={p[2]} conf={p[3]:.2f} confirms={p[4]} by={p[5]}")
    conn.close()
except Exception as e:
    print(f"SQLite error: {e}")
