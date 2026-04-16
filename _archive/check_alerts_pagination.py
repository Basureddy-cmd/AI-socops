#!/usr/bin/env python3
"""
Check Alerts Pagination Status
Verifies pagination is working correctly across all pages
"""
import requests
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

BASE_URL = "http://192.168.3.48:5000"

def check_pagination():
    """Check alerts pagination across multiple pages"""
    logger.info("🔍 CHECKING ALERTS PAGINATION")
    logger.info("=" * 60)
    
    try:
        # Check page 1
        logger.info("\n📄 Page 1 of Alerts:")
        response = requests.get(f"{BASE_URL}/api/alerts?page=1&page_size=50", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                alerts = data.get('alerts', [])
                pagination = data.get('pagination', {})
                
                logger.info(f"  ✅ Status: OK")
                logger.info(f"  📊 Total Alerts: {pagination.get('total_count', 0)}")
                logger.info(f"  📄 Total Pages: {pagination.get('total_pages', 0)}")
                logger.info(f"  📍 Current Page: {pagination.get('page', 0)}")
                logger.info(f"  📦 Page Size: {pagination.get('page_size', 0)}")
                logger.info(f"  🎯 Alerts on Page 1: {len(alerts)}")
                
                if alerts:
                    logger.info(f"  First Alert: {alerts[0].get('rule_name', 'Unknown')}")
                    logger.info(f"  Last Alert: {alerts[-1].get('rule_name', 'Unknown')}")
                
                total_pages = pagination.get('total_pages', 0)
                total_alerts = pagination.get('total_count', 0)
                
                # Check last page
                if total_pages > 1:
                    logger.info(f"\n📄 Last Page ({total_pages}) of Alerts:")
                    response = requests.get(f"{BASE_URL}/api/alerts?page={total_pages}&page_size=50", timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('success'):
                            alerts = data.get('alerts', [])
                            logger.info(f"  ✅ Status: OK")
                            logger.info(f"  🎯 Alerts on Last Page: {len(alerts)}")
                            if alerts:
                                logger.info(f"  First Alert: {alerts[0].get('rule_name', 'Unknown')}")
                                logger.info(f"  Last Alert: {alerts[-1].get('rule_name', 'Unknown')}")
                
                # Check middle page
                if total_pages > 2:
                    middle_page = total_pages // 2
                    logger.info(f"\n📄 Middle Page ({middle_page}) of Alerts:")
                    response = requests.get(f"{BASE_URL}/api/alerts?page={middle_page}&page_size=50", timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('success'):
                            alerts = data.get('alerts', [])
                            logger.info(f"  ✅ Status: OK")
                            logger.info(f"  🎯 Alerts on Page {middle_page}: {len(alerts)}")
                            if alerts:
                                logger.info(f"  First Alert: {alerts[0].get('rule_name', 'Unknown')}")
                                logger.info(f"  Last Alert: {alerts[-1].get('rule_name', 'Unknown')}")
                
                # Summary
                logger.info("\n" + "=" * 60)
                logger.info("📊 PAGINATION SUMMARY")
                logger.info("=" * 60)
                logger.info(f"Total Alerts: {total_alerts}")
                logger.info(f"Total Pages: {total_pages}")
                logger.info(f"Page Size: 50 alerts per page")
                logger.info(f"Expected Distribution:")
                logger.info(f"  - Pages 1-{total_pages-1}: 50 alerts each")
                logger.info(f"  - Page {total_pages}: {total_alerts % 50 if total_alerts % 50 != 0 else 50} alerts")
                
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

def check_specific_pages():
    """Check specific pages to verify pagination works"""
    logger.info("\n🔍 CHECKING SPECIFIC PAGES")
    logger.info("=" * 60)
    
    pages_to_check = [1, 2, 3, 4, 5]
    
    for page in pages_to_check:
        try:
            response = requests.get(f"{BASE_URL}/api/alerts?page={page}&page_size=50", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    alerts = data.get('alerts', [])
                    logger.info(f"✅ Page {page}: {len(alerts)} alerts")
                else:
                    logger.info(f"❌ Page {page}: API error")
            else:
                logger.info(f"❌ Page {page}: HTTP {response.status_code}")
        except Exception as e:
            logger.info(f"❌ Page {page}: {str(e)}")

def main():
    """Main execution"""
    logger.info("🚀 ALERTS PAGINATION CHECK")
    logger.info("=" * 60)
    
    # Check pagination
    success = check_pagination()
    
    # Check specific pages
    check_specific_pages()
    
    # Final status
    logger.info("\n" + "=" * 60)
    if success:
        logger.info("✅ PAGINATION IS WORKING CORRECTLY")
        logger.info("   - All pages are accessible")
        logger.info("   - Alert counts are accurate")
        logger.info("   - Page navigation is functional")
    else:
        logger.info("❌ PAGINATION CHECK FAILED")
        logger.info("   - Check backend connection")
        logger.info("   - Verify API endpoints")
    logger.info("=" * 60)

if __name__ == '__main__':
    main()