"""
Saved Queries API
Provides endpoints for managing saved search queries and filters
"""
from flask import Blueprint, jsonify, request
from services.saved_queries_service import saved_queries_service
import logging
from utils.api_response import ok, fail

logger = logging.getLogger(__name__)

saved_queries_bp = Blueprint('saved_queries', __name__, url_prefix='/api/saved-queries')

@saved_queries_bp.route('/', methods=['GET'])
def get_queries():
    """Get all saved queries for the current user"""
    try:
        # Get user ID from request (in production, this would come from auth)
        user_id = request.headers.get('X-User-ID', 'demo_user')
        include_public = request.args.get('include_public', 'true').lower() == 'true'
        category = request.args.get('category')
        search = request.args.get('search')
        
        if search:
            queries = saved_queries_service.search_queries(search, user_id)
        elif category:
            queries = saved_queries_service.get_queries_by_category(category, user_id)
        else:
            queries = saved_queries_service.get_user_queries(user_id, include_public)
        
        return ok(
            data={
                'queries': queries,
                'categories': saved_queries_service.get_query_categories(),
                'total': len(queries)
            },
            message=f"Retrieved {len(queries)} saved queries"
        )
        
    except Exception as e:
        logger.error(f"Error getting saved queries: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/<query_id>', methods=['GET'])
def get_query(query_id: str):
    """Get a specific saved query"""
    try:
        user_id = request.headers.get('X-User-ID', 'demo_user')
        query = saved_queries_service.get_query(query_id, user_id)
        
        if not query:
            return fail("Query not found or access denied", status_code=404)
        
        return ok(
            data=query,
            message=f"Retrieved query '{query['name']}'"
        )
        
    except Exception as e:
        logger.error(f"Error getting query {query_id}: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/', methods=['POST'])
def create_query():
    """Create a new saved query"""
    try:
        user_id = request.headers.get('X-User-ID', 'demo_user')
        query_data = request.get_json()
        
        # Validate required fields
        if not query_data.get('name'):
            return fail("Query name is required", status_code=400)
        
        # Validate filters
        filters = query_data.get('filters', {})
        validated_filters = saved_queries_service.validate_query_filters(filters)
        query_data['filters'] = validated_filters
        
        # Save query
        saved_query = saved_queries_service.save_query(query_data, user_id)
        
        return ok(
            data=saved_query,
            message=f"Saved query '{saved_query['name']}'"
        )
        
    except Exception as e:
        logger.error(f"Error creating saved query: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/<query_id>', methods=['PUT'])
def update_query(query_id: str):
    """Update an existing saved query"""
    try:
        user_id = request.headers.get('X-User-ID', 'demo_user')
        query_data = request.get_json()
        
        # Validate filters if provided
        if 'filters' in query_data:
            filters = query_data['filters']
            validated_filters = saved_queries_service.validate_query_filters(filters)
            query_data['filters'] = validated_filters
        
        # Update query
        updated_query = saved_queries_service.update_query(query_id, query_data, user_id)
        
        if not updated_query:
            return fail("Query not found or access denied", status_code=404)
        
        return ok(
            data=updated_query,
            message=f"Updated query '{updated_query['name']}'"
        )
        
    except Exception as e:
        logger.error(f"Error updating query {query_id}: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/<query_id>', methods=['DELETE'])
def delete_query(query_id: str):
    """Delete a saved query"""
    try:
        user_id = request.headers.get('X-User-ID', 'demo_user')
        
        if saved_queries_service.delete_query(query_id, user_id):
            return ok(message="Query deleted successfully")
        else:
            return fail("Query not found or access denied", status_code=404)
        
    except Exception as e:
        logger.error(f"Error deleting query {query_id}: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/<query_id>/use', methods=['POST'])
def use_query(query_id: str):
    """Mark a query as used (increment usage count)"""
    try:
        user_id = request.headers.get('X-User-ID', 'demo_user')
        
        if saved_queries_service.increment_usage(query_id, user_id):
            return ok(message="Query usage recorded")
        else:
            return fail("Query not found or access denied", status_code=404)
        
    except Exception as e:
        logger.error(f"Error recording query usage {query_id}: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/popular', methods=['GET'])
def get_popular_queries():
    """Get most frequently used queries"""
    try:
        user_id = request.headers.get('X-User-ID', 'demo_user')
        limit = int(request.args.get('limit', 10))
        
        popular_queries = saved_queries_service.get_popular_queries(user_id, limit)
        
        return ok(
            data={
                'queries': popular_queries,
                'limit': limit
            },
            message=f"Retrieved {len(popular_queries)} popular queries"
        )
        
    except Exception as e:
        logger.error(f"Error getting popular queries: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get all available query categories"""
    try:
        categories = saved_queries_service.get_query_categories()
        
        return ok(
            data=categories,
            message="Retrieved query categories"
        )
        
    except Exception as e:
        logger.error(f"Error getting query categories: {e}")
        return fail(str(e), status_code=500)

@saved_queries_bp.route('/validate-filters', methods=['POST'])
def validate_filters():
    """Validate and normalize query filters"""
    try:
        filters = request.get_json().get('filters', {})
        validated_filters = saved_queries_service.validate_query_filters(filters)
        
        return ok(
            data={
                'original_filters': filters,
                'validated_filters': validated_filters,
                'removed_fields': list(set(filters.keys()) - set(validated_filters.keys()))
            },
            message="Filters validated successfully"
        )
        
    except Exception as e:
        logger.error(f"Error validating filters: {e}")
        return fail(str(e), status_code=500)
