"""Noise Analysis API endpoints"""
from flask import Blueprint, jsonify, request
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.noise_analyzer import NoiseAnalyzer
import logging

logger = logging.getLogger(__name__)

noise_bp = Blueprint('noise', __name__, url_prefix='/api/noise')

# Initialize services once
ingestion = IngestionService()
normalizer = LogNormalizer()
analyzer = NoiseAnalyzer()


@noise_bp.route('/analysis', methods=['GET'])
def get_noise_analysis():
    """Get comprehensive noise analysis"""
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
        
        raw_alerts = ingestion.fetch_alerts_optimized(hours, limit=10000)
        
        # Normalize alerts safely
        alerts = []
        for alert in raw_alerts:
            if not alert:
                continue
            normalized = normalizer.normalize_alert(alert)
            if normalized:
                alerts.append(normalized)
        
        analysis = analyzer.analyze_noise(alerts)
        
        return jsonify({
            "status": "success",
            "data": analysis,
            "metadata": {
                "timeframe_hours": hours,
                "total_alerts_analyzed": len(alerts)
            }
        }), 200
        
    except Exception:
        logger.exception("Noise analysis error")
        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500
