import { useState, useEffect } from 'react';
import { TrendingUp, Clock, Target, AlertTriangle, BarChart3, XCircle, Users } from 'lucide-react';
import Card from './Card';
import Badge from './Badge';
import { API_BASE_URL } from '../config/api';

const TriageMetrics = ({ timeRange = '24h', filters = {} }) => {
  const [metrics, setMetrics] = useState(null);
  const [performance, setPerformance] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingRag, setLoadingRag] = useState(false);
  const [staleData, setStaleData] = useState(false);

  useEffect(() => {
    fetchMetrics();
  }, [timeRange, JSON.stringify(filters)]);

  // Backend-driven refresh (from Header button) without full page reload.
  useEffect(() => {
    const onBackendRefreshed = () => {
      fetchMetrics(false);
    };
    window.addEventListener('app:backend-refreshed', onBackendRefreshed);
    return () => window.removeEventListener('app:backend-refreshed', onBackendRefreshed);
  }, [timeRange, JSON.stringify(filters)]);

  const buildScopedQuery = () => {
    const params = new URLSearchParams({ timeRange });
    Object.entries(filters || {}).forEach(([key, value]) => {
      if (value !== undefined && value !== null && String(value).trim() !== '') {
        params.set(key, String(value));
      }
    });
    return params.toString();
  };

  const normalizeMetrics = (raw = {}) => {
    const sev = raw.severityDistribution || raw.severity_distribution || {};
    const total = Number(raw.total_alerts || 0);
    const visible = Number(raw.visible_alerts || 0);
    return {
      total_alerts: total,
      visible_alerts: Number(raw.visible_alerts || 0),
      raw_alerts: Number(raw.raw_alerts || total),
      suppressed_alerts: Number(raw.suppressed_alerts || 0),
      reduction_pct: Number(raw.reduction_pct || 0),
      sample_cap: Number(raw.sample_cap || 0),
      last_updated: raw.last_updated || null,
      processed_alerts: Number(raw.processed_alerts || 0),
      unprocessed_alerts: Number(raw.unprocessed_alerts || 0),
      processing_rate: Number(raw.processing_rate || 0),
      noise_percentage: Number(raw.noise_percentage || 0),
      active_agents: Number(raw.active_agents || 0),
      severityDistribution: {
        critical: Number(sev.critical || 0),
        high: Number(sev.high || 0),
        medium: Number(sev.medium || 0),
        low: Number(sev.low || 0),
      },
      responseTimeDistribution: raw.responseTimeDistribution || {
        under5min: 0,
        under15min: 0,
        under30min: 0,
        over30min: 0
      },
      analystPerformance: raw.analystPerformance || {
        totalAnalysts: Number(raw.active_agents || 0),
        activeAnalysts: Number(raw.active_agents || 0),
        avgAlertsPerAnalyst: Number(raw.active_agents || 0) > 0 ? (visible / Number(raw.active_agents || 1)).toFixed(1) : 0,
        topPerformer: 'N/A'
      },
      top_rules: Array.isArray(raw.top_rules) ? raw.top_rules : [],
      top_hosts: Array.isArray(raw.top_hosts) ? raw.top_hosts : [],
    };
  };

  const fetchMetrics = async (includeRag = false) => {
    const isInitial = !metrics;
    if (isInitial) setLoading(true);
    try {
      const [baseRes, perfRes, analystsRes] = await Promise.all([
        fetch(`${API_BASE_URL}/api/analytics/triage-metrics?${buildScopedQuery()}`),
        fetch(`${API_BASE_URL}/api/analytics/performance-metrics?${buildScopedQuery()}${includeRag ? '&includeRag=1' : ''}`),
        fetch(`${API_BASE_URL}/api/analyst-workload/analysts`),
      ]);
      if (baseRes.ok) {
        const data = await baseRes.json();
        const normalized = normalizeMetrics((data.data || {}));
        if (analystsRes.ok) {
          const analystsData = await analystsRes.json().catch(() => ({}));
          const list = Array.isArray(analystsData?.analysts) ? analystsData.analysts : [];
          if (list.length > 0) {
            const top = [...list].sort((a, b) => (b?.resolved_alerts || 0) - (a?.resolved_alerts || 0))[0];
            const topResolved = Number(top?.resolved_alerts || 0);
            normalized.analystPerformance = {
              totalAnalysts: list.length,
              activeAnalysts: list.filter((a) => ['available', 'busy', 'online'].includes((a?.status || '').toLowerCase())).length,
              avgAlertsPerAnalyst: (normalized.visible_alerts / list.length).toFixed(1),
              topPerformer: topResolved > 0 ? (top?.name || 'N/A') : 'N/A',
            };
          }
        }
        setMetrics(normalized);
        setStaleData(false);
      } else {
        console.error('Error fetching triage metrics: API returned non-OK status');
        setStaleData(true);
      }
      if (perfRes.ok) {
        const p = await perfRes.json();
        if (p?.data) setPerformance(p.data);
      }
    } catch (error) {
      console.error('Error fetching triage metrics:', error);
      setStaleData(true);
    } finally {
      setLoading(false);
    }
  };

  const generateRagSummaries = async () => {
    setLoadingRag(true);
    try {
      await fetchMetrics(true);
    } finally {
      setLoadingRag(false);
    }
  };

  const generateMockMetrics = () => {
    return {
      mttr: {
        current: 12.3,
        previous: 15.7,
        trend: 'down',
        unit: 'minutes'
      },
      falsePositiveRate: {
        current: 4.2,
        previous: 6.1,
        trend: 'down',
        unit: '%'
      },
      escalationRate: {
        current: 8.5,
        previous: 7.2,
        trend: 'up',
        unit: '%'
      },
      slaCompliance: {
        current: 94.2,
        previous: 91.8,
        trend: 'up',
        unit: '%'
      },
      alertVolume: {
        total: 1247,
        processed: 1089,
        pending: 158,
        trend: 'up'
      },
      analystPerformance: {
        totalAnalysts: 3,
        activeAnalysts: 3,
        avgAlertsPerAnalyst: 15.6,
        topPerformer: 'Nanda kumar'
      },
      severityDistribution: {
        critical: 23,
        high: 156,
        medium: 487,
        low: 581
      },
      responseTimeDistribution: {
        under5min: 45,
        under15min: 32,
        under30min: 18,
        over30min: 5
      }
    };
  };

  const getTrendIcon = (trend) => {
    if (trend === 'up') return <TrendingUp size={16} className="text-green-600" />;
    if (trend === 'down') return <TrendingUp size={16} className="text-red-600 rotate-180" />;
    return <div className="w-4 h-4" />;
  };

  const getTrendColor = (trend, isGoodWhenUp = true) => {
    if (trend === 'up') return isGoodWhenUp ? 'text-green-600' : 'text-red-600';
    if (trend === 'down') return isGoodWhenUp ? 'text-red-600' : 'text-green-600';
    return 'text-gray-600';
  };

  const MetricCard = ({ title, icon, value, unit, previousValue, trend, isGoodWhenUp = true, description }) => (
    <Card className="p-4">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
            {icon}
          </div>
          <h4 className="font-medium text-gray-900 dark:text-white">{title}</h4>
        </div>
        {getTrendIcon(trend)}
      </div>
      
      <div className="mb-2">
        <div className="text-2xl font-bold text-gray-900 dark:text-white">
          {value}{unit}
        </div>
        {previousValue && (
          <div className={`text-sm ${getTrendColor(trend, isGoodWhenUp)}`}>
            {trend === 'up' ? '↑' : '↓'} {Math.abs(value - previousValue).toFixed(1)}{unit} from previous period
          </div>
        )}
      </div>
      
      {description && (
        <p className="text-sm text-gray-600 dark:text-gray-400">{description}</p>
      )}
    </Card>
  );

  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map(i => (
          <Card key={i} className="p-4 animate-pulse">
            <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded mb-2"></div>
            <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded mb-2"></div>
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded"></div>
          </Card>
        ))}
      </div>
    );
  }

  if (!metrics) return null;

  const severityChart = performance?.severity_chart || [];
  const clusters = Array.isArray(performance?.similarity_clusters) ? performance.similarity_clusters : [];
  const topRules = Array.isArray(metrics?.top_rules) ? metrics.top_rules : [];
  const topHosts = Array.isArray(metrics?.top_hosts) ? metrics.top_hosts : [];
  const topAttackPatterns = Array.isArray(performance?.top_attack_patterns) ? performance.top_attack_patterns : [];
  const activeResponse = performance?.active_response || {};
  const arTopDetails = Array.isArray(activeResponse?.top_details) ? activeResponse.top_details : [];
  const hourlyTrend = Array.isArray(performance?.trend?.hourly) ? performance.trend.hourly : [];
  const maxSeverityCount = Math.max(1, ...severityChart.map((x) => x.count || 0));
  const maxPatternCount = Math.max(1, ...topAttackPatterns.map((x) => x.count || 0));
  const maxTrend = Math.max(1, ...hourlyTrend.map((x) => Math.max(Number(x.raw || 0), Number(x.suppressed || 0), Number(x.contained || 0))));

  return (
    <div className="space-y-6">
      {staleData && (
        <Card className="p-3 border-amber-300 dark:border-amber-700">
          <p className="text-xs text-amber-700 dark:text-amber-300">
            Backend reconnecting. Showing last available metrics snapshot.
          </p>
        </Card>
      )}
      {/* Key Performance Metrics */}
      <div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <BarChart3 size={20} />
          Triage Performance Metrics
        </h3>
        <p className="text-xs text-gray-500 dark:text-gray-400 mb-3">
          Sample cap: {metrics.sample_cap || performance?.sample_cap || 'N/A'} • Time range: {timeRange} • Last updated: {metrics.last_updated || performance?.last_updated || 'N/A'}
        </p>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricCard
            title="Visible Alerts"
            icon={<AlertTriangle className="w-5 h-5 text-blue-600 dark:text-blue-400" />}
            value={metrics.visible_alerts}
            unit=""
            description="Alerts currently shown to analysts"
          />
          
          <MetricCard
            title="Suppressed Alerts"
            icon={<BarChart3 className="w-5 h-5 text-green-600 dark:text-green-400" />}
            value={metrics.suppressed_alerts}
            unit=""
            description="Alerts hidden by FP/noise/containment rules"
          />
          
          <MetricCard
            title="Noise Percentage"
            icon={<XCircle className="w-5 h-5 text-orange-600 dark:text-orange-400" />}
            value={metrics.noise_percentage}
            unit="%"
            description="High-frequency noise alerts"
          />
          
          <MetricCard
            title="Active Agents"
            icon={<Users className="w-5 h-5 text-purple-600 dark:text-purple-400" />}
            value={metrics.active_agents}
            unit=""
            description="Agents reporting alerts"
          />
        </div>
      </div>

      {/* Active response effectiveness KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="p-4">
          <h4
            className="text-sm text-gray-600 dark:text-gray-400"
            title="Blocked active-response events divided by total active-response events in selected time range."
          >
            Containment Rate
          </h4>
          <div className="text-2xl font-bold text-emerald-600">{Number(activeResponse.containment_rate_pct || 0).toFixed(1)}%</div>
        </Card>
        <Card className="p-4">
          <h4
            className="text-sm text-gray-600 dark:text-gray-400"
            title="Average time from first seen source IP alert to first blocked active-response event."
          >
            Mean Block Latency
          </h4>
          <div className="text-2xl font-bold text-blue-600">{Number(activeResponse.avg_block_latency_seconds || 0).toFixed(1)}s</div>
        </Card>
        <Card className="p-4">
          <h4
            className="text-sm text-gray-600 dark:text-gray-400"
            title="Count of alerts from source IPs that appeared after their first blocked active-response event."
          >
            Re-fire After Block
          </h4>
          <div className="text-2xl font-bold text-orange-600">{activeResponse.refire_after_block_count || 0}</div>
        </Card>
      </div>

      {/* Hourly trend */}
      <Card className="p-4">
        <h4 className="font-medium text-gray-900 dark:text-white mb-4">
          Trend (Raw vs Suppressed vs Contained)
        </h4>
        <div className="space-y-2 max-h-72 overflow-y-auto">
          {hourlyTrend.length === 0 ? (
            <p className="text-sm text-gray-500 dark:text-gray-400">No trend data available.</p>
          ) : (
            hourlyTrend.slice(-24).map((row) => (
              <div key={row.bucket} className="space-y-1">
                <div className="text-xs text-gray-500 dark:text-gray-400">{row.bucket}</div>
                <div className="grid grid-cols-3 gap-2">
                  <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded">
                    <div className="h-2 bg-blue-500 rounded" style={{ width: `${(Number(row.raw || 0) / maxTrend) * 100}%` }} />
                  </div>
                  <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded">
                    <div className="h-2 bg-orange-500 rounded" style={{ width: `${(Number(row.suppressed || 0) / maxTrend) * 100}%` }} />
                  </div>
                  <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded">
                    <div className="h-2 bg-emerald-500 rounded" style={{ width: `${(Number(row.contained || 0) / maxTrend) * 100}%` }} />
                  </div>
                </div>
                <div className="text-[11px] text-gray-500 dark:text-gray-400">
                  raw {row.raw || 0} • suppressed {row.suppressed || 0} • contained {row.contained || 0}
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Alert Volume & Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Alert Volume */}
        <Card className="p-4">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            Alert Volume
          </h4>
          
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600 dark:text-gray-400">Visible</span>
              <span className="font-bold text-gray-900 dark:text-white">{metrics.visible_alerts}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600 dark:text-gray-400">Raw</span>
              <div className="flex items-center gap-2">
                <span className="font-bold text-gray-900 dark:text-white">{metrics.raw_alerts}</span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600 dark:text-gray-400">Suppressed</span>
              <div className="flex items-center gap-2">
                <span className="font-bold text-orange-600">{metrics.suppressed_alerts}</span>
                <Badge className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200">
                  {metrics.reduction_pct.toFixed(1)}%
                </Badge>
              </div>
            </div>
            <div className="text-xs text-gray-500 dark:text-gray-400 pt-1">
              Reduction percentage reflects alerts hidden by noise/FP/auto-contained policies.
            </div>
          </div>
        </Card>

        {/* Severity Distribution */}
        <Card className="p-4">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4">Severity Distribution</h4>
          
          <div className="space-y-3">
            {Object.entries(metrics.severityDistribution).map(([severity, count]) => {
              const total = Object.values(metrics.severityDistribution).reduce((sum, c) => sum + c, 0);
              const percentage = total > 0 ? ((count / total) * 100).toFixed(1) : '0.0';
              
              const colors = {
                critical: 'bg-red-500',
                high: 'bg-orange-500',
                medium: 'bg-yellow-500',
                low: 'bg-green-500'
              };
              
              return (
                <div key={severity} className="flex items-center gap-3">
                  <div className="flex items-center gap-2 w-20">
                    <div className={`w-3 h-3 rounded-full ${colors[severity]}`}></div>
                    <span className="text-sm capitalize text-gray-600 dark:text-gray-400">{severity}</span>
                  </div>
                  <div className="flex-1 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                    <div 
                      className={`h-2 rounded-full ${colors[severity]}`}
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                  <div className="text-sm font-medium text-gray-900 dark:text-white w-12 text-right">
                    {count}
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      {/* Active Response (auto-contained reference) */}
      <Card className="p-4">
        <h4 className="font-medium text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Target className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
          Active Response Reference
        </h4>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{activeResponse.total_events || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">AR Events</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-red-600">{activeResponse.blocked_count || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Blocked</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-emerald-600">{activeResponse.unblocked_count || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Unblocked</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">{activeResponse.current_blocked_ips || 0}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Currently Blocked IPs</div>
          </div>
        </div>
        <div className="space-y-2 max-h-72 overflow-y-auto">
          {arTopDetails.length === 0 ? (
            <p className="text-sm text-gray-500 dark:text-gray-400">No active response events found in selected time range.</p>
          ) : (
            arTopDetails.map((row) => (
              <div key={row.source_ip} className="border border-gray-200 dark:border-gray-700 rounded-md p-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-sm text-gray-900 dark:text-white">{row.source_ip}</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    row.last_action === 'blocked'
                      ? 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-200'
                      : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-200'
                  }`}>
                    {row.last_action || 'unknown'}
                  </span>
                </div>
                <div className="mt-1 text-xs text-gray-600 dark:text-gray-400">
                  blocked: {row.blocked || 0} • unblocked: {row.unblocked || 0} • hosts: {row.host_count || 0} • dests: {row.destination_count || 0}
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Response Time Distribution */}
      <Card className="p-4">
        <h4 className="font-medium text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Clock className="w-5 h-5 text-purple-600 dark:text-purple-400" />
          Response Time Distribution
        </h4>
        <div className="text-sm text-gray-500 dark:text-gray-400">
          Not configured yet for this deployment (requires assignment and first-response timestamps).
        </div>
      </Card>

      {/* Analyst Performance Summary */}
      <Card className="p-4">
        <h4 className="font-medium text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Users className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
          Team Performance Summary
        </h4>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{metrics.analystPerformance.activeAnalysts}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Active Analysts</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{metrics.analystPerformance.totalAnalysts}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Total Team</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">{metrics.analystPerformance.avgAlertsPerAnalyst}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Avg Visible Alerts/Analyst</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-bold text-indigo-600 dark:text-indigo-400">{metrics.analystPerformance.topPerformer}</div>
            <div className="text-sm text-gray-600 dark:text-gray-400">Top Performer (resolved)</div>
          </div>
        </div>
      </Card>

      {/* Top Rules and Hosts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Rules */}
        <Card className="p-4">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4">Top Alert Rules</h4>
          
          <div className="space-y-2">
            {topRules.slice(0, 5).map((rule, index) => (
              <div key={index} className="flex items-center justify-between">
                <span className="text-sm text-gray-600 dark:text-gray-400 truncate flex-1 mr-2">{rule.rule}</span>
                <Badge className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 text-xs">
                  {rule.count}
                </Badge>
              </div>
            ))}
          </div>
        </Card>

        {/* Top Hosts */}
        <Card className="p-4">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4">Top Affected Hosts</h4>
          
          <div className="space-y-2">
            {topHosts.slice(0, 5).map((host, index) => (
              <div key={index} className="flex items-center justify-between">
                <span className="text-sm text-gray-600 dark:text-gray-400 truncate flex-1 mr-2">{host.host}</span>
                <Badge className="bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200 text-xs">
                  {host.count}
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* RAG-Assisted Similarity & Severity Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-4">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4">
            Severity Split (for charting)
          </h4>
          <div className="space-y-2">
            {severityChart.map((row) => (
              <div key={row.severity} className="flex items-center gap-3">
                <div className="w-20 text-xs text-gray-600 dark:text-gray-400">{row.severity}</div>
                <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full">
                  <div
                    className="h-2 rounded-full bg-purple-500"
                    style={{ width: `${((row.count || 0) / maxSeverityCount) * 100}%` }}
                  />
                </div>
                <div className="w-10 text-right text-xs font-medium text-gray-900 dark:text-white">{row.count || 0}</div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-4">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4">
            Recurring Attack Patterns
          </h4>
          <div className="space-y-2">
            {topAttackPatterns.slice(0, 8).map((p, idx) => (
              <div key={`${p.label}-${idx}`} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-gray-700 dark:text-gray-300 truncate mr-2">{p.label}</span>
                  <span className="text-gray-900 dark:text-white font-medium">{p.count}</span>
                </div>
                <div className="h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full">
                  <div
                    className="h-1.5 rounded-full bg-blue-500"
                    style={{ width: `${((p.count || 0) / maxPatternCount) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card className="p-4">
        <div className="flex items-center justify-between mb-4">
          <h4 className="font-medium text-gray-900 dark:text-white">
            Similar Alert Clusters (RAG-assisted)
          </h4>
          <button
            className="case-toolbar-btn-primary"
            onClick={generateRagSummaries}
            disabled={loadingRag}
          >
            {loadingRag ? 'Generating AI summaries...' : 'Generate AI summaries'}
          </button>
        </div>
        {clusters.length === 0 ? (
          <p className="text-sm text-gray-500 dark:text-gray-400">No significant cross-host clusters in this time range.</p>
        ) : (
          <div className="space-y-3">
            {clusters.slice(0, 8).map((c, idx) => (
              <div key={`${c.source_ip}-${idx}`} className="border border-gray-200 dark:border-gray-700 rounded p-3">
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-gray-900 dark:text-white truncate">
                      {c.rule_name} ({c.rule_id || 'n/a'})
                    </p>
                    <p className="text-xs text-gray-600 dark:text-gray-400">
                      Source IP: {c.source_ip} | Hosts: {c.host_count} | Alerts: {c.alert_count}
                    </p>
                  </div>
                  <Badge>{c.primary_severity}</Badge>
                </div>
                {c.rag_summary && (
                  <p className="mt-2 text-xs text-gray-700 dark:text-gray-300">{c.rag_summary}</p>
                )}
                <div className="mt-2 flex items-center gap-2">
                  <button
                    className="case-toolbar-btn"
                    onClick={() => window.open(`/alerts?sourceIp=${encodeURIComponent(c.source_ip)}`, '_blank')}
                  >
                    Open similar alerts
                  </button>
                  <button
                    className="case-toolbar-btn-primary"
                    onClick={() => window.open(`/incidents?search=${encodeURIComponent(c.source_ip)}`, '_blank')}
                  >
                    Check related incidents
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

export default TriageMetrics;
