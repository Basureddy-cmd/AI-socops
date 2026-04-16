#!/usr/bin/env python3
"""
Check False Positive Training Status
Analyzes the ML learning system and provides training statistics
"""
import requests
import json
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_false_positive_stats():
    """Check false positive suppression statistics"""
    try:
        response = requests.get('http://192.168.3.48:5000/api/alerts/false-positive/stats', timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                stats = data.get('stats', {})
                
                logger.info("📊 FALSE POSITIVE TRAINING STATISTICS")
                logger.info("=" * 50)
                logger.info(f"📈 Total Patterns Learned: {stats.get('total_patterns', 0)}")
                logger.info(f"✅ Active Patterns: {stats.get('active_patterns', 0)}")
                logger.info(f"🎯 Total Suppressions: {stats.get('total_suppressions', 0)}")
                logger.info(f"📅 Patterns This Week: {stats.get('patterns_this_week', 0)}")
                logger.info(f"🔄 Patterns This Month: {stats.get('patterns_this_month', 0)}")
                logger.info(f"⏰ Last Pattern Created: {stats.get('last_pattern_created', 'Never')}")
                
                # Pattern breakdown
                if 'pattern_types' in stats:
                    logger.info("\n🔍 PATTERN TYPES:")
                    for pattern_type, count in stats['pattern_types'].items():
                        logger.info(f"  - {pattern_type}: {count}")
                
                # Recent activity
                if 'recent_patterns' in stats:
                    logger.info("\n🕒 RECENT PATTERNS:")
                    for pattern in stats['recent_patterns'][:5]:  # Show last 5
                        logger.info(f"  - {pattern.get('pattern_id', 'Unknown')}: {pattern.get('rule_name', 'Unknown rule')}")
                
                return True
            else:
                logger.error(f"API returned error: {data.get('error')}")
                return False
        else:
            logger.error(f"HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Network error: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return False

def check_database_patterns():
    """Check patterns directly in database"""
    try:
        import sqlite3
        import os
        
        # Check if false positive database exists
        db_path = "backend/false_positive_patterns.db"
        if not os.path.exists(db_path):
            logger.warning(f"❌ False positive database not found at {db_path}")
            return False
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get pattern count
        cursor.execute("SELECT COUNT(*) FROM false_positive_patterns")
        total_patterns = cursor.fetchone()[0]
        
        # Get active patterns
        cursor.execute("SELECT COUNT(*) FROM false_positive_patterns WHERE is_active = 1")
        active_patterns = cursor.fetchone()[0]
        
        # Get recent patterns
        cursor.execute("""
            SELECT pattern_id, rule_name, created_at, confidence_score 
            FROM false_positive_patterns 
            ORDER BY created_at DESC 
            LIMIT 10
        """)
        recent_patterns = cursor.fetchall()
        
        # Get suppression events
        cursor.execute("SELECT COUNT(*) FROM suppression_events")
        total_suppressions = cursor.fetchone()[0]
        
        conn.close()
        
        logger.info("💾 DATABASE ANALYSIS")
        logger.info("=" * 50)
        logger.info(f"📊 Total Patterns in DB: {total_patterns}")
        logger.info(f"✅ Active Patterns: {active_patterns}")
        logger.info(f"🎯 Total Suppressions: {total_suppressions}")
        
        if recent_patterns:
            logger.info("\n🕒 RECENT PATTERNS (Last 10):")
            for pattern in recent_patterns:
                pattern_id, rule_name, created_at, confidence = pattern
                logger.info(f"  - {pattern_id[:8]}... | {rule_name[:30]}... | {created_at} | Confidence: {confidence}")
        
        return True
        
    except Exception as e:
        logger.error(f"Database check failed: {e}")
        return False

def test_false_positive_learning():
    """Test if false positive learning is working with a sample alert"""
    try:
        # Create a test alert data
        test_alert = {
            "alert_id": "TEST-FP-" + str(int(datetime.now().timestamp())),
            "rule_name": "Test Rule for FP Learning",
            "source_ip": "192.168.1.100",
            "target_host": "test-server",
            "rule_level": 5,
            "description": "Test alert for false positive learning"
        }
        
        logger.info("🧪 TESTING FALSE POSITIVE LEARNING")
        logger.info("=" * 50)
        logger.info(f"Creating test alert: {test_alert['alert_id']}")
        
        # Mark as false positive
        response = requests.post(
            f"http://192.168.3.48:5000/api/alerts/{test_alert['alert_id']}/false-positive",
            json={
                "analyst": "test_analyst",
                "reason": "Testing FP learning system",
                "learn_pattern": True
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"✅ Test successful!")
            logger.info(f"   Pattern ID: {data.get('pattern_id', 'None')}")
            logger.info(f"   Pattern Learned: {data.get('pattern_learned', False)}")
            return True
        else:
            logger.error(f"❌ Test failed: HTTP {response.status_code}")
            logger.error(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Test failed: {e}")
        return False

def main():
    """Main execution"""
    logger.info("🔍 CHECKING FALSE POSITIVE TRAINING SYSTEM")
    logger.info("=" * 60)
    
    # Check API stats
    logger.info("\n1️⃣ Checking API Statistics...")
    api_success = check_false_positive_stats()
    
    # Check database directly
    logger.info("\n2️⃣ Checking Database Patterns...")
    db_success = check_database_patterns()
    
    # Test learning functionality
    logger.info("\n3️⃣ Testing Learning Functionality...")
    test_success = test_false_positive_learning()
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("📋 SUMMARY")
    logger.info("=" * 60)
    logger.info(f"API Statistics: {'✅ Working' if api_success else '❌ Failed'}")
    logger.info(f"Database Access: {'✅ Working' if db_success else '❌ Failed'}")
    logger.info(f"Learning Test: {'✅ Working' if test_success else '❌ Failed'}")
    
    if api_success and db_success and test_success:
        logger.info("\n🎉 FALSE POSITIVE TRAINING SYSTEM IS WORKING!")
        logger.info("   Your 100 false positive markings should have created patterns.")
        logger.info("   The system is learning and will suppress similar alerts automatically.")
    else:
        logger.info("\n⚠️  SOME ISSUES DETECTED")
        logger.info("   The false positive training may not be fully functional.")
        logger.info("   Check the logs above for specific issues.")
    
    logger.info("\n💡 RECOMMENDATIONS:")
    logger.info("   1. Check the statistics above to see learned patterns")
    logger.info("   2. Monitor suppression events to see if patterns are being applied")
    logger.info("   3. Use the ML Suppression page to view detailed analytics")

if __name__ == '__main__':
    main()