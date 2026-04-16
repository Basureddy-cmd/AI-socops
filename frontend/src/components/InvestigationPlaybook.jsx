import { useState, useEffect } from 'react';
import { CheckCircle, Circle, Book } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';

const InvestigationPlaybook = ({ alert, onStepComplete }) => {
  const [activePlaybook, setActivePlaybook] = useState(null);
  const [completedSteps, setCompletedSteps] = useState([]);
  const [stepNotes, setStepNotes] = useState({});

  const playbooks = {
    'malware': {
      title: 'Malware Investigation',
      description: 'Standard procedure for malware detection alerts',
      steps: [
        {
          id: 1,
          title: 'Check File Hash Reputation',
          description: 'Verify file hash against threat intelligence databases',
          actions: ['Search VirusTotal', 'Check internal hash database', 'Query threat feeds']
        },
        {
          id: 2,
          title: 'Analyze Process Tree',
          description: 'Examine parent and child processes',
          actions: ['Review process execution chain', 'Check for suspicious spawning', 'Analyze command line arguments']
        },
        {
          id: 3,
          title: 'Network Connection Analysis',
          description: 'Investigate network communications',
          actions: ['Check outbound connections', 'Analyze DNS queries', 'Review firewall logs']
        },
        {
          id: 4,
          title: 'System Impact Assessment',
          description: 'Determine scope of potential compromise',
          actions: ['Check file modifications', 'Review registry changes', 'Analyze persistence mechanisms']
        }
      ]
    },
    'brute_force': {
      title: 'Brute Force Investigation',
      description: 'Authentication attack investigation procedure',
      steps: [
        {
          id: 1,
          title: 'Source IP Analysis',
          description: 'Investigate the attacking IP address',
          actions: ['Check IP reputation', 'Analyze geolocation', 'Review previous attacks']
        },
        {
          id: 2,
          title: 'Login Pattern Analysis',
          description: 'Examine authentication attempts',
          actions: ['Count failed attempts', 'Check timing patterns', 'Identify targeted accounts']
        },
        {
          id: 3,
          title: 'Success Verification',
          description: 'Check for successful authentications',
          actions: ['Review successful logins', 'Check account activity', 'Verify legitimate access']
        },
        {
          id: 4,
          title: 'Account Security Review',
          description: 'Assess account security posture',
          actions: ['Check account lockout status', 'Review password policy', 'Verify MFA status']
        }
      ]
    },
    'network_intrusion': {
      title: 'Network Intrusion Investigation',
      description: 'Network-based attack investigation',
      steps: [
        {
          id: 1,
          title: 'Traffic Analysis',
          description: 'Analyze suspicious network traffic',
          actions: ['Review packet captures', 'Check protocol anomalies', 'Analyze payload content']
        },
        {
          id: 2,
          title: 'Lateral Movement Check',
          description: 'Look for signs of lateral movement',
          actions: ['Check internal connections', 'Review authentication logs', 'Analyze file shares access']
        },
        {
          id: 3,
          title: 'Data Exfiltration Assessment',
          description: 'Check for data theft indicators',
          actions: ['Monitor outbound traffic', 'Check large file transfers', 'Review DNS tunneling']
        }
      ]
    },
    'default': {
      title: 'General Security Investigation',
      description: 'Standard investigation procedure for security alerts',
      steps: [
        {
          id: 1,
          title: 'Initial Triage',
          description: 'Perform initial assessment of the alert',
          actions: ['Review alert details', 'Check severity and confidence', 'Identify affected systems']
        },
        {
          id: 2,
          title: 'Context Gathering',
          description: 'Collect additional context and evidence',
          actions: ['Check related alerts', 'Review system logs', 'Analyze user activity']
        },
        {
          id: 3,
          title: 'Impact Assessment',
          description: 'Determine potential impact and scope',
          actions: ['Assess business impact', 'Check data sensitivity', 'Review system criticality']
        },
        {
          id: 4,
          title: 'Response Decision',
          description: 'Determine appropriate response action',
          actions: ['Escalate if needed', 'Document findings', 'Implement containment if required']
        }
      ]
    }
  };

  useEffect(() => {
    // Determine playbook based on alert characteristics
    const alertType = determineAlertType(alert);
    setActivePlaybook(playbooks[alertType] || playbooks.default);
  }, [alert]);

  const determineAlertType = (alert) => {
    const ruleName = (alert.rule_name || '').toLowerCase();
    const description = (alert.description || '').toLowerCase();
    
    if (ruleName.includes('malware') || ruleName.includes('virus') || description.includes('malicious')) {
      return 'malware';
    }
    if (ruleName.includes('brute') || ruleName.includes('authentication') || description.includes('login')) {
      return 'brute_force';
    }
    if (ruleName.includes('network') || ruleName.includes('intrusion') || description.includes('connection')) {
      return 'network_intrusion';
    }
    return 'default';
  };

  const toggleStep = (stepId) => {
    setCompletedSteps(prev => 
      prev.includes(stepId) 
        ? prev.filter(id => id !== stepId)
        : [...prev, stepId]
    );
    
    if (onStepComplete) {
      onStepComplete(stepId, !completedSteps.includes(stepId));
    }
  };

  const addStepNote = (stepId, note) => {
    setStepNotes(prev => ({
      ...prev,
      [stepId]: note
    }));
  };

  const getCompletionPercentage = () => {
    if (!activePlaybook) return 0;
    return Math.round((completedSteps.length / activePlaybook.steps.length) * 100);
  };

  if (!activePlaybook) return null;

  return (
    <Card>
      <div className="space-y-4">
        {/* Playbook Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
              <Book className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900 dark:text-white">{activePlaybook.title}</h3>
              <p className="text-sm text-gray-600 dark:text-gray-400">{activePlaybook.description}</p>
            </div>
          </div>
          <div className="text-right">
            <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">
              {getCompletionPercentage()}%
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400">Complete</div>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
          <div 
            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${getCompletionPercentage()}%` }}
          />
        </div>

        {/* Investigation Steps */}
        <div className="space-y-3">
          {activePlaybook.steps.map((step) => (
            <InvestigationStep
              key={step.id}
              step={step}
              isCompleted={completedSteps.includes(step.id)}
              onToggle={() => toggleStep(step.id)}
              note={stepNotes[step.id] || ''}
              onNoteChange={(note) => addStepNote(step.id, note)}
            />
          ))}
        </div>

        {/* Completion Actions */}
        {getCompletionPercentage() === 100 && (
          <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400" />
              <span className="font-medium text-green-900 dark:text-green-100">Investigation Complete</span>
            </div>
            <p className="text-sm text-green-700 dark:text-green-300 mb-3">
              All investigation steps have been completed. Choose your next action:
            </p>
            <div className="flex gap-2">
              <button className="case-toolbar-btn-success">
                Mark Resolved
              </button>
              <button className="case-toolbar-btn-warning">
                Escalate to Incident
              </button>
              <button className="case-toolbar-btn-neutral">
                Mark False Positive
              </button>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
};

// Individual Investigation Step Component
const InvestigationStep = ({ step, isCompleted, onToggle, note, onNoteChange }) => {
  const [showDetails, setShowDetails] = useState(false);
  const [stepNote, setStepNote] = useState(note);

  const handleNoteSubmit = () => {
    onNoteChange(stepNote);
  };

  return (
    <div className={`border rounded-lg p-3 transition-colors ${
      isCompleted 
        ? 'border-green-300 bg-green-50 dark:bg-green-900/20 dark:border-green-700' 
        : 'border-gray-200 dark:border-gray-700'
    }`}>
      <div className="flex items-start gap-3">
        <button
          onClick={onToggle}
          className="mt-1 flex-shrink-0"
        >
          {isCompleted ? (
            <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400" />
          ) : (
            <Circle className="w-5 h-5 text-gray-400" />
          )}
        </button>
        
        <div className="flex-1">
          <div className="flex items-center justify-between">
            <h4 className={`font-medium ${
              isCompleted 
                ? 'text-green-900 dark:text-green-100 line-through' 
                : 'text-gray-900 dark:text-white'
            }`}>
              {step.title}
            </h4>
            <button
              onClick={() => setShowDetails(!showDetails)}
              className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
            >
              {showDetails ? 'Hide' : 'Show'} Details
            </button>
          </div>
          
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
            {step.description}
          </p>

          {showDetails && (
            <div className="mt-3 space-y-2">
              <div>
                <h5 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Action Items:
                </h5>
                <ul className="text-sm text-gray-600 dark:text-gray-400 space-y-1">
                  {step.actions.map((action, index) => (
                    <li key={index} className="flex items-center gap-2">
                      <span className="w-1 h-1 bg-gray-400 rounded-full"></span>
                      {action}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h5 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Investigation Notes:
                </h5>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={stepNote}
                    onChange={(e) => setStepNote(e.target.value)}
                    placeholder="Add investigation notes..."
                    className="flex-1 px-2 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                  <button
                    onClick={handleNoteSubmit}
                    className="px-2 py-1 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded transition-colors"
                  >
                    Save
                  </button>
                </div>
                {note && (
                  <p className="text-sm text-gray-600 dark:text-gray-400 mt-1 italic">
                    Note: {note}
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default InvestigationPlaybook;