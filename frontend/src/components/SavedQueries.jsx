/**
 * Saved Queries Component
 * Manages saved search queries and filters for alert triage
 */
import React, { useState, useEffect } from 'react';
import { API_BASE_URL } from '../config/api';
import { 
  Search, 
  Save, 
  Bookmark, 
  Tag, 
  Clock, 
  User, 
  Edit, 
  Trash2, 
  Plus,
  Filter,
  TrendingUp,
  X,
  Check
} from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import LoadingSpinner from './LoadingSpinner';

const SavedQueries = ({ onApplyQuery, currentFilters }) => {
  const [queries, setQueries] = useState([]);
  const [categories, setCategories] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showSaveDialog, setShowSaveDialog] = useState(false);
  const [editingQuery, setEditingQuery] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [showPopularOnly, setShowPopularOnly] = useState(false);
  
  // Form state for save/edit dialog
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    category: 'custom',
    filters: {},
    is_public: false,
    tags: []
  });

  useEffect(() => {
    fetchQueries();
  }, [selectedCategory, searchTerm, showPopularOnly]);

  const fetchQueries = async () => {
    try {
      setLoading(true);
      setError(null);

      let url = `${API_BASE_URL}/api/saved-queries`;
      const params = new URLSearchParams();
      
      if (selectedCategory !== 'all') {
        params.append('category', selectedCategory);
      }
      if (searchTerm) {
        params.append('search', searchTerm);
      }
      if (showPopularOnly) {
        url = `${API_BASE_URL}/api/saved-queries/popular`;
      }
      
      const response = await fetch(`${url}?${params}`, {
        headers: { 'X-User-ID': 'demo_user' }
      });

      const data = await response.json();
      
      if (data.success) {
        setQueries(data.data.queries || []);
        if (data.data.categories) {
          setCategories(data.data.categories);
        }
      } else {
        setError(data.message || 'Failed to fetch saved queries');
      }
    } catch (error) {
      console.error('Error fetching saved queries:', error);
      setError('Network error while fetching saved queries');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveQuery = async () => {
    try {
      if (!formData.name.trim()) {
        setError('Query name is required');
        return;
      }

      const queryData = {
        ...formData,
        filters: currentFilters
      };

      const url = editingQuery 
        ? `${API_BASE_URL}/api/saved-queries/${editingQuery.id}`
        : `${API_BASE_URL}/api/saved-queries`;
      
      const method = editingQuery ? 'PUT' : 'POST';

      const response = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
          'X-User-ID': 'demo_user'
        },
        body: JSON.stringify(queryData)
      });

      const data = await response.json();
      
      if (data.success) {
        setShowSaveDialog(false);
        setEditingQuery(null);
        resetForm();
        fetchQueries();
      } else {
        setError(data.message || 'Failed to save query');
      }
    } catch (error) {
      console.error('Error saving query:', error);
      setError('Network error while saving query');
    }
  };

  const handleEditQuery = (query) => {
    setEditingQuery(query);
    setFormData({
      name: query.name,
      description: query.description || '',
      category: query.category,
      filters: query.filters,
      is_public: query.is_public,
      tags: query.tags || []
    });
    setShowSaveDialog(true);
  };

  const handleDeleteQuery = async (queryId) => {
    if (!confirm('Are you sure you want to delete this saved query?')) {
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/saved-queries/${queryId}`, {
        method: 'DELETE',
        headers: { 'X-User-ID': 'demo_user' }
      });

      const data = await response.json();
      
      if (data.success) {
        fetchQueries();
      } else {
        setError(data.message || 'Failed to delete query');
      }
    } catch (error) {
      console.error('Error deleting query:', error);
      setError('Network error while deleting query');
    }
  };

  const handleApplyQuery = async (query) => {
    try {
      // Record usage
      await fetch(`${API_BASE_URL}/api/saved-queries/${query.id}/use`, {
        method: 'POST',
        headers: { 'X-User-ID': 'demo_user' }
      });

      // Apply filters to parent component
      if (onApplyQuery) {
        onApplyQuery(query.filters);
      }
    } catch (error) {
      console.error('Error applying query:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      category: 'custom',
      filters: currentFilters,
      is_public: false,
      tags: []
    });
  };

  const openSaveDialog = () => {
    setEditingQuery(null);
    resetForm();
    setShowSaveDialog(true);
  };

  const getCategoryColor = (category) => {
    const colors = {
      'security': 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
      'compliance': 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
      'threat_hunting': 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200',
      'incident_response': 'bg-orange-100 text-orange-800 dark:bg-orange-900/40 dark:text-orange-200',
      'monitoring': 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
      'custom': 'bg-gray-100 text-gray-800 dark:bg-gray-900/40 dark:text-gray-200'
    };
    return colors[category] || colors.custom;
  };

  const formatUsageCount = (count) => {
    if (count === 0) return 'Never used';
    if (count === 1) return 'Used once';
    return `Used ${count} times`;
  };

  const formatTimestamp = (timestamp) => {
    if (!timestamp) return '';
    try {
      return new Date(timestamp).toLocaleDateString();
    } catch {
      return '';
    }
  };

  if (loading) {
    return (
      <Card>
        <div className="flex items-center justify-center py-8">
          <LoadingSpinner size="lg" />
          <span className="ml-3 text-gray-600 dark:text-gray-400">Loading saved queries...</span>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Saved Queries</h3>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowPopularOnly(!showPopularOnly)}
              className={`px-3 py-1 rounded-lg text-sm transition-colors ${
                showPopularOnly 
                  ? 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200' 
                  : 'bg-gray-100 text-gray-800 dark:bg-gray-900/40 dark:text-gray-200'
              }`}
            >
              <TrendingUp size={16} className="inline mr-1" />
              Popular
            </button>
            <button
              onClick={openSaveDialog}
              className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm transition-colors flex items-center gap-1"
            >
              <Plus size={16} />
              Save Current
            </button>
          </div>
        </div>

        {/* Search and Filters */}
        <div className="flex flex-wrap gap-3">
          <div className="flex items-center gap-2 flex-1 min-w-[200px]">
            <Search size={16} className="text-gray-400" />
            <input
              type="text"
              placeholder="Search saved queries..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
            />
          </div>
          
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
          >
            <option value="all">All Categories</option>
            {Object.entries(categories).map(([key, value]) => (
              <option key={key} value={key}>{value}</option>
            ))}
          </select>
        </div>
      </Card>

      {/* Error Display */}
      {error && (
        <Card>
          <div className="flex items-center justify-between p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
            <span className="text-red-600 dark:text-red-400">{error}</span>
            <button onClick={() => setError(null)} className="text-red-600 dark:text-red-400">
              <X size={16} />
            </button>
          </div>
        </Card>
      )}

      {/* Queries List */}
      {queries.length === 0 ? (
        <Card>
          <div className="text-center py-8">
            <Bookmark className="mx-auto text-gray-400 mb-4" size={48} />
            <p className="text-gray-600 dark:text-gray-400">
              {searchTerm || selectedCategory !== 'all' 
                ? 'No queries found matching your criteria' 
                : 'No saved queries yet'}
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-500 mt-2">
              Save your current search filters to get started
            </p>
          </div>
        </Card>
      ) : (
        <div className="space-y-3">
          {queries.map((query) => (
            <Card key={query.id} className="hover:shadow-md transition-shadow">
              <div className="p-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-2">
                      <h4 className="font-medium text-gray-900 dark:text-white">{query.name}</h4>
                      <Badge className={getCategoryColor(query.category)} size="sm">
                        {categories[query.category] || query.category}
                      </Badge>
                      {query.is_public && (
                        <Badge className="bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200" size="sm">
                          Public
                        </Badge>
                      )}
                    </div>
                    
                    {query.description && (
                      <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">
                        {query.description}
                      </p>
                    )}
                    
                    <div className="flex flex-wrap gap-2 mb-3">
                      {query.tags.map((tag) => (
                        <span key={tag} className="px-2 py-1 text-xs bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300 rounded">
                          #{tag}
                        </span>
                      ))}
                    </div>
                    
                    <div className="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400">
                      <div className="flex items-center gap-1">
                        <Clock size={12} />
                        <span>{formatUsageCount(query.usage_count)}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <User size={12} />
                        <span>By {query.created_by}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <span>Created {formatTimestamp(query.created_at)}</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-2 ml-4">
                    <button
                      onClick={() => handleApplyQuery(query)}
                      className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm transition-colors flex items-center gap-1"
                    >
                      <Filter size={12} />
                      Apply
                    </button>
                    <button
                      onClick={() => handleEditQuery(query)}
                      className="p-1 text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white transition-colors"
                    >
                      <Edit size={16} />
                    </button>
                    <button
                      onClick={() => handleDeleteQuery(query.id)}
                      className="p-1 text-red-600 hover:text-red-800 dark:text-red-400 dark:hover:text-red-300 transition-colors"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Save/Edit Dialog */}
      {showSaveDialog && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              {editingQuery ? 'Edit Saved Query' : 'Save Current Search'}
            </h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Query Name *
                </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  placeholder="e.g., Critical Unassigned Alerts"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Description
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  rows={3}
                  placeholder="Describe what this query finds..."
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Category
                </label>
                <select
                  value={formData.category}
                  onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  {Object.entries(categories).map(([key, value]) => (
                    <option key={key} value={key}>{value}</option>
                  ))}
                </select>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Tags (comma separated)
                </label>
                <input
                  type="text"
                  value={formData.tags.join(', ')}
                  onChange={(e) => setFormData({ 
                    ...formData, 
                    tags: e.target.value.split(',').map(tag => tag.trim()).filter(tag => tag)
                  })}
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  placeholder="e.g., critical, security, priority"
                />
              </div>
              
              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="is_public"
                  checked={formData.is_public}
                  onChange={(e) => setFormData({ ...formData, is_public: e.target.checked })}
                  className="rounded border-gray-300 dark:border-gray-600"
                />
                <label htmlFor="is_public" className="ml-2 text-sm text-gray-700 dark:text-gray-300">
                  Make this query public (visible to all users)
                </label>
              </div>
            </div>
            
            <div className="flex gap-3 mt-6">
              <button
                onClick={handleSaveQuery}
                className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
              >
                {editingQuery ? 'Update' : 'Save'}
              </button>
              <button
                onClick={() => {
                  setShowSaveDialog(false);
                  setEditingQuery(null);
                  resetForm();
                }}
                className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SavedQueries;
