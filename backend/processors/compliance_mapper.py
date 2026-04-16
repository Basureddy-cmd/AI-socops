"""
Module 10: Compliance Engine
Maps security controls to compliance frameworks
"""
from typing import List, Dict, Any
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class ComplianceMapper:
    """Maps security controls to compliance frameworks"""
    
    # Compliance framework requirements
    FRAMEWORKS = {
        "PCI_DSS": {
            "name": "PCI DSS v4.0",
            "requirements": {
                "10.2.1": "Log all access to cardholder data",
                "10.2.2": "Log all administrative actions",
                "10.2.3": "Log all access to audit trails",
                "10.3": "Record audit trail entries",
                "10.6": "Review logs daily",
                "11.4": "Use intrusion detection systems"
            }
        },
        "NIST_CSF": {
            "name": "NIST Cybersecurity Framework",
            "requirements": {
                "DE.AE-1": "Baseline network operations established",
                "DE.AE-2": "Detected events analyzed",
                "DE.AE-3": "Event data aggregated",
                "DE.CM-1": "Network monitored",
                "DE.CM-7": "Monitoring for unauthorized activity",
                "RS.AN-1": "Notifications investigated"
            }
        },
        "ISO_27001": {
            "name": "ISO 27001:2013",
            "requirements": {
                "A.12.4.1": "Event logging",
                "A.12.4.2": "Protection of log information",
                "A.12.4.3": "Administrator and operator logs",
                "A.16.1.2": "Reporting security events",
                "A.16.1.4": "Assessment of security events"
            }
        }
    }
    
    def analyze_compliance(self, alerts: List[Dict[str, Any]], 
                          agents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze compliance coverage"""
        return {
            "pci_dss": self._analyze_pci_dss(alerts, agents),
            "nist_csf": self._analyze_nist_csf(alerts, agents),
            "iso_27001": self._analyze_iso_27001(alerts, agents),
            "overall_summary": self._generate_summary(alerts, agents)
        }
    
    def _analyze_pci_dss(self, alerts: List[Dict], agents: List[Dict]) -> Dict[str, Any]:
        """Analyze PCI DSS compliance"""
        requirements = self.FRAMEWORKS["PCI_DSS"]["requirements"]
        coverage = {}
        
        # 10.2.1 - Cardholder data access logging
        cardholder_logs = [a for a in alerts if "authentication" in a.get("event_type", "")]
        coverage["10.2.1"] = {
            "requirement": requirements["10.2.1"],
            "status": "compliant" if len(cardholder_logs) > 0 else "non_compliant",
            "evidence_count": len(cardholder_logs)
        }
        
        # 10.2.2 - Administrative actions
        admin_logs = [a for a in alerts if "privilege" in a.get("rule_description", "").lower()]
        coverage["10.2.2"] = {
            "requirement": requirements["10.2.2"],
            "status": "compliant" if len(admin_logs) > 0 else "non_compliant",
            "evidence_count": len(admin_logs)
        }
        
        # 10.3 - Audit trail entries
        coverage["10.3"] = {
            "requirement": requirements["10.3"],
            "status": "compliant" if len(alerts) > 0 else "non_compliant",
            "evidence_count": len(alerts)
        }
        
        # Calculate coverage percentage
        compliant = sum(1 for c in coverage.values() if c["status"] == "compliant")
        total = len(requirements)
        
        return {
            "framework": "PCI DSS v4.0",
            "coverage_percentage": round((compliant / total * 100), 2),
            "compliant_controls": compliant,
            "total_controls": total,
            "requirements": coverage,
            "missing_controls": [k for k, v in coverage.items() if v["status"] == "non_compliant"]
        }
    
    def _analyze_nist_csf(self, alerts: List[Dict], agents: List[Dict]) -> Dict[str, Any]:
        """Analyze NIST CSF compliance"""
        requirements = self.FRAMEWORKS["NIST_CSF"]["requirements"]
        coverage = {}
        
        # DE.AE-2 - Detected events analyzed
        coverage["DE.AE-2"] = {
            "requirement": requirements["DE.AE-2"],
            "status": "compliant" if len(alerts) > 0 else "non_compliant",
            "evidence_count": len(alerts)
        }
        
        # DE.AE-3 - Event data aggregated
        coverage["DE.AE-3"] = {
            "requirement": requirements["DE.AE-3"],
            "status": "compliant",
            "evidence_count": len(agents)
        }
        
        # DE.CM-1 - Network monitored
        network_alerts = [a for a in alerts if a.get("event_type") == "network"]
        coverage["DE.CM-1"] = {
            "requirement": requirements["DE.CM-1"],
            "status": "compliant" if len(network_alerts) > 0 else "partial",
            "evidence_count": len(network_alerts)
        }
        
        compliant = sum(1 for c in coverage.values() if c["status"] == "compliant")
        total = len(requirements)
        
        return {
            "framework": "NIST Cybersecurity Framework",
            "coverage_percentage": round((compliant / total * 100), 2),
            "compliant_controls": compliant,
            "total_controls": total,
            "requirements": coverage
        }
    
    def _analyze_iso_27001(self, alerts: List[Dict], agents: List[Dict]) -> Dict[str, Any]:
        """Analyze ISO 27001 compliance"""
        requirements = self.FRAMEWORKS["ISO_27001"]["requirements"]
        coverage = {}
        
        # A.12.4.1 - Event logging
        coverage["A.12.4.1"] = {
            "requirement": requirements["A.12.4.1"],
            "status": "compliant" if len(alerts) > 0 else "non_compliant",
            "evidence_count": len(alerts)
        }
        
        # A.12.4.3 - Administrator logs
        admin_logs = [a for a in alerts if a.get("user") and "admin" in str(a.get("user", "")).lower()]
        coverage["A.12.4.3"] = {
            "requirement": requirements["A.12.4.3"],
            "status": "compliant" if len(admin_logs) > 0 else "partial",
            "evidence_count": len(admin_logs)
        }
        
        # A.16.1.2 - Reporting security events
        coverage["A.16.1.2"] = {
            "requirement": requirements["A.16.1.2"],
            "status": "compliant",
            "evidence_count": len(alerts)
        }
        
        compliant = sum(1 for c in coverage.values() if c["status"] == "compliant")
        total = len(requirements)
        
        return {
            "framework": "ISO 27001:2013",
            "coverage_percentage": round((compliant / total * 100), 2),
            "compliant_controls": compliant,
            "total_controls": total,
            "requirements": coverage
        }
    
    def _generate_summary(self, alerts: List[Dict], agents: List[Dict]) -> Dict[str, Any]:
        """Generate overall compliance summary"""
        pci = self._analyze_pci_dss(alerts, agents)
        nist = self._analyze_nist_csf(alerts, agents)
        iso = self._analyze_iso_27001(alerts, agents)
        
        avg_coverage = (
            pci["coverage_percentage"] + 
            nist["coverage_percentage"] + 
            iso["coverage_percentage"]
        ) / 3
        
        return {
            "overall_coverage": round(avg_coverage, 2),
            "frameworks_analyzed": 3,
            "total_controls_checked": (
                pci["total_controls"] + 
                nist["total_controls"] + 
                iso["total_controls"]
            ),
            "compliant_controls": (
                pci["compliant_controls"] + 
                nist["compliant_controls"] + 
                iso["compliant_controls"]
            )
        }
