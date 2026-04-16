"""Forensic Scoring API endpoints"""
from flask import Blueprint, jsonify, request
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.forensic_score_engine import ForensicScoreEngine
import logging

logger = logging.getLogger(__name__)

forensic_bp = Blueprint('forensic', __name__, url_prefix='/api/forensic')

# Initialize services once (not per request)
ingestion = IngestionService()
normalizer = LogNormalizer()
scorer = ForensicScoreEngine()


@forensic_bp.route('/scores', methods=['GET'])
def get_forensic_scores():
    """Get forensic risk scores for all assets"""
    # Apply caching (disabled for now to fix import issues)
    # TODO: Re-enable caching once import issues are resolved
    cache_key = f"forensic_scores_{request.args.get('hours', 24)}"
    # Cache result (disabled for now)
    cached_result = None  # get_from_cache(cache_key, timeout=300)
    
    if cached_result:
        return cached_result
    
    try:
        # Validate hours parameter
        try:
            hours = int(request.args.get('hours', 24))
            if hours < 1 or hours > 168:
                return jsonify({
                    "status": "error", 
                    "message": "Hours must be between 1 and 168"
                }), 400
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": "Invalid hours parameter"
            }), 400
        
        # Fetch data with limits directly in query (MUCH FASTER)
        raw_alerts = ingestion.fetch_alerts(hours, limit=500)
        vulnerabilities = ingestion.fetch_vulnerability_data(limit=100)
        fim_events = ingestion.fetch_fim_events(hours, limit=100)
        
        # Normalize alerts safely
        alerts = []
        for alert in raw_alerts:
            if not alert:
                continue
            normalized = normalizer.normalize_alert(alert)
            if normalized:
                alerts.append(normalized)
        
        # Calculate scores
        scores = scorer.calculate_asset_scores(alerts, vulnerabilities, fim_events)
        
        result = jsonify({
            "status": "success",
            "data": {
                "asset_scores": scores,
                "total_assets": len(scores),
                "alerts_processed": len(alerts),
                "vulnerabilities_processed": len(vulnerabilities),
                "fim_events_processed": len(fim_events)
            },
            "metadata": {
                "timeframe_hours": hours,
                "note": "Sample analysis based on limited dataset for performance"
            }
        }), 200
        
        # Cache the result (disabled for now)
        # set_in_cache(cache_key, result)
        
        return result
        
    except Exception:
        logger.exception("Forensic scoring error")
        return jsonify({
            "status": "error", 
            "message": "Internal server error"
        }), 500
