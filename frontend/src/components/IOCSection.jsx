import { useState, useEffect } from 'react';
import { Search, Shield, ExternalLink, Copy, Ban } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import { API_BASE_URL } from '../config/api';
import { ConfirmModal, ToastStack } from './InlineDialogs';

const IOCSection = ({
  alert,
  onPivotSearch,
  compact = false,
  incidentId = null,
  initialThreatIntel = null,
  sourceIpAllowList = null,
  currentAnalyst = null,
}) => {
  const [iocs, setIocs] = useState({
    ips: [],
    domains: [],
    hashes: [],
    urls: [],
    emails: []
  });
  const [threatIntel, setThreatIntel] = useState(initialThreatIntel || {});
  const [loading, setLoading] = useState(false);
  const [bulkChecking, setBulkChecking] = useState(false);
  const [toast, setToast] = useState(null);
  const [blockTarget, setBlockTarget] = useState(null); // { ioc, type } | null

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    window.setTimeout(() => setToast(null), 3500);
  };

  useEffect(() => {
    extractIOCs();
  }, [alert]);

  useEffect(() => {
    if (initialThreatIntel && typeof initialThreatIntel === 'object') {
      setThreatIntel(initialThreatIntel);
    }
  }, [initialThreatIntel]);

  const extractIOCs = () => {
    if (!alert) return;

    // Build text from all available alert fields
    const parts = [
      alert.raw_log || '',
      alert.description || '',
      alert.source_ip || '',  // Only source IP, not destination
      alert.target_host || '',
      alert.target_user || '',
      JSON.stringify(alert.data || {}),
    ];
    const text = parts.join(' ');
    
    // IP Address extraction (IPv4) - Only source IPs for threat intel
    const ipPattern = /\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b/g;
    const allIPs = [...new Set(text.match(ipPattern) || [])];
    
    const allowList = Array.isArray(sourceIpAllowList) ? sourceIpAllowList : (alert?.source_ip ? [alert.source_ip] : []);

    // Filter for threat intelligence: external source IPs (optionally allow-list scoped)
    const sourceIPs = allIPs.filter(ip => {
      // Only include if allow-list permits (incident can pass multiple source IPs)
      const allowOk = allowList.length ? allowList.includes(ip) : true;
      return allowOk &&
             !ip.startsWith('192.168.') && 
             !ip.startsWith('10.') && 
             !ip.startsWith('172.') && 
             ip !== '127.0.0.1';
    });

    // Domain extraction - Only if it's a source domain
    const domainPattern = /\b[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}\b/g;
    const allDomains = [...new Set(text.match(domainPattern) || [])];
    
    // Filter domains that are likely external threats (exclude internal domains)
    const domains = allDomains.filter(domain => {
      // Exclude common internal/safe domains
      const internalDomains = ['localhost', 'microsoft.com', 'windows.com', 'google.com', 'apple.com'];
      return !internalDomains.some(internal => domain.includes(internal)) && 
             domain.length > 4 && 
             !domain.endsWith('.local') && 
             !domain.endsWith('.internal') && 
             !domain.endsWith('.corp') && 
             !domain.endsWith('.lan');
    });

    // Hash extraction (MD5, SHA1, SHA256)
    const hashPatterns = [
      /\b[a-fA-F0-9]{32}\b/g,  // MD5
      /\b[a-fA-F0-9]{40}\b/g,  // SHA1
      /\b[a-fA-F0-9]{64}\b/g   // SHA256
    ];
    
    let hashes = [];
    hashPatterns.forEach(pattern => {
      const matches = text.match(pattern) || [];
      hashes = [...hashes, ...matches];
    });
    hashes = [...new Set(hashes)];

    // URL extraction
    const urlPattern = /https?:\/\/[^\s<>"{}|\\^`[\]]+/g;
    const urls = [...new Set(text.match(urlPattern) || [])];

    // Email extraction
    const emailPattern = /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g;
    const emails = [...new Set(text.match(emailPattern) || [])];

    setIocs({
      ips: sourceIPs,  // Only external source IPs
      domains,
      hashes,
      urls,
      emails
    });
  };

  const checkThreatIntel = async (ioc, type) => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/threat-intelligence/${encodeURIComponent(ioc)}?type=${type}&priority=high`);
      if (response.ok) {
        const data = await response.json();
        // API returns { success: true, data: { ... } }
        const intel = data.data || data;
        setThreatIntel(prev => ({ ...prev, [ioc]: intel }));
        await persistIncidentSnapshot({ ...threatIntel, [ioc]: intel }, Object.keys({ ...threatIntel, [ioc]: intel }).length);
      }
    } catch (error) {
      console.error('Threat intel lookup error:', error);
    } finally {
      setLoading(false);
    }
  };

  const persistIncidentSnapshot = async (nextThreatIntel, indicatorCount) => {
    if (!incidentId) return;
    try {
      await fetch(`${API_BASE_URL}/api/incidents/${incidentId}/ioc-intel-snapshot`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          analyst: currentAnalyst || 'analyst',
          ioc_results: nextThreatIntel,
          indicator_count: indicatorCount,
        }),
      });
    } catch (e) {
      // Non-fatal; keep UI responsive even if snapshot persistence fails.
      console.warn('Failed to persist incident IOC snapshot:', e);
    }
  };

  const checkAllThreatIntel = async () => {
    const allItems = [
      ...iocs.ips.map(i => ({ ioc: i, type: 'ip' })),
      ...iocs.domains.map(i => ({ ioc: i, type: 'domain' })),
      ...iocs.hashes.map(i => ({ ioc: i, type: 'hash' })),
      ...iocs.urls.map(i => ({ ioc: i, type: 'url' })),
      ...iocs.emails.map(i => ({ ioc: i, type: 'email' })),
    ];
    if (allItems.length === 0) return;

    setBulkChecking(true);
    try {
      const results = await Promise.all(
        allItems.map(async ({ ioc, type }) => {
          try {
            const response = await fetch(`${API_BASE_URL}/api/threat-intelligence/${encodeURIComponent(ioc)}?type=${type}&priority=high`);
            if (!response.ok) return [ioc, null];
            const data = await response.json();
            return [ioc, data.data || data];
          } catch (err) {
            console.error(`Threat intel lookup failed for ${ioc}:`, err);
            return [ioc, null];
          }
        })
      );

      const nextIntel = {};
      results.forEach(([ioc, intel]) => {
        if (intel) nextIntel[ioc] = intel;
      });
      setThreatIntel(prev => ({ ...prev, ...nextIntel }));
      await persistIncidentSnapshot({ ...threatIntel, ...nextIntel }, Object.keys({ ...threatIntel, ...nextIntel }).length);
    } finally {
      setBulkChecking(false);
    }
  };

  const pivotSearch = (type, value) => {
    if (onPivotSearch) {
      onPivotSearch(type, value);
    } else {
      // Default pivot search - open new search with IOC
      const searchUrl = `/alerts?${type}=${encodeURIComponent(value)}`;
      window.open(searchUrl, '_blank');
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    showToast('Copied to clipboard', 'success');
  };

  const runBlockIOC = async () => {
    if (!blockTarget) return;
    const { ioc, type } = blockTarget;
    setBlockTarget(null);
    // The backend does not expose /api/security/block yet.
    // Keep the analyst flow non-breaking and explicit.
    showToast(`Block action for ${type} ${ioc} is not wired yet. Use containment playbook in Incident view.`, 'info');
  };

  const getThreatLevel = (intel) => {
    if (!intel) return null;
    
    if (intel.is_malicious || intel.malicious || intel.reputation === 'malicious') {
      return { level: 'high', color: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200', text: 'Malicious' };
    }
    if (intel.is_suspicious || intel.suspicious || intel.reputation === 'suspicious') {
      return { level: 'medium', color: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200', text: 'Suspicious' };
    }
    if (intel.reputation_score !== undefined) {
      if (intel.reputation_score < 30) {
        return { level: 'high', color: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200', text: `Risk: ${intel.reputation_score}` };
      }
      if (intel.reputation_score < 60) {
        return { level: 'medium', color: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200', text: `Risk: ${intel.reputation_score}` };
      }
      return { level: 'low', color: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200', text: `Clean (${intel.reputation_score})` };
    }
    if (intel.clean || intel.reputation === 'clean') {
      return { level: 'low', color: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200', text: 'Clean' };
    }
    return { level: 'unknown', color: 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200', text: 'Unknown' };
  };

  const IOCItem = ({ ioc, type }) => {
    const intel = threatIntel[ioc];
    const threat = getThreatLevel(intel);

    return (
      <div className={`border border-gray-200 dark:border-gray-700 rounded-lg ${compact ? 'p-2' : 'p-3'} hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors`}>
        <div className="flex items-start justify-between mb-2">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className="font-mono text-sm text-gray-900 dark:text-white truncate">{ioc}</span>
              {threat && (
                <Badge className={threat.color}>
                  {threat.text}
                </Badge>
              )}
            </div>
            
            {/* Enhanced Threat Intel Details */}
            {intel && (
              <div className="space-y-2 text-xs">
                {/* Reputation Score */}
                {intel.reputation_score !== undefined && (
                  <div className="flex items-center gap-2">
                    <span className="text-gray-600 dark:text-gray-400">Reputation Score:</span>
                    <div className="flex items-center gap-1">
                      <div className={`w-2 h-2 rounded-full ${
                        intel.reputation_score < 30 ? 'bg-red-500' :
                        intel.reputation_score < 60 ? 'bg-orange-500' :
                        intel.reputation_score < 80 ? 'bg-yellow-500' : 'bg-green-500'
                      }`}></div>
                      <span className="font-medium">{intel.reputation_score}/100</span>
                    </div>
                  </div>
                )}

                {/* Sources */}
                {intel.sources && intel.sources.length > 0 && (
                  <div>
                    <span className="text-gray-600 dark:text-gray-400">Sources: </span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {intel.sources.map((source, index) => (
                        <Badge key={index} className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 text-xs">
                          {source}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {/* Threat Types */}
                {(intel.threat_types || intel.threat_categories) &&
                  (intel.threat_types || intel.threat_categories).length > 0 && (
                  <div>
                    <span className="text-gray-600 dark:text-gray-400">Threat Types: </span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {(intel.threat_types || intel.threat_categories).map((threat, index) => (
                        <Badge key={index} className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 text-xs">
                          {threat}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                {/* Malicious/Suspicious Flags */}
                {(intel.is_malicious || intel.is_suspicious) && (
                  <div className="flex items-center gap-2">
                    {intel.is_malicious && (
                      <Badge className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200">
                        Malicious
                      </Badge>
                    )}
                    {intel.is_suspicious && (
                      <Badge className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200">
                        Suspicious
                      </Badge>
                    )}
                  </div>
                )}

                {/* Confidence */}
                {intel.confidence && (
                  <div className="flex items-center gap-2">
                    <span className="text-gray-600 dark:text-gray-400">Confidence:</span>
                    <span className="font-medium">{Math.round(intel.confidence * 100)}%</span>
                  </div>
                )}

                {/* VirusTotal stats */}
                {intel.vt_stats && (
                  <div className="flex items-center gap-3 text-xs">
                    <span className="text-gray-600 dark:text-gray-400">VT:</span>
                    <span>M {intel.vt_stats.malicious || 0}</span>
                    <span>S {intel.vt_stats.suspicious || 0}</span>
                    <span>U {intel.vt_stats.undetected || 0}</span>
                  </div>
                )}

                {/* Provider-specific details */}
                {intel.provider_details?.virustotal && (
                  <div className="mt-1 p-2 bg-gray-50 dark:bg-gray-900 rounded text-xs">
                    <p className="text-gray-600 dark:text-gray-400 mb-1">VirusTotal</p>
                    <p className="text-gray-800 dark:text-gray-200">
                      {intel.provider_details.virustotal.details || 'No extra details'}
                    </p>
                  </div>
                )}
                {intel.provider_details?.abuseipdb && (
                  <div className="mt-1 p-2 bg-gray-50 dark:bg-gray-900 rounded text-xs">
                    <p className="text-gray-600 dark:text-gray-400 mb-1">AbuseIPDB</p>
                    <p className="text-gray-800 dark:text-gray-200">
                      confidence {intel.provider_details.abuseipdb.abuse_confidence ?? 'N/A'}%, reports {intel.provider_details.abuseipdb.total_reports ?? 0}
                    </p>
                  </div>
                )}
                {intel.provider_details?.otx && (
                  <div className="mt-1 p-2 bg-gray-50 dark:bg-gray-900 rounded text-xs">
                    <p className="text-gray-600 dark:text-gray-400 mb-1">AlienVault OTX</p>
                    <p className="text-gray-800 dark:text-gray-200">
                      pulses {intel.provider_details.otx.pulse_count ?? 0}
                    </p>
                  </div>
                )}

                {/* Last Seen */}
                {intel.last_seen && (
                  <div className="flex items-center gap-2">
                    <span className="text-gray-600 dark:text-gray-400">Last Seen:</span>
                    <span>{new Date(intel.last_seen).toLocaleString()}</span>
                  </div>
                )}

                {/* Additional Details */}
                {intel.details && (
                  <div className="mt-2 p-2 bg-gray-50 dark:bg-gray-900 rounded text-xs">
                    <span className="text-gray-600 dark:text-gray-400">Details: </span>
                    <span className="text-gray-800 dark:text-gray-200">{intel.details}</span>
                  </div>
                )}

                {/* Note */}
                {intel.note && (
                  <div className="text-gray-500 dark:text-gray-400 italic">
                    {intel.note}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
        
        <div className="flex items-center gap-1 mt-3 pt-2 border-t border-gray-200 dark:border-gray-700">
          <button
            onClick={() => pivotSearch(type, ioc)}
            className="p-1 text-blue-600 dark:text-blue-400 hover:bg-blue-100 dark:hover:bg-blue-900/20 rounded transition-colors"
            title="Search related alerts"
          >
            <Search size={14} />
          </button>
          
          <button
            onClick={() => checkThreatIntel(ioc, type)}
            className="p-1 text-green-600 dark:text-green-400 hover:bg-green-100 dark:hover:bg-green-900/20 rounded transition-colors"
            title="Check threat intelligence"
            disabled={loading}
          >
            <Shield size={14} />
          </button>
          
          <button
            onClick={() => copyToClipboard(ioc)}
            className="p-1 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded transition-colors"
            title="Copy to clipboard"
          >
            <Copy size={14} />
          </button>
          
          {(type === 'ip' || type === 'domain') && (
            <button
              onClick={() => setBlockTarget({ ioc, type })}
              className="p-1 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/20 rounded transition-colors"
              title="Block this IOC"
            >
              <Ban size={14} />
            </button>
          )}
          
          <button
            onClick={() => window.open(`https://www.virustotal.com/gui/search/${ioc}`, '_blank')}
            className="p-1 text-purple-600 dark:text-purple-400 hover:bg-purple-100 dark:hover:bg-purple-900/20 rounded transition-colors"
            title="Check on VirusTotal"
          >
            <ExternalLink size={14} />
          </button>
        </div>
      </div>
    );
  };

  const totalIOCs = Object.values(iocs).reduce((sum, arr) => sum + arr.length, 0);

  if (totalIOCs === 0) {
    return (
      <Card compact={compact}>
        <div className={`text-center ${compact ? 'py-3' : 'py-6'}`}>
          <Shield size={compact ? 28 : 48} className="mx-auto text-gray-400 mb-2" />
          <p className="text-gray-600 dark:text-gray-400">No IOCs extracted from this alert</p>
          <p className="text-sm text-gray-500 dark:text-gray-500 mt-1">
            IOCs are automatically extracted from alert logs and metadata
          </p>
        </div>
      </Card>
    );
  }

  return (
    <Card compact={compact}>
      <div className={compact ? 'space-y-2' : 'space-y-4'}>
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className={`${compact ? 'p-1.5 rounded-sm' : 'p-2 rounded-lg'} bg-purple-100 dark:bg-purple-900/20`}>
              <Shield className={`${compact ? 'w-4 h-4' : 'w-5 h-5'} text-purple-600 dark:text-purple-400`} />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900 dark:text-white">Indicators of Compromise</h3>
              <p className={`${compact ? 'text-xs' : 'text-sm'} text-gray-600 dark:text-gray-400`}>
                {totalIOCs} IOCs extracted from alert data
              </p>
            </div>
          </div>
          
          <button
            onClick={checkAllThreatIntel}
            className="case-toolbar-btn-purple"
            disabled={loading || bulkChecking}
          >
            {bulkChecking ? 'Checking all...' : 'Check All Threat Intel'}
          </button>
        </div>

        {/* IOC Categories */}
        <div className={`grid grid-cols-1 lg:grid-cols-2 ${compact ? 'gap-2' : 'gap-4'}`}>
          {/* IP Addresses */}
          {iocs.ips.length > 0 && (
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-2 flex items-center gap-2">
                <span>IP Addresses</span>
                <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200">
                  {iocs.ips.length}
                </Badge>
              </h4>
              <div className="space-y-2">
                {iocs.ips.map(ip => (
                  <IOCItem key={ip} ioc={ip} type="ip" />
                ))}
              </div>
            </div>
          )}

          {/* Domains */}
          {iocs.domains.length > 0 && (
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-2 flex items-center gap-2">
                <span>Domains</span>
                <Badge className="bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">
                  {iocs.domains.length}
                </Badge>
              </h4>
              <div className="space-y-2">
                {iocs.domains.map(domain => (
                  <IOCItem key={domain} ioc={domain} type="domain" />
                ))}
              </div>
            </div>
          )}

          {/* File Hashes */}
          {iocs.hashes.length > 0 && (
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-2 flex items-center gap-2">
                <span>File Hashes</span>
                <Badge className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200">
                  {iocs.hashes.length}
                </Badge>
              </h4>
              <div className="space-y-2">
                {iocs.hashes.map(hash => (
                  <IOCItem key={hash} ioc={hash} type="hash" />
                ))}
              </div>
            </div>
          )}

          {/* URLs */}
          {iocs.urls.length > 0 && (
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-2 flex items-center gap-2">
                <span>URLs</span>
                <Badge className="bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200">
                  {iocs.urls.length}
                </Badge>
              </h4>
              <div className="space-y-2">
                {iocs.urls.map(url => (
                  <IOCItem key={url} ioc={url} type="url" />
                ))}
              </div>
            </div>
          )}

          {/* Email Addresses */}
          {iocs.emails.length > 0 && (
            <div>
              <h4 className="font-medium text-gray-900 dark:text-white mb-2 flex items-center gap-2">
                <span>Email Addresses</span>
                <Badge className="bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200">
                  {iocs.emails.length}
                </Badge>
              </h4>
              <div className="space-y-2">
                {iocs.emails.map(email => (
                  <IOCItem key={email} ioc={email} type="email" />
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className={`border-t border-gray-200 dark:border-gray-700 ${compact ? 'pt-2' : 'pt-4'}`}>
          <div className="mb-3 text-xs text-gray-600 dark:text-gray-400">
            Threat intel results loaded: <span className="font-medium text-gray-900 dark:text-white">{Object.keys(threatIntel).length}</span> / {totalIOCs}
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => {
                const allIOCs = [...iocs.ips, ...iocs.domains, ...iocs.hashes, ...iocs.urls, ...iocs.emails];
                copyToClipboard(allIOCs.join('\n'));
              }}
              className="case-toolbar-btn-neutral"
            >
              Copy All IOCs
            </button>
            
            <button
              onClick={() => {
                const maliciousIOCs = Object.entries(threatIntel)
                  .filter(([_, intel]) =>
                    intel?.is_malicious ||
                    intel?.malicious ||
                    intel?.reputation === 'malicious' ||
                    (typeof intel?.reputation_score === 'number' && intel.reputation_score < 30)
                  )
                  .map(([ioc]) => ioc);

                if (maliciousIOCs.length > 0) {
                  copyToClipboard(maliciousIOCs.join('\n'));
                } else {
                  showToast('No malicious IOCs found', 'info');
                }
              }}
              className="case-toolbar-btn-danger"
            >
              Copy Malicious IOCs
            </button>
          </div>
        </div>
      </div>
      <ConfirmModal
        open={!!blockTarget}
        title="Block IOC"
        message={blockTarget ? `Send block request for ${blockTarget.type}: ${blockTarget.ioc}?` : ''}
        confirmLabel="Block"
        cancelLabel="Cancel"
        danger
        onCancel={() => setBlockTarget(null)}
        onConfirm={runBlockIOC}
      />
      <ToastStack toast={toast} />
    </Card>
  );
};

export default IOCSection;