"""
AI Investigation API - Backend integration for frontend AI features
Provides logging, persistence, and management for AI investigations
"""
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
import logging
import json
import uuid
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

ai_investigation_bp = Blueprint('ai_investigation', __name__, url_prefix='/api/ai-investigation')

# In-memory storage (replace with database in production)
ai_investigations = {}
ai_models = {}

@ai_investigation_bp.route('/investigate', methods=['POST'])
def investigate_alert():
    """
    AI investigation endpoint that integrates with RAG server
    Logs investigation and stores results for persistence
    """
    try:
        data = request.get_json(silent=True) or {}
        
        # Validate required fields
        required_fields = ['query', 'alert_context']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Generate investigation ID
        investigation_id = str(uuid.uuid4())
        
        # Log investigation request
        investigation = {
            'investigation_id': investigation_id,
            'alert_id': data.get('alert_context', {}).get('alert_id'),
            'query': data['query'],
            'alert_context': data['alert_context'],
            'use_correlation': data.get('use_correlation', False),
            'status': 'processing',
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }
        
        ai_investigations[investigation_id] = investigation
        
        # Forward to RAG server
        try:
            import requests
            rag_response = requests.post(
                'http://localhost:8000/investigate',
                json=data,
                timeout=30
            )
            
            if rag_response.ok:
                rag_data = rag_response.json()
                
                # Update investigation with results
                investigation.update({
                    'status': 'completed',
                    'result': rag_data.get('answer', 'No analysis returned'),
                    'confidence': rag_data.get('confidence', 0.0),
                    'sources': rag_data.get('sources', []),
                    'completed_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                })
                
                return jsonify({
                    'success': True,
                    'investigation_id': investigation_id,
                    'answer': rag_data.get('answer', 'No analysis returned'),
                    'confidence': rag_data.get('confidence', 0.0),
                    'sources': rag_data.get('sources', [])
                })
            else:
                investigation.update({
                    'status': 'failed',
                    'error': 'RAG server error',
                    'completed_at': datetime.utcnow().isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                })
                
                return jsonify({
                    'success': False,
                    'error': 'RAG server unavailable',
                    'investigation_id': investigation_id
                }), 503
                
        except Exception as e:
            logger.error(f"RAG server communication error: {e}")
            investigation.update({
                'status': 'failed',
                'error': str(e),
                'completed_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat()
            })
            
            return jsonify({
                'success': False,
                'error': 'RAG server not running',
                'investigation_id': investigation_id
            }), 503
            
    except Exception as e:
        logger.error(f"AI investigation error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@ai_investigation_bp.route('/investigations', methods=['GET'])
def get_investigations():
    """Get list of AI investigations with filtering"""
    try:
        # Get query parameters
        alert_id = request.args.get('alert_id')
        status = request.args.get('status')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        # Filter investigations
        filtered_investigations = []
        for inv_id, inv_data in ai_investigations.items():
            if alert_id and inv_data.get('alert_id') != alert_id:
                continue
            if status and inv_data.get('status') != status:
                continue
            filtered_investigations.append({
                'investigation_id': inv_id,
                **inv_data
            })
        
        # Sort by created_at (newest first)
        filtered_investigations.sort(
            key=lambda x: x.get('created_at', ''), 
            reverse=True
        )
        
        # Paginate
        total = len(filtered_investigations)
        investigations = filtered_investigations[offset:offset + limit]
        
        return jsonify({
            'success': True,
            'investigations': investigations,
            'pagination': {
                'total': total,
                'limit': limit,
                'offset': offset,
                'has_more': offset + limit < total
            }
        })
        
    except Exception as e:
        logger.error(f"Get investigations error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@ai_investigation_bp.route('/investigations/<investigation_id>', methods=['GET'])
def get_investigation(investigation_id):
    """Get specific investigation details"""
    try:
        if investigation_id not in ai_investigations:
            return jsonify({
                'success': False,
                'error': 'Investigation not found'
            }), 404
        
        investigation = ai_investigations[investigation_id]
        
        return jsonify({
            'success': True,
            'investigation': {
                'investigation_id': investigation_id,
                **investigation
            }
        })
        
    except Exception as e:
        logger.error(f"Get investigation error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@ai_investigation_bp.route('/models', methods=['GET'])
def get_ai_models():
    """Get available AI models and their status"""
    try:
        # Check RAG server status
        models = {
            'rag_server': {
                'name': 'RAG Investigation Model',
                'status': 'unknown',
                'url': 'http://localhost:8000',
                'last_check': datetime.utcnow().isoformat()
            }
        }
        
        # Test RAG server connectivity
        try:
            import requests
            response = requests.get('http://localhost:8000/health', timeout=5)
            if response.ok:
                models['rag_server']['status'] = 'online'
                health_payload = response.json()
                models['rag_server']['active_config'] = {
                    'llm_model': health_payload.get('llm_model'),
                    'investigation_model': health_payload.get('investigation_model'),
                    'embedding_backend': health_payload.get('embedding_backend'),
                    'embedding_model': health_payload.get('embedding_model'),
                }
                try:
                    models_response = requests.get('http://localhost:8000/models', timeout=5)
                    if models_response.ok:
                        models['rag_server']['available_models'] = models_response.json().get('available_models', [])
                except Exception:
                    pass
            else:
                models['rag_server']['status'] = 'error'
        except:
            models['rag_server']['status'] = 'offline'
        
        return jsonify({
            'success': True,
            'models': models
        })
        
    except Exception as e:
        logger.error(f"Get AI models error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@ai_investigation_bp.route('/analytics', methods=['GET'])
def get_ai_analytics():
    """Get AI investigation analytics and metrics"""
    try:
        # Calculate metrics
        total_investigations = len(ai_investigations)
        completed = sum(1 for inv in ai_investigations.values() if inv.get('status') == 'completed')
        failed = sum(1 for inv in ai_investigations.values() if inv.get('status') == 'failed')
        processing = sum(1 for inv in ai_investigations.values() if inv.get('status') == 'processing')
        
        # Calculate average confidence
        completed_investigations = [
            inv for inv in ai_investigations.values() 
            if inv.get('status') == 'completed' and inv.get('confidence')
        ]
        avg_confidence = 0
        if completed_investigations:
            avg_confidence = sum(inv['confidence'] for inv in completed_investigations) / len(completed_investigations)
        
        # Recent activity (last 24 hours)
        cutoff = datetime.utcnow() - timedelta(hours=24)
        recent_investigations = [
            inv for inv in ai_investigations.values()
            if datetime.fromisoformat(inv['created_at']) > cutoff
        ]
        
        return jsonify({
            'success': True,
            'analytics': {
                'total_investigations': total_investigations,
                'completed': completed,
                'failed': failed,
                'processing': processing,
                'success_rate': (completed / total_investigations * 100) if total_investigations > 0 else 0,
                'average_confidence': round(avg_confidence, 2),
                'recent_24h': len(recent_investigations),
                'last_updated': datetime.utcnow().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Get AI analytics error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
