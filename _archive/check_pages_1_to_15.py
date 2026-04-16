#!/usr/bin/env python3
"""Check alerts pagination for pages 1-15"""
import requests
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

BASE_URL = "http://192.168.3.48:5000"

def check_pages():
    """Check pages 1-15"""
    logger.info("🔍 CHECKING ALERTS PAGES 1-15")
    logger.info("=" * 70)
    
    total_alerts_checked = 0
    
    for page in range(1, 16):
        try:
            response = requests.get(f"{BASE_URL}/api/alerts?page={page}&page_size=50", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    alerts = data.get('alerts', [])
                    count = len(alerts)
                    total_alerts_checked += count
                    
                    status = "✅" if count > 0 else "⚠️"
                    logger.info(f"Page {page:2d}: {status} {count:2d} alerts")
                    
                    if count > 0:
                        first = alerts[0].get('rule_name', 'Unknown')[:40]
                        logger.info(f"         First: {first}")
                else:
                    logger.info(f"Page {page:2d}: ❌ API error")
            else:
                logger.info(f"Page {page:2d}: ❌ HTTP {response.status_code}")
        except Exception as e:
            logger.info(f"Page {page:2d}: ❌ {str(e)}")
    
    logger.info("=" * 70)
    logger.info(f"📊 Total alerts on pages 1-15: {total_alerts_checked}")
    logger.info(f"📄 Expected: 750 (15 pages × 50 alerts)")
    logger.info(f"📈 Status: {'✅ OK' if total_alerts_checked > 0 else '❌ NO ALERTS'}")

if __name__ == '__main__':
    check_pages()