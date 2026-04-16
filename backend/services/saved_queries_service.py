"""
Saved Queries Service
Manages user-defined search queries and filters for alert triage
"""
import logging
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import hashlib

logger = logging.getLogger(__name__)

class SavedQueriesService:
    """Service for managing saved search queries and filters"""
    
    def __init__(self):
        # In-memory storage for demo - in production, this would use database
        self.saved_queries = {}
        self.query_categories = {
            'security': 'Security Investigations',
            'compliance': 'Compliance Audits', 
            'threat_hunting': 'Threat Hunting',
            'incident_response': 'Incident Response',
            'monitoring': 'Routine Monitoring',
            'custom': 'Custom Queries'
        }
        
        # Initialize with some example queries
        self._initialize_example_queries()
    
    def _initialize_example_queries(self):
        """Initialize with example saved queries"""
        example_queries = [
            {
                'id': 'critical-unassigned',
                'name': 'Critical Unassigned Alerts',
                'description': 'All critical alerts that need immediate attention',
                'category': 'security',
                'filters': {
                    'severity': 'Critical',
                    'assigned_to': '',
                    'status': 'new'
                },
                'created_by': 'system',
                'created_at': datetime.utcnow().isoformat(),
                'usage_count': 0,
                'is_public': True,
                'tags': ['critical', 'unassigned', 'priority']
            },
            {
                'id': 'failed-auth',
                'name': 'Failed Authentication Attempts',
                'description': 'SSH and login failures across all systems',
                'category': 'security',
                'filters': {
                    'search': 'authentication failure|login failed|ssh failed',
                    'severity': 'High',
                    'timeRange': '24h'
                },
                'created_by': 'system',
                'created_at': datetime.utcnow().isoformat(),
                'usage_count': 0,
                'is_public': True,
                'tags': ['authentication', 'security', 'brute-force']
            },
            {
                'id': 'mitre-t1565',
                'name': 'MITRE T1565 - Data Manipulation',
                'description': 'Alerts related to data manipulation techniques',
                'category': 'threat_hunting',
                'filters': {
                    'mitreId': 'T1565',
                    'timeRange': '7d'
                },
                'created_by': 'system',
                'created_at': datetime.utcnow().isoformat(),
                'usage_count': 0,
                'is_public': True,
                'tags': ['mitre', 't1565', 'data-manipulation']
            },
            {
                'id': 'puppet-errors',
                'name': 'Puppet Agent Errors',
                'description': 'All Puppet agent configuration errors',
                'category': 'monitoring',
                'filters': {
                    'search': 'puppet',
                    'ruleId': '80059',
                    'severity': 'Low'
                },
                'created_by': 'system',
                'created_at': datetime.utcnow().isoformat(),
                'usage_count': 0,
                'is_public': True,
                'tags': ['puppet', 'configuration', 'monitoring']
            },
            {
                'id': 'external-ip',
                'name': 'External Source IPs',
                'description': 'Alerts from external IP addresses',
                'category': 'threat_hunting',
                'filters': {
                    'search': '^(?!192\.168\.|10\.|172\.)',
                    'timeRange': '24h'
                },
                'created_by': 'system',
                'created_at': datetime.utcnow().isoformat(),
                'usage_count': 0,
                'is_public': True,
                'tags': ['external', 'threat', 'network']
            }
        ]
        
        for query in example_queries:
            self.saved_queries[query['id']] = query
    
    def save_query(self, query_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Save a new search query"""
        try:
            # Generate unique ID
            query_id = self._generate_query_id(query_data['name'])
            
            # Prepare query object
            saved_query = {
                'id': query_id,
                'name': query_data['name'],
                'description': query_data.get('description', ''),
                'category': query_data.get('category', 'custom'),
                'filters': query_data.get('filters', {}),
                'created_by': user_id,
                'created_at': datetime.utcnow().isoformat(),
                'updated_at': datetime.utcnow().isoformat(),
                'usage_count': 0,
                'is_public': query_data.get('is_public', False),
                'tags': query_data.get('tags', [])
            }
            
            # Store query
            self.saved_queries[query_id] = saved_query
            
            logger.info(f"Saved query '{query_data['name']}' with ID {query_id}")
            return saved_query
            
        except Exception as e:
            logger.error(f"Error saving query: {e}")
            raise
    
    def update_query(self, query_id: str, query_data: Dict[str, Any], user_id: str) -> Optional[Dict[str, Any]]:
        """Update an existing saved query"""
        try:
            if query_id not in self.saved_queries:
                return None
            
            existing_query = self.saved_queries[query_id]
            
            # Check permissions (user can update their own queries or public queries)
            if existing_query['created_by'] != user_id and not existing_query['is_public']:
                return None
            
            # Update fields
            updatable_fields = ['name', 'description', 'category', 'filters', 'is_public', 'tags']
            for field in updatable_fields:
                if field in query_data:
                    existing_query[field] = query_data[field]
            
            existing_query['updated_at'] = datetime.utcnow().isoformat()
            
            logger.info(f"Updated query '{existing_query['name']}' with ID {query_id}")
            return existing_query
            
        except Exception as e:
            logger.error(f"Error updating query {query_id}: {e}")
            raise
    
    def delete_query(self, query_id: str, user_id: str) -> bool:
        """Delete a saved query"""
        try:
            if query_id not in self.saved_queries:
                return False
            
            query = self.saved_queries[query_id]
            
            # Check permissions
            if query['created_by'] != user_id:
                return False
            
            del self.saved_queries[query_id]
            logger.info(f"Deleted query '{query['name']}' with ID {query_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting query {query_id}: {e}")
            return False
    
    def get_query(self, query_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific saved query"""
        try:
            query = self.saved_queries.get(query_id)
            
            # Check permissions (user can access their own queries or public queries)
            if not query or (query['created_by'] != user_id and not query['is_public']):
                return None
            
            return query
            
        except Exception as e:
            logger.error(f"Error getting query {query_id}: {e}")
            return None
    
    def get_user_queries(self, user_id: str, include_public: bool = True) -> List[Dict[str, Any]]:
        """Get all queries accessible to a user"""
        try:
            user_queries = []
            
            for query in self.saved_queries.values():
                if query['created_by'] == user_id or (include_public and query['is_public']):
                    user_queries.append(query)
            
            # Sort by usage count and recently updated
            user_queries.sort(key=lambda x: (x['usage_count'], x['updated_at']), reverse=True)
            return user_queries
            
        except Exception as e:
            logger.error(f"Error getting user queries: {e}")
            return []
    
    def get_queries_by_category(self, category: str, user_id: str) -> List[Dict[str, Any]]:
        """Get queries by category"""
        try:
            user_queries = self.get_user_queries(user_id)
            return [q for q in user_queries if q['category'] == category]
            
        except Exception as e:
            logger.error(f"Error getting queries by category {category}: {e}")
            return []
    
    def search_queries(self, search_term: str, user_id: str) -> List[Dict[str, Any]]:
        """Search saved queries by name, description, or tags"""
        try:
            user_queries = self.get_user_queries(user_id)
            search_term = search_term.lower()
            
            matching_queries = []
            for query in user_queries:
                # Search in name, description, and tags
                if (search_term in query['name'].lower() or 
                    search_term in query.get('description', '').lower() or
                    any(search_term in tag.lower() for tag in query.get('tags', []))):
                    matching_queries.append(query)
            
            return matching_queries
            
        except Exception as e:
            logger.error(f"Error searching queries: {e}")
            return []
    
    def increment_usage(self, query_id: str, user_id: str) -> bool:
        """Increment usage count for a query"""
        try:
            query = self.get_query(query_id, user_id)
            if not query:
                return False
            
            query['usage_count'] += 1
            query['last_used'] = datetime.utcnow().isoformat()
            
            logger.debug(f"Incremented usage for query {query_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error incrementing usage for query {query_id}: {e}")
            return False
    
    def get_popular_queries(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most frequently used queries"""
        try:
            user_queries = self.get_user_queries(user_id)
            
            # Sort by usage count
            user_queries.sort(key=lambda x: x['usage_count'], reverse=True)
            return user_queries[:limit]
            
        except Exception as e:
            logger.error(f"Error getting popular queries: {e}")
            return []
    
    def get_query_categories(self) -> Dict[str, str]:
        """Get all available query categories"""
        return self.query_categories.copy()
    
    def validate_query_filters(self, filters: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize query filters"""
        try:
            # Define valid filter keys
            valid_filters = {
                'status', 'severity', 'assigned_to', 'search', 'timeRange',
                'dateFrom', 'dateTo', 'sourceIp', 'destIp', 'ruleId', 
                'mitreId', 'iocSearch', 'autoContained'
            }
            
            # Clean and validate filters
            validated_filters = {}
            for key, value in filters.items():
                if key in valid_filters and value is not None and value != '':
                    validated_filters[key] = str(value).strip()
            
            return validated_filters
            
        except Exception as e:
            logger.error(f"Error validating query filters: {e}")
            return {}
    
    def _generate_query_id(self, name: str) -> str:
        """Generate a unique query ID from name"""
        # Create base ID from name
        base_id = name.lower()
        base_id = ''.join(c for c in base_id if c.isalnum() or c in '-')
        base_id = base_id.replace(' ', '-')
        
        # Add timestamp to ensure uniqueness
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        unique_id = f"{base_id}-{timestamp}"
        
        # Ensure it's unique
        counter = 1
        final_id = unique_id
        while final_id in self.saved_queries:
            final_id = f"{unique_id}-{counter}"
            counter += 1
        
        return final_id

# Global instance
saved_queries_service = SavedQueriesService()
