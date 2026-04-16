#!/var/ossec/framework/python/bin/python3
"""
Wazuh to SOC Platform Integration Script
Based on official Wazuh-TheHive integration pattern
"""
import json
import sys
import os
import re
import logging
import uuid
import requests
import hashlib
import hmac
from datetime import datetime

# Start user config

# Global vars
# Threshold for wazuh rules level
lvl_threshold = 7
# Threshold for suricata rules level  
suricata_lvl_threshold = 3

debug_enabled = False
# Info about created alert
info_enabled = True

# End user config

# Set paths
pwd = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
log_file = '{0}/logs/integrations.log'.format(pwd)
logger = logging.getLogger(__name__)

# Set logging level
logger.setLevel(logging.WARNING)
if info_enabled:
    logger.setLevel(logging.INFO)
if debug_enabled:
    logger.setLevel(logging.DEBUG)

# Create the logging file handler
fh = logging.FileHandler(log_file)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
fh.setFormatter(formatter)
logger.addHandler(fh)


def main(args):
    """Main function to process Wazuh alert and send to SOC platform"""
    logger.debug('#start main')
    logger.debug('#get alert file location')
    alert_file_location = args[1]
    logger.debug('#get SOC platform url')
    soc_url = args[3]
    logger.debug('#get SOC platform api key')
    soc_api_key = args[2]
    
    logger.debug('#open alert file')
    w_alert = json.load(open(alert_file_location))
    logger.debug('#alert data')
    logger.debug(str(w_alert))
    
    # Process alert based on rule level threshold
    logger.debug('#threshold filtering')
    should_send = False
    
    if w_alert['rule']['groups'] == ['ids', 'suricata']:
        # Checking the existence of the data.alert.severity field
        if 'data' in w_alert.keys():
            if 'alert' in w_alert['data']:
                # Checking the level of the source event
                if int(w_alert['data']['alert']['severity']) <= suricata_lvl_threshold:
                    should_send = True
    elif int(w_alert['rule']['level']) >= lvl_threshold:
        # If the event is different from suricata AND suricata-event-type: alert check lvl_threshold
        should_send = True
    
    if should_send:
        # Generate enhanced alert for SOC platform
        soc_alert = generate_soc_alert(w_alert)
        send_alert_to_soc(soc_alert, soc_url, soc_api_key)
    else:
        logger.info(f"Alert skipped - rule level {w_alert['rule']['level']} below threshold {lvl_threshold}")


def generate_soc_alert(w_alert):
    """Generate SOC platform compatible alert from Wazuh alert"""
    logger.debug('#generating SOC alert')
    
    # Ensure agent information exists
    if 'agent' in w_alert.keys():
        if 'ip' not in w_alert['agent'].keys():
            w_alert['agent']['ip'] = 'no agent ip'
    else:
        w_alert['agent'] = {'id': 'no agent id', 'name': 'no agent name', 'ip': 'no agent ip'}
    
    # Extract artifacts (IOCs)
    artifacts = extract_artifacts(w_alert)
    
    # Generate unique source reference
    source_ref = str(uuid.uuid4())[0:8]
    
    # Map rule level to severity
    rule_level = w_alert['rule']['level']
    if rule_level >= 12:
        severity = 'Critical'
    elif rule_level >= 7:
        severity = 'High'
    elif rule_level >= 4:
        severity = 'Medium'
    else:
        severity = 'Low'
    
    # Create SOC platform alert structure
    soc_alert = {
        'rule': w_alert['rule'],
        'agent': w_alert['agent'],
        'data': w_alert.get('data', {}),
        'timestamp': w_alert.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
        'full_log': w_alert.get('full_log', ''),
        'decoder': w_alert.get('decoder', {}),
        'location': w_alert.get('location', ''),
        'manager': w_alert.get('manager', {}),
        'syscheck': w_alert.get('syscheck', {}),
        
        # Enhanced fields for SOC platform
        'soc_metadata': {
            'source_ref': source_ref,
            'severity': severity,
            'artifacts': artifacts,
            'integration_version': '1.0',
            'processed_at': datetime.utcnow().isoformat() + 'Z'
        }
    }
    
    return soc_alert


def extract_artifacts(w_alert):
    """Extract IOCs and artifacts from Wazuh alert"""
    artifacts = {
        'ip_addresses': [],
        'domains': [],
        'urls': [],
        'file_hashes': [],
        'file_paths': [],
        'processes': []
    }
    
    # Convert alert to string for regex extraction
    alert_text = json.dumps(w_alert)
    
    # Extract IP addresses
    ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
    artifacts['ip_addresses'] = list(set(re.findall(ip_pattern, alert_text)))
    
    # Extract URLs
    url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    artifacts['urls'] = list(set(re.findall(url_pattern, alert_text)))
    
    # Extract domains from URLs
    for url in artifacts['urls']:
        try:
            domain = url.split('//')[1].split('/')[0]
            if domain not in artifacts['domains']:
                artifacts['domains'].append(domain)
        except:
            pass
    
    # Extract file hashes (MD5, SHA1, SHA256)
    hash_patterns = [
        r'\b[a-fA-F0-9]{32}\b',  # MD5
        r'\b[a-fA-F0-9]{40}\b',  # SHA1
        r'\b[a-fA-F0-9]{64}\b'   # SHA256
    ]
    
    for pattern in hash_patterns:
        hashes = re.findall(pattern, alert_text)
        artifacts['file_hashes'].extend(hashes)
    
    artifacts['file_hashes'] = list(set(artifacts['file_hashes']))
    
    # Extract file paths
    file_path_patterns = [
        r'[A-Za-z]:\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*',  # Windows paths
        r'/(?:[^/\s]+/)*[^/\s]+',  # Unix paths
    ]
    
    for pattern in file_path_patterns:
        paths = re.findall(pattern, alert_text)
        for path in paths:
            if len(path) > 3:  # Filter out short matches
                artifacts['file_paths'].append(path)
    
    artifacts['file_paths'] = list(set(artifacts['file_paths']))
    
    # Extract process names
    process_patterns = [
        r'([a-zA-Z0-9_-]+\.exe)',  # Windows executables
        r'"process_name":\s*"([^"]+)"',  # JSON process_name field
    ]
    
    for pattern in process_patterns:
        processes = re.findall(pattern, alert_text, re.IGNORECASE)
        artifacts['processes'].extend(processes)
    
    artifacts['processes'] = list(set(artifacts['processes']))
    
    # Remove empty lists
    artifacts = {k: v for k, v in artifacts.items() if v}
    
    return artifacts


def send_alert_to_soc(soc_alert, soc_url, soc_api_key):
    """Send alert to SOC platform webhook"""
    logger.debug('#sending alert to SOC platform')
    
    try:
        # Prepare webhook URL
        webhook_url = f"{soc_url}/api/wazuh/webhook"
        
        # Prepare headers
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'Wazuh-SOC-Integration/1.0'
        }
        
        # Generate signature if API key is provided
        if soc_api_key and soc_api_key != 'your-api-key-here':
            alert_json = json.dumps(soc_alert, separators=(',', ':'))
            signature = hmac.new(
                soc_api_key.encode('utf-8'),
                alert_json.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            headers['X-Wazuh-Signature'] = f'sha256={signature}'
        
        # Send alert
        response = requests.post(
            webhook_url,
            json=soc_alert,
            headers=headers,
            timeout=30
        )
        
        if response.status_code == 200:
            response_data = response.json()
            if response_data.get('success'):
                logger.info(f'Successfully sent alert to SOC platform: {response_data.get("alert_id", "unknown")}')
                if response_data.get('skipped'):
                    logger.info(f'Alert was skipped by SOC platform: {response_data.get("reason")}')
            else:
                logger.error(f'SOC platform rejected alert: {response_data.get("error", "unknown error")}')
        else:
            logger.error(f'Failed to send alert to SOC platform: HTTP {response.status_code} - {response.text}')
            
    except requests.exceptions.Timeout:
        logger.error('Timeout sending alert to SOC platform')
    except requests.exceptions.ConnectionError:
        logger.error('Connection error sending alert to SOC platform')
    except Exception as e:
        logger.error(f'Error sending alert to SOC platform: {str(e)}')


if __name__ == "__main__":
    try:
        logger.debug('Starting Wazuh to SOC platform integration')
        # Main function
        main(sys.argv)
    except Exception as e:
        logger.exception(f'Integration error: {str(e)}')