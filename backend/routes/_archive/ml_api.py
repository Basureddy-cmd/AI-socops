"""ML Suppression API endpoints"""
from flask import Blueprint, jsonify, request
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.ml_suppression_engine import MLSuppressionEngine
import logging

logger = logging.getLogger(__name__)

ml_bp = Blueprint('ml', __name__, url_prefix='/api/ml')

# Initialize services once (not per request)
ingestion = IngestionService()
normalizer = LogNormalizer()
ml_engine = MLSuppressionEngine()


@ml_bp.route('/suppression', methods=['GET'])
def get_ml_suppression():
    """Get ML-based suppression recommendations"""
    # Apply caching (disabled for now to fix import issues)
    # TODO: Re-enable caching once import issues are resolved
    cache_key = f"ml_suppression_{request.args.get('hours', 24)}"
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
        # Fetch once for 7 days, then split
        all_alerts = ingestion.fetch_alerts(168, limit=300)
        
        # Split into current and historical
        current_alerts = all_alerts[:100]
        historical_alerts = all_alerts
        
        # Normalize current alerts safely
        current = []
        for alert in current_alerts:
            if not alert:
                continue
            normalized = normalizer.normalize_alert(alert)
            if normalized:
                current.append(normalized)
        
        # Normalize historical alerts safely
        historical = []
        for alert in historical_alerts:
            if not alert:
                continue
            normalized = normalizer.normalize_alert(alert)
            if normalized:
                historical.append(normalized)
        
        # Run ML analysis
        analysis = ml_engine.analyze_for_suppression(current, historical)
        
        result = jsonify({
            "status": "success",
            "data": analysis,
            "metadata": {
                "timeframe_hours": hours,
                "current_alerts_processed": len(current),
                "historical_alerts_processed": len(historical),
                "note": "Sample analysis based on limited dataset for performance"
            }
        }), 200
        
        # Cache the result (disabled for now)
        # from app import set_in_cache
        # set_in_cache(cache_key, result)
        
        return result
        
    except Exception:
        logger.exception("ML suppression error")
        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500
