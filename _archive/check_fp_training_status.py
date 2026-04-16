#!/usr/bin/env python3
"""
Check False Positive Training Status - Simplified
"""
import requests
import sqlite3
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_fp_database():
    """Check false positive database directly"""
    db_path = "backend/false_positive_patterns.db"
    
    if not os.path.exists(db_path):
        logger.info("❌ False positive database not found")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get pattern count
        cursor.execute("SELECT COUNT(*) FROM false_positive_patterns")
        total_patterns = cursor.fetchone()[0]
        
        # Get active patterns
        cursor.execute("SELECT COUNT(*) FROM false_positive_patterns WHERE is_active = 1")
        active_patterns = cursor.fetchone()[0]
        
        # Get recent patterns (correct column names)
        cursor.execute("""
            SELECT pattern_id, rule_id, created_time, confidence 
            FROM false_positive_patterns 
            ORDER BY created_time DESC 
            LIMIT 5
        """)
        recent_patterns = cursor.fetchall()
        
        conn.close()
        
        logger.info(f"📊 Total Patterns: {total_patterns}")
        logger.info(f"✅ Active Patterns: {active_patterns}")
        
        if recent_patterns:
            logger.info("🕒 Recent Patterns:")
            for pattern in recent_patterns:
                pattern_id, rule_id, created_time, confidence = pattern
                logger.info(f"  - {pattern_id[:12]}... | Rule: {rule_id} | {created_time}")
        
        return total_patterns > 0
        
    except Exception as e:
        logger.error(f"Database error: {e}")
        return False

def main():
    logger.info("🔍 FALSE POSITIVE TRAINING STATUS")
    logger.info("=" * 40)
    
    # Check database
    has_patterns = check_fp_database()
    
    if has_patterns:
        logger.info("\n✅ FALSE POSITIVE TRAINING IS WORKING!")
        logger.info("   Patterns have been learned from your markings.")
    else:
        logger.info("\n⚠️  NO PATTERNS FOUND")
        logger.info("   The system may not be learning from false positive markings.")

if __name__ == '__main__':
    main()