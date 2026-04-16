import { useState, useEffect } from 'react';
import { MessageSquare, Send, User, Clock, Edit, Trash2 } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import { API_BASE_URL } from '../config/api';
import { getCurrentAnalyst } from '../utils/currentAnalyst';
import { ConfirmModal, ToastStack } from './InlineDialogs';

const AlertComments = ({ alertId, currentUser }) => {
  const analyst = currentUser || getCurrentAnalyst();
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [commentType, setCommentType] = useState('investigation');
  const [loading, setLoading] = useState(false);
  const [deleteId, setDeleteId] = useState(null);
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    window.setTimeout(() => setToast(null), 3500);
  };

  useEffect(() => {
    fetchComments();
  }, [alertId]);

  // Backend-driven refresh (from Header button) without full page reload.
  useEffect(() => {
    const onBackendRefreshed = () => {
      fetchComments();
    };
    window.addEventListener('app:backend-refreshed', onBackendRefreshed);
    return () => window.removeEventListener('app:backend-refreshed', onBackendRefreshed);
  }, [alertId]);

  const fetchComments = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/timeline`);
      if (response.ok) {
        const data = await response.json();
        // Filter for note-like timeline events
        const commentEvents = data.timeline?.filter(event => 
          ['note_added', 'comment', 'investigation', 'analysis', 'action', 'escalation'].includes(event.event_type)
        ) || [];
        setComments(commentEvents);
      }
    } catch (error) {
      console.error('Error fetching comments:', error);
    }
  };

  const addComment = async () => {
    if (!newComment.trim()) return;

    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/notes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          analyst: analyst,
          note: newComment,
          note_type: commentType
        })
      });

      if (response.ok) {
        setNewComment('');
        fetchComments();
      }
    } catch (error) {
      console.error('Error adding comment:', error);
    } finally {
      setLoading(false);
    }
  };

  const updateComment = async (commentId, updatedText) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/notes/${commentId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          note: updatedText,
          analyst: analyst
        })
      });

      if (response.ok) {
        fetchComments();
      }
    } catch (error) {
      console.error('Error updating comment:', error);
    }
  };

  const deleteComment = async (commentId) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/alerts/${alertId}/notes/${commentId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        showToast('Note deleted', 'success');
        fetchComments();
      }
    } catch (error) {
      console.error('Error deleting comment:', error);
      showToast('Failed to delete note', 'error');
    }
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleString();
  };

  const getCommentTypeColor = (type) => {
    switch (type) {
      case 'investigation': return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'analysis': return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'action': return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200';
      case 'escalation': return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
    }
  };

  const CommentItem = ({ comment }) => {
    const [isEditing, setIsEditing] = useState(false);
    const [editText, setEditText] = useState(comment.description || comment.note || '');

    const handleSaveEdit = () => {
      updateComment(comment.id, editText);
      setIsEditing(false);
    };

    return (
      <div className="border-l-4 border-blue-500 pl-4 py-3 bg-gray-50 dark:bg-gray-800/50 rounded-r-lg">
        <div className="flex items-start justify-between mb-2">
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-blue-100 dark:bg-blue-900/20 rounded-full flex items-center justify-center">
                <User size={16} className="text-blue-600 dark:text-blue-400" />
              </div>
              <span className="font-medium text-gray-900 dark:text-white">
                {comment.analyst || comment.user_id || 'Unknown'}
              </span>
            </div>
            
            {comment.note_type && (
              <Badge className={getCommentTypeColor(comment.note_type)}>
                {comment.note_type}
              </Badge>
            )}
          </div>
          
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1 text-sm text-gray-500 dark:text-gray-400">
              <Clock size={14} />
              {formatTimestamp(comment.timestamp || comment.created_at)}
            </div>
            
            {comment.analyst === analyst && (
              <div className="flex items-center gap-1">
                <button
                  onClick={() => setIsEditing(!isEditing)}
                  className="p-1 text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 transition-colors"
                  title="Edit comment"
                >
                  <Edit size={14} />
                </button>
                <button
                  onClick={() => setDeleteId(comment.id)}
                  className="p-1 text-gray-400 hover:text-red-600 dark:hover:text-red-400 transition-colors"
                  title="Delete comment"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            )}
          </div>
        </div>
        
        {isEditing ? (
          <div className="space-y-2">
            <textarea
              value={editText}
              onChange={(e) => setEditText(e.target.value)}
              className="w-full p-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white resize-none"
              rows="3"
            />
            <div className="flex gap-2">
              <button
                onClick={handleSaveEdit}
                className="px-3 py-1 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded transition-colors"
              >
                Save
              </button>
              <button
                onClick={() => {
                  setIsEditing(false);
                  setEditText(comment.description || comment.note || '');
                }}
                className="px-3 py-1 text-sm bg-gray-600 hover:bg-gray-700 text-white rounded transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
            {comment.description || comment.note}
          </p>
        )}
      </div>
    );
  };

  return (
    <Card>
      <ConfirmModal
        open={deleteId !== null}
        title="Delete note"
        message="Remove this investigation note from the alert timeline?"
        confirmLabel="Delete"
        cancelLabel="Cancel"
        danger
        onCancel={() => setDeleteId(null)}
        onConfirm={() => {
          const id = deleteId;
          setDeleteId(null);
          if (id !== null) deleteComment(id);
        }}
      />
      <ToastStack toast={toast} />
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-center gap-3">
          <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
            <MessageSquare className="w-5 h-5 text-blue-600 dark:text-blue-400" />
          </div>
          <div>
            <h3 className="font-semibold text-gray-900 dark:text-white">Investigation Notes</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              {comments.length} comment{comments.length !== 1 ? 's' : ''}
            </p>
          </div>
        </div>

        {/* Comments List */}
        <div className="space-y-3 max-h-96 overflow-y-auto">
          {comments.length === 0 ? (
            <div className="text-center py-6 text-gray-500 dark:text-gray-400">
              <MessageSquare size={48} className="mx-auto mb-2 opacity-50" />
              <p>No investigation notes yet</p>
              <p className="text-sm mt-1">Add the first note to start documenting your investigation</p>
            </div>
          ) : (
            comments.map((comment) => (
              <CommentItem key={comment.id} comment={comment} />
            ))
          )}
        </div>

        {/* Add New Comment */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
          <div className="space-y-3">
            <div className="flex gap-2">
              <select
                value={commentType}
                onChange={(e) => setCommentType(e.target.value)}
                className="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              >
                <option value="investigation">Investigation</option>
                <option value="analysis">Analysis</option>
                <option value="action">Action Taken</option>
                <option value="escalation">Escalation</option>
              </select>
            </div>
            
            <div className="flex gap-2">
              <textarea
                value={newComment}
                onChange={(e) => setNewComment(e.target.value)}
                placeholder="Add investigation note..."
                className="flex-1 p-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white resize-none"
                rows="3"
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                    addComment();
                  }
                }}
              />
            </div>
            
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Tip: Press Ctrl+Enter to submit quickly
              </p>
              <button
                onClick={addComment}
                disabled={!newComment.trim() || loading}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-lg transition-colors"
              >
                <Send size={16} />
                {loading ? 'Adding...' : 'Add Note'}
              </button>
            </div>
          </div>
        </div>

        {/* Quick Templates */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
          <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Quick Templates:</p>
          <div className="flex flex-wrap gap-2">
            {[
              'Initial triage completed',
              'Escalating to L2 analyst',
              'False positive - benign activity',
              'Confirmed malicious - containment required',
              'Awaiting additional information',
              'Investigation complete - no action needed'
            ].map((template) => (
              <button
                key={template}
                onClick={() => setNewComment(template)}
                className="px-2 py-1 text-xs bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded transition-colors"
              >
                {template}
              </button>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
};

export default AlertComments;