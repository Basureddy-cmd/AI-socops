"""
SOC AI Copilot API
Natural language interface to SOC analytics
"""
from flask import Blueprint, jsonify, request
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.detection_engine import DetectionEngine
from processors.noise_analyzer import NoiseAnalyzer
from services.mitre_service import MitreService
from processors.compliance_mapper import ComplianceMapper
from processors.forensic_score_engine import ForensicScoreEngine
from services.asset_service import AssetService
import logging
import re

logger = logging.getLogger(__name__)

copilot_bp = Blueprint('copilot', __name__, url_prefix='/api/copilot')

# Initialize services
ingestion = IngestionService()
normalizer = LogNormalizer()
detector = DetectionEngine()
noise_analyzer = NoiseAnalyzer()
mitre_service = MitreService()
compliance_mapper = ComplianceMapper()
scorer = ForensicScoreEngine()
asset_service = AssetService()


@copilot_bp.route('/ask', methods=['POST'])
def ask_copilot():
    """
    SOC AI Copilot - Answer analyst questions
    
    Example questions:
    - Why is host X risky?
    - What is our alert noise level?
    - Which alerts should we suppress?
    - Are we compliant with ISO 27001?
    - What attacks are happening now?
    """
    try:
        data = request.get_json()
        question = data.get('question', '').lower()
        
        if not question:
            return jsonify({
                "status": "error",
                "message": "Please provide a question"
            }), 400
        
        # Analyze question and route to appropriate handler
        response = _analyze_and_respond(question)
        
        return jsonify({
            "status": "success",
            "question": data.get('question'),
            "answer": response["answer"],
            "data": response.get("data"),
            "recommendations": response.get("recommendations", [])
        }), 200
        
    except Exception as e:
        logger.exception("Copilot error")
        return jsonify({
            "status": "error",
            "message": "I encountered an error processing your question"
        }), 500


def _analyze_and_respond(question):
    """Analyze question and generate response"""
    
    # Noise-related questions
    if any(word in question for word in ['noise', 'noisy', 'false positive']):
        return _handle_noise_question(question)
    
    # Risk/forensic questions
    if any(word in question for word in ['risk', 'risky', 'dangerous', 'vulnerable', 'forensic']):
        return _handle_risk_question(question)
    
    # MITRE questions
    if any(word in question for word in ['mitre', 'attack', 'technique', 'tactic', 'coverage', 'gap']):
        return _handle_mitre_question(question)
    
    # Compliance questions
    if any(word in question for word in ['compliance', 'compliant', 'pci', 'iso', 'nist']):
        return _handle_compliance_question(question)
    
    # Suppression questions
    if any(word in question for word in ['suppress', 'suppression', 'ignore', 'filter']):
        return _handle_suppression_question(question)
    
    # Threat/detection questions
    if any(word in question for word in ['threat', 'attack', 'detection', 'incident', 'happening']):
        return _handle_threat_question(question)
    
    # Asset questions
    if any(word in question for word in ['asset', 'agent', 'host', 'system', 'server']):
        return _handle_asset_question(question)
    
    # Overview/status questions
    if any(word in question for word in ['status', 'overview', 'summary', 'posture', 'score']):
        return _handle_overview_question(question)
    
    # Default response
    return {
        "answer": "I can help you with:\n"
                 "• Alert noise analysis\n"
                 "• Risk assessment\n"
                 "• MITRE ATT&CK coverage\n"
                 "• Compliance status\n"
                 "• Threat detection\n"
                 "• Asset inventory\n"
                 "• ML suppression recommendations\n\n"
                 "Try asking: 'What is our alert noise level?' or 'Which hosts are most risky?'"
    }


def _handle_noise_question(question):
    """Handle noise-related questions"""
    raw_alerts = ingestion.fetch_alerts_optimized(24, limit=10000)
    alerts = [normalizer.normalize_alert(a) for a in raw_alerts if a]
    
    analysis = noise_analyzer.analyze_noise(alerts)
    stats = analysis["noise_statistics"]
    noisy_agents = analysis["noisy_agents"][:3]
    
    answer = f"**Alert Noise Analysis**\n\n"
    answer += f"Current noise level: **{stats['estimated_noise_percentage']:.1f}%**\n"
    answer += f"Total alerts: {stats['total_alerts']:,}\n"
    answer += f"Actionable alerts: {stats['actionable_alerts']:,}\n\n"
    
    if noisy_agents:
        answer += "**Top Noisy Agents:**\n"
        for agent in noisy_agents:
            answer += f"• {agent['agent']}: {agent['alert_count']:,} alerts ({agent['noise_percentage']:.1f}%)\n"
    
    recommendations = [
        {
            "priority": "high",
            "action": "Review and tune noisy agents",
            "impact": f"Could reduce noise by {stats['estimated_noise_percentage']:.0f}%"
        }
    ]
    
    if stats['estimated_noise_percentage'] > 80:
        recommendations.append({
            "priority": "high",
            "action": "Implement ML-based suppression",
            "impact": "Automatically filter expected behavior"
        })
    
    return {
        "answer": answer,
        "data": analysis,
        "recommendations": recommendations
    }


def _handle_risk_question(question):
    """Handle risk assessment questions"""
    # Extract host name if mentioned
    host_match = re.search(r'(fidelis-[\w-]+|socwazuh)', question, re.IGNORECASE)
    
    raw_alerts = ingestion.fetch_alerts(24, limit=500)
    vulnerabilities = ingestion.fetch_vulnerability_data(limit=100)
    fim_events = ingestion.fetch_fim_events(24, limit=100)
    
    alerts = [normalizer.normalize_alert(a) for a in raw_alerts if a]
    scores = scorer.calculate_asset_scores(alerts, vulnerabilities, fim_events)
    
    if host_match:
        # Specific host question
        host_name = host_match.group(1)
        host_score = next((s for s in scores if host_name.lower() in s['asset'].lower()), None)
        
        if host_score:
            answer = f"**Risk Analysis for {host_score['asset']}**\n\n"
            answer += f"Risk Score: **{host_score['risk_score']}/100** ({host_score['severity'].upper()})\n\n"
            answer += f"**Contributing Factors:**\n"
            answer += f"• Alerts: {host_score['alerts']} ({host_score['high_severity_alerts']} high severity)\n"
            answer += f"• Vulnerabilities: {host_score['vulnerabilities']} ({host_score['critical_vulns']} critical)\n"
            answer += f"• MITRE Techniques: {host_score['mitre_techniques']}\n"
            answer += f"• File Changes: {host_score['fim_changes']}\n"
            
            recommendations = []
            if host_score['critical_vulns'] > 0:
                recommendations.append({
                    "priority": "critical",
                    "action": f"Patch {host_score['critical_vulns']} critical vulnerabilities immediately",
                    "impact": "Reduce attack surface"
                })
            if host_score['high_severity_alerts'] > 10:
                recommendations.append({
                    "priority": "high",
                    "action": "Investigate high-severity alerts",
                    "impact": "Identify active threats"
                })
            
            return {
                "answer": answer,
                "data": host_score,
                "recommendations": recommendations
            }
    
    # General risk overview
    critical_assets = [s for s in scores if s['severity'] in ['critical', 'high']][:5]
    
    answer = f"**Overall Risk Assessment**\n\n"
    answer += f"Total assets analyzed: {len(scores)}\n"
    answer += f"High-risk assets: {len(critical_assets)}\n\n"
    
    if critical_assets:
        answer += "**Top Risk Assets:**\n"
        for asset in critical_assets:
            answer += f"• {asset['asset']}: {asset['risk_score']}/100 ({asset['severity'].upper()})\n"
    
    recommendations = [
        {
            "priority": "high",
            "action": "Focus on high-risk assets first",
            "impact": "Reduce overall security risk"
        }
    ]
    
    return {
        "answer": answer,
        "data": {"critical_assets": critical_assets},
        "recommendations": recommendations
    }


def _handle_mitre_question(question):
    """Handle MITRE ATT&CK questions"""
    raw_alerts = ingestion.fetch_alerts_optimized(24, limit=10000)
    alerts = [normalizer.normalize_alert(a) for a in raw_alerts if a]
    
    analysis = mitre_service.analyze_mitre_coverage(alerts)
    coverage = analysis["coverage_matrix"]
    top_techniques = analysis["top_techniques"][:5]
    
    answer = f"**MITRE ATT&CK Coverage**\n\n"
    answer += f"Coverage: **{coverage['coverage_percentage']:.1f}%**\n"
    answer += f"Techniques detected: {coverage['total_techniques_detected']}\n"
    answer += f"Tactics detected: {coverage['total_tactics_detected']}\n\n"
    
    if top_techniques:
        answer += "**Most Frequent Techniques:**\n"
        for tech in top_techniques:
            answer += f"• {tech['technique_id']} - {tech['technique_name']}: {tech['occurrences']} times\n"
    
    recommendations = []
    if coverage['coverage_percentage'] < 10:
        recommendations.append({
            "priority": "medium",
            "action": "Expand detection rules to cover more MITRE techniques",
            "impact": "Improve threat detection capabilities"
        })
    
    return {
        "answer": answer,
        "data": analysis,
        "recommendations": recommendations
    }


def _handle_compliance_question(question):
    """Handle compliance questions"""
    raw_alerts = ingestion.fetch_alerts(24, limit=500)
    alerts = [normalizer.normalize_alert(a) for a in raw_alerts if a]
    agents = asset_service._fetch_agents()
    
    analysis = compliance_mapper.analyze_compliance(alerts, agents)
    summary = analysis["overall_summary"]
    
    answer = f"**Compliance Status**\n\n"
    answer += f"Overall Coverage: **{summary['overall_coverage']:.1f}%**\n\n"
    
    for framework in ['pci_dss', 'nist_csf', 'iso_27001']:
        fw_data = analysis[framework]
        answer += f"**{fw_data['framework']}:** {fw_data['coverage_percentage']:.1f}%\n"
        answer += f"  Compliant: {fw_data['compliant_controls']}/{fw_data['total_controls']} controls\n"
    
    recommendations = []
    if summary['overall_coverage'] < 70:
        recommendations.append({
            "priority": "medium",
            "action": "Address missing compliance controls",
            "impact": "Improve regulatory compliance"
        })
    
    return {
        "answer": answer,
        "data": analysis,
        "recommendations": recommendations
    }


def _handle_suppression_question(question):
    """Handle ML suppression questions"""
    current_alerts = ingestion.fetch_alerts(24, limit=300)
    historical_alerts = ingestion.fetch_alerts(168, limit=300)
    
    current = [normalizer.normalize_alert(a) for a in current_alerts if a]
    historical = [normalizer.normalize_alert(a) for a in historical_alerts if a]
    
    from processors.ml_suppression_engine import MLSuppressionEngine
    ml_engine = MLSuppressionEngine()
    analysis = ml_engine.analyze_for_suppression(current, historical)
    
    candidates = analysis["suppression_candidates"][:5]
    
    answer = f"**ML Suppression Recommendations**\n\n"
    answer += f"Analyzed: {analysis['total_analyzed']} current alerts\n"
    answer += f"Suppression candidates: {len(candidates)}\n\n"
    
    if candidates:
        answer += "**Top Suppression Candidates:**\n"
        for candidate in candidates:
            answer += f"• Rule {candidate['rule_id']} on {candidate['host']}\n"
            answer += f"  Pattern: {candidate['pattern']}\n"
            answer += f"  Confidence: {candidate['confidence']:.0%}\n"
    
    recommendations = [
        {
            "priority": "medium",
            "action": "Review and implement suppression rules",
            "impact": "Reduce alert fatigue"
        }
    ]
    
    return {
        "answer": answer,
        "data": analysis,
        "recommendations": recommendations
    }


def _handle_threat_question(question):
    """Handle threat detection questions"""
    raw_alerts = ingestion.fetch_alerts_optimized(24, limit=10000)
    alerts = [normalizer.normalize_alert(a) for a in raw_alerts if a]
    
    detections = detector.detect_threats(alerts)
    
    from processors.correlation_engine import CorrelationEngine
    correlator = CorrelationEngine()
    incidents = correlator.correlate_alerts(alerts)
    
    answer = f"**Current Threat Landscape**\n\n"
    answer += f"Active detections: **{len(detections)}**\n"
    answer += f"Correlated incidents: **{len(incidents)}**\n\n"
    
    if detections:
        answer += "**Active Threats:**\n"
        for detection in detections[:5]:
            answer += f"• {detection['detection_type']}: {detection['alert_count']} events\n"
            answer += f"  Severity: {detection['severity'].upper()}\n"
            answer += f"  Affected hosts: {', '.join(detection['affected_hosts'][:3])}\n"
    
    recommendations = []
    for detection in detections[:3]:
        if detection['severity'] in ['critical', 'high']:
            recommendations.append({
                "priority": detection['severity'],
                "action": f"Investigate {detection['detection_type']} immediately",
                "impact": "Prevent potential breach"
            })
    
    return {
        "answer": answer,
        "data": {"detections": detections, "incidents": incidents},
        "recommendations": recommendations
    }


def _handle_asset_question(question):
    """Handle asset inventory questions"""
    inventory = asset_service.get_asset_inventory()
    
    answer = f"**Asset Inventory**\n\n"
    answer += f"Total agents: **{inventory['total_agents']}**\n"
    answer += f"Active: {inventory['agent_status']['active']}\n"
    answer += f"Disconnected: {inventory['agent_status']['disconnected']}\n\n"
    
    if inventory['os_distribution']:
        answer += "**OS Distribution:**\n"
        for os_info in inventory['os_distribution'][:5]:
            answer += f"• {os_info['os']}: {os_info['count']} ({os_info['percentage']:.1f}%)\n"
    
    recommendations = []
    if inventory['agent_status']['disconnected'] > 0:
        recommendations.append({
            "priority": "medium",
            "action": "Reconnect disconnected agents",
            "impact": "Improve visibility"
        })
    
    return {
        "answer": answer,
        "data": inventory,
        "recommendations": recommendations
    }


def _handle_overview_question(question):
    """Handle overview/status questions"""
    # Get data from security posture endpoint
    raw_alerts = ingestion.fetch_alerts_optimized(24, limit=5000)
    alerts = [normalizer.normalize_alert(a) for a in raw_alerts if a]
    
    detections = detector.detect_threats(alerts)
    noise_stats = noise_analyzer.analyze_noise(alerts)["noise_statistics"]
    
    inventory = asset_service.get_asset_inventory()
    
    # Calculate overall score
    noise_score = max(0, 100 - noise_stats['estimated_noise_percentage'])
    detection_score = min(len(detections) * 10, 100)
    overall_score = int((noise_score * 0.6) + (detection_score * 0.4))
    
    risk_level = "LOW" if overall_score > 75 else "MEDIUM" if overall_score > 50 else "HIGH"
    
    answer = f"**SOC Security Posture**\n\n"
    answer += f"Overall Score: **{overall_score}/100**\n"
    answer += f"Risk Level: **{risk_level}**\n\n"
    answer += f"**Key Metrics:**\n"
    answer += f"• Total Alerts: {len(alerts):,}\n"
    answer += f"• Alert Noise: {noise_stats['estimated_noise_percentage']:.1f}%\n"
    answer += f"• Active Threats: {len(detections)}\n"
    answer += f"• Active Agents: {inventory['agent_status']['active']}\n"
    
    recommendations = [
        {
            "priority": "high",
            "action": "Reduce alert noise to improve analyst efficiency",
            "impact": f"Currently at {noise_stats['estimated_noise_percentage']:.0f}%"
        }
    ]
    
    return {
        "answer": answer,
        "data": {
            "score": overall_score,
            "risk_level": risk_level,
            "metrics": {
                "alerts": len(alerts),
                "noise": noise_stats['estimated_noise_percentage'],
                "threats": len(detections),
                "agents": inventory['agent_status']['active']
            }
        },
        "recommendations": recommendations
    }
