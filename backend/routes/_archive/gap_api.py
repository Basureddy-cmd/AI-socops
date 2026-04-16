"""Gap Analysis API endpoints"""
from flask import Blueprint, jsonify, request
from services.ingestion_service import IngestionService
from processors.log_normalizer import LogNormalizer
from processors.gap_analyzer import GapAnalyzer
import logging

logger = logging.getLogger(__name__)

gap_bp = Blueprint('gap', __name__, url_prefix='/api/gap')


@gap_bp.route('/analysis', methods=['GET'])
def get_gap_analysis():
    """Get detection gap analysis"""
    try:
        hours = int(request.args.get('hours', 24))
        days_lookback = int(request.args.get('days', 60))
        
        ingestion = IngestionService()
        raw_alerts = ingestion.fetch_alerts(hours)
        
        normalizer = LogNormalizer()
        alerts = [normalizer.normalize_alert(a) for a in raw_alerts]
        
        analyzer = GapAnalyzer()
        analysis = analyzer.analyze_gaps(alerts, days_lookback)
        
        return jsonify({
            "status": "success",
            "data": analysis
        }), 200
        
    except Exception as e:
        logger.error(f"Gap analysis error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
