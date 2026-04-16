import ipaddress
from typing import Dict, Any, Tuple


def _is_public_ip(ip: str) -> bool:
    """Return True if IP is a valid, public (non-RFC1918) address."""
    if not ip:
        return False
    try:
        addr = ipaddress.ip_address(ip)
        return not (addr.is_private or addr.is_loopback or addr.is_link_local)
    except ValueError:
        return False


def _severity_from_level(level: int) -> str:
    if level >= 12:
        return "Critical"
    if level >= 7:
        return "High"
    if level >= 4:
        return "Medium"
    return "Low"


def calculate_risk_score(
    alert: Dict[str, Any],
    asset_context: Dict[str, Any] | None = None,
    user_context: Dict[str, Any] | None = None,
) -> Tuple[int, str]:
    """
    Deterministic risk score for SOC triage.

    Inputs:
        alert: Normalized alert object (as produced by unified_alert_service._normalize
               or _get_wazuh_alert_details in alert_api).
        asset_context: Optional enrichment about the asset (criticality, environment, owner, etc.).
        user_context: Optional enrichment about the user (role, department, privilege level).

    Returns:
        (risk_score, risk_band)
        risk_score: 0-100 integer
        risk_band: 'Low' | 'Medium' | 'High' | 'Critical'
    """
    rule_level = int(alert.get("rule_level") or alert.get("rule", {}).get("level") or 0)
    groups = alert.get("rule_groups") or alert.get("groups") or []
    mitre = alert.get("mitre_techniques") or alert.get("mitre", {}).get("id") or []
    data = alert.get("data") or alert.get("normalized_data") or {}

    score = 0

    # Base on Wazuh rule level (rough mapping of 0-15 to 0-70)
    score += min(max(rule_level, 0), 15) * 4

    # External source IP is higher risk than internal-only
    src_ip = data.get("srcip") or data.get("src_ip") or alert.get("source_ip")
    if _is_public_ip(str(src_ip or "")):
        score += 10

    # Authentication / access control related groups
    auth_groups = {"authentication_failure", "authentication_success", "ssh", "rdp", "win_authentication"}
    if any(g in auth_groups for g in groups):
        score += 5

    # File integrity / malware behaviour
    malware_groups = {"malware", "virustotal", "clamav", "windows_malware", "process_creation"}
    if any(g in malware_groups for g in groups):
        score += 10

    # MITRE coverage: more techniques → slightly higher risk
    if mitre:
        score += min(len(mitre) * 2, 10)

    # Asset criticality boost
    if asset_context:
        criticality = str(asset_context.get("criticality", "")).lower()
        if criticality in ("high", "critical", "tier1"):
            score += 10
        elif criticality in ("medium", "tier2"):
            score += 5

    # User privilege boost
    if user_context:
        role = str(user_context.get("role", "")).lower()
        if any(x in role for x in ["admin", "root", "domain admin", "service account"]):
            score += 10

    score = max(0, min(score, 100))

    if score >= 80:
        band = "Critical"
    elif score >= 60:
        band = "High"
    elif score >= 30:
        band = "Medium"
    else:
        band = "Low"

    return score, band

