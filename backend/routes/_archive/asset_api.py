"""Asset Visibility API endpoints with risk assessment"""
from flask import Blueprint, jsonify, request
from services.asset_service import AssetService
import logging

logger = logging.getLogger(__name__)

asset_bp = Blueprint('asset', __name__, url_prefix='/api/assets')


@asset_bp.route('/inventory', methods=['GET'])
def get_asset_inventory():
    """Get asset inventory with risk assessment"""
    try:
        # Get hours parameter for risk calculation
        hours = int(request.args.get('hours', 24))
        if hours < 1 or hours > 168:
            hours = 24
        
        service = AssetService()
        
        # Use enhanced inventory with risk scores
        inventory = service.get_asset_inventory_with_risk(hours)
        
        return jsonify({
            "status": "success",
            "data": inventory,
            "metadata": {
                "risk_calculation_hours": hours,
                "enrichment_enabled": True
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Asset inventory error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@asset_bp.route('/<agent_id>', methods=['GET'])
def get_asset_details(agent_id):
    """Get detailed asset information"""
    try:
        service = AssetService()
        details = service.get_asset_details(agent_id)
        
        if not details:
            return jsonify({"status": "error", "message": "Agent not found"}), 404
        
        return jsonify({
            "status": "success",
            "data": details
        }), 200
        
    except Exception as e:
        logger.error(f"Asset details error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
