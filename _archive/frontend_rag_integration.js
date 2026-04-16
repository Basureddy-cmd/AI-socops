// Frontend RAG Integration - Add AI Intelligence to your React App
// Integrate with your new RAG server

// RAG Server Configuration
const RAG_SERVER_URL = 'http://localhost:8000';

// AI Assistant Component
export const AIAssistant = () => {
  const [query, setQuery] = useState('');
  const [response, setResponse] = useState(null);
  const [loading, setLoading] = useState(false);
  const [sources, setSources] = useState([]);
  const [correlationContext, setCorrelationContext] = useState(null);

  const askAI = async () => {
    if (!query.trim()) return;
    
    setLoading(true);
    setResponse(null);
    setSources([]);
    setCorrelationContext(null);

    try {
      const res = await fetch(`${RAG_SERVER_URL}/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: query,
          hours: 24,
          use_correlation: true
        })
      });

      const data = await res.json();
      
      setResponse(data.answer);
      setSources(data.sources || []);
      setCorrelationContext(data.correlation_context);
      
    } catch (error) {
      console.error('AI Error:', error);
      setResponse('Sorry, I encountered an error processing your request.');
    } finally {
      setLoading(false);
    }
  };

  const ingestData = async () => {
    try {
      const res = await fetch(`${RAG_SERVER_URL}/ingest`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          hours: 24
        })
      });

      const data = await res.json();
      console.log('Ingestion Result:', data);
      
      // Show success message
      alert(`Successfully ingested ${data.alerts_processed} alerts and created ${data.incidents_created} incidents!`);
      
    } catch (error) {
      console.error('Ingestion Error:', error);
      alert('Error ingesting data. Please check the RAG server.');
    }
  };

  return (
    <div className="ai-assistant" style={{ padding: '20px', border: '1px solid #ddd', borderRadius: '8px', margin: '20px 0' }}>
      <h3>🤖 SOC AI Assistant</h3>
      
      {/* Query Input */}
      <div style={{ marginBottom: '20px' }}>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask anything about your SOC alerts, incidents, or security analysis..."
          style={{ 
            width: '100%', 
            height: '100px', 
            padding: '10px', 
            border: '1px solid #ccc', 
            borderRadius: '4px',
            fontSize: '14px'
          }}
        />
        <div style={{ marginTop: '10px' }}>
          <button 
            onClick={askAI}
            disabled={loading || !query.trim()}
            style={{
              padding: '10px 20px',
              backgroundColor: loading ? '#ccc' : '#007bff',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: loading ? 'not-allowed' : 'pointer',
              fontSize: '14px'
            }}
          >
            {loading ? '🤖 Thinking...' : '🔍 Ask AI'}
          </button>
          
          <button 
            onClick={ingestData}
            style={{
              padding: '10px 20px',
              backgroundColor: '#28a745',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '14px',
              marginLeft: '10px'
            }}
          >
            📥 Ingest Latest Alerts
          </button>
        </div>
      </div>

      {/* AI Response */}
      {response && (
        <div style={{ 
          padding: '15px', 
          backgroundColor: '#f8f9fa', 
          border: '1px solid #e9ecef', 
          borderRadius: '4px',
          marginTop: '20px'
        }}>
          <h4>🤖 AI Analysis:</h4>
          <div style={{ whiteSpace: 'pre-wrap', lineHeight: '1.5' }}>
            {response}
          </div>
        </div>
      )}

      {/* Correlation Context */}
      {correlationContext && (
        <div style={{ 
          padding: '15px', 
          backgroundColor: '#fff3cd', 
          border: '1px solid #ffeaa7', 
          borderRadius: '4px',
          marginTop: '15px'
        }}>
          <h5>🔗 Correlation Context:</h5>
          <div style={{ fontSize: '13px' }}>
            <strong>Recent Incidents:</strong> {correlationContext.recent_incidents}<br/>
            <strong>Attack Patterns:</strong> {correlationContext.attack_patterns?.join(', ') || 'None'}<br/>
            <strong>Avg Confidence:</strong> {correlationContext.avg_confidence}%
          </div>
        </div>
      )}

      {/* Sources */}
      {sources.length > 0 && (
        <div style={{ marginTop: '15px' }}>
          <h5>📚 Sources:</h5>
          <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
            {sources.map((source, index) => (
              <div key={index} style={{ 
                padding: '10px', 
                backgroundColor: '#f8f9fa', 
                border: '1px solid #e9ecef', 
                borderRadius: '4px',
                marginBottom: '8px',
                fontSize: '12px'
              }}>
                <strong>Type:</strong> {source.type}<br/>
                {source.incident_id && <><strong>Incident ID:</strong> {source.incident_id}<br/></>}
                {source.rule_id && <><strong>Rule ID:</strong> {source.rule_id}<br/></>}
                {source.attack_type && <><strong>Attack Type:</strong> {source.attack_type}<br/></>}
                {source.confidence && <><strong>Confidence:</strong> {source.confidence}%<br/></>}
                <strong>Timestamp:</strong> {new Date(source.timestamp).toLocaleString()}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div style={{ textAlign: 'center', padding: '20px' }}>
          <div style={{ 
            display: 'inline-block', 
            padding: '10px 20px', 
            backgroundColor: '#e3f2fd', 
            color: 'white', 
            borderRadius: '4px'
          }}>
            🤖 AI is analyzing your security data...
          </div>
        </div>
      )}
    </div>
  );
};

// Enhanced Alert Component with RAG Integration
export const EnhancedAlert = ({ alert }) => {
  const [aiExplanation, setAiExplanation] = useState(null);
  const [loading, setLoading] = useState(false);

  const explainAlert = async () => {
    setLoading(true);
    setAiExplanation(null);

    try {
      const res = await fetch(`${RAG_SERVER_URL}/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: `Explain this Wazuh alert: ${alert.rule?.description || 'Unknown alert'}`,
          hours: 24,
          use_correlation: true
        })
      });

      const data = await res.json();
      setAiExplanation(data.answer);
      
    } catch (error) {
      console.error('Explanation Error:', error);
      setAiExplanation('Error getting AI explanation.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ 
      padding: '15px', 
      border: '1px solid #ddd', 
      borderRadius: '8px', 
      marginBottom: '10px',
      backgroundColor: '#fff'
    }}>
      {/* Alert Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h4 style={{ margin: 0, color: '#dc3545' }}>
          🚨 Alert: {alert.rule?.id || 'Unknown'}
        </h4>
        <span style={{ 
          padding: '4px 8px', 
          backgroundColor: alert.rule?.level === 'high' ? '#dc3545' : 
                       alert.rule?.level === 'medium' ? '#ffc107' : '#28a745',
          color: 'white',
          borderRadius: '4px',
          fontSize: '12px'
        }}>
          {alert.rule?.level?.toUpperCase() || 'UNKNOWN'}
        </span>
      </div>

      {/* Alert Details */}
      <div style={{ marginTop: '10px' }}>
        <p><strong>Rule:</strong> {alert.rule?.description || 'No description'}</p>
        <p><strong>Agent:</strong> {alert.agent?.name || 'Unknown'}</p>
        <p><strong>Timestamp:</strong> {new Date(alert.timestamp).toLocaleString()}</p>
      </div>

      {/* AI Explanation */}
      <div style={{ marginTop: '15px' }}>
        <button 
          onClick={explainAlert}
          disabled={loading}
          style={{
            padding: '8px 16px',
            backgroundColor: loading ? '#6c757d' : '#17a2b8',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: loading ? 'not-allowed' : 'pointer',
            fontSize: '13px'
          }}
        >
          {loading ? '🤖 Analyzing...' : '🧠 AI Explanation'}
        </button>
        
        {aiExplanation && (
          <div style={{ 
            marginTop: '15px', 
            padding: '15px', 
            backgroundColor: '#e7f3ff', 
            border: '1px solid #b3d9ff', 
            borderRadius: '4px'
          }}>
            <h5 style={{ marginTop: 0, color: '#004085' }}>🤖 AI Analysis:</h5>
            <div style={{ whiteSpace: 'pre-wrap', lineHeight: '1.4', fontSize: '13px' }}>
              {aiExplanation}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Usage in your existing React components:
/*
import { AIAssistant, EnhancedAlert } from './frontend_rag_integration';

// Add to your Dashboard.jsx:
<AIAssistant />

// Replace individual alert items with:
<EnhancedAlert alert={alert} />

// Add to your Alerts.jsx:
{alerts.map(alert => (
  <EnhancedAlert key={alert.id} alert={alert} />
))}
*/
