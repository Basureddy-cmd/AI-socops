import { useEffect, useMemo, useState } from 'react';
import Card from './Card';
import { API_BASE_URL } from '../config/api';
import { ComposableMap, Geographies, Geography, Marker, Line, Sphere, Graticule } from 'react-simple-maps';

const GEO_URL = 'https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json';

function severityColor(sev) {
  if (sev === 'Critical') return '#ef4444';
  if (sev === 'High') return '#f59e0b';
  if (sev === 'Medium') return '#eab308';
  return '#22c55e';
}

function severityGlow(sev) {
  if (sev === 'Critical') return 'drop-shadow(0 0 8px rgba(239,68,68,.9))';
  if (sev === 'High') return 'drop-shadow(0 0 8px rgba(245,158,11,.9))';
  if (sev === 'Medium') return 'drop-shadow(0 0 8px rgba(234,179,8,.8))';
  return 'drop-shadow(0 0 7px rgba(34,197,94,.8))';
}

export default function ThreatMap({ timeRange = '24h', filters = {} }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [stale, setStale] = useState(false);

  useEffect(() => {
    const buildScopedQuery = () => {
      const params = new URLSearchParams({ timeRange: timeRange || '1h' });
      Object.entries(filters || {}).forEach(([key, value]) => {
        if (value !== undefined && value !== null && String(value).trim() !== '') {
          params.set(key, String(value));
        }
      });
      return params.toString();
    };

    const run = async () => {
      if (!data) setLoading(true);
      try {
        const res = await fetch(`${API_BASE_URL}/api/analytics/threat-map?${buildScopedQuery()}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const payload = await res.json();
        setData(payload.data || null);
        setStale(false);
      } catch (_) {
        setStale(true);
      } finally {
        setLoading(false);
      }
    };
    run();
    const id = window.setInterval(run, 45000);
    return () => window.clearInterval(id);
  }, [timeRange, JSON.stringify(filters)]);

  const points = useMemo(() => {
    const origins = data?.origins || [];
    return origins.filter((o) => typeof o.lon === 'number' && typeof o.lat === 'number');
  }, [data]);

  const flows = useMemo(() => {
    const items = data?.flows || [];
    return items.filter((f) =>
      typeof f.src_lon === 'number' &&
      typeof f.src_lat === 'number' &&
      typeof f.dst_lon === 'number' &&
      typeof f.dst_lat === 'number'
    );
  }, [data]);

  if (loading && !data) {
    return <Card><div className="p-4 text-sm text-gray-500">Loading threat map...</div></Card>;
  }

  return (
    <div className="space-y-4">
      {stale && (
        <Card>
          <div className="p-3 text-xs text-amber-700 dark:text-amber-300">
            Threat map backend data unavailable. Showing last available snapshot.
          </div>
        </Card>
      )}
      <Card>
        <div className="p-3">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-sm font-semibold text-gray-900 dark:text-white">ThreatMap - Global Attack Origins</h3>
            <span className="text-xs text-gray-500 dark:text-gray-400">{`Last ${timeRange || '1h'} • Alerts: ${data?.total_alerts ?? 0}`}</span>
          </div>
          <style>{`
            .flow-live {
              stroke-dasharray: 8 8;
              animation: flowDash 1.8s linear infinite;
            }
            @keyframes flowDash {
              from { stroke-dashoffset: 0; }
              to { stroke-dashoffset: -32; }
            }
          `}</style>
          <div className="rounded border border-gray-200 dark:border-gray-700 overflow-hidden bg-[#090f1c]">
            <ComposableMap
              projectionConfig={{ scale: 150 }}
              width={1000}
              height={460}
              style={{ width: '100%', height: 'auto', background: 'radial-gradient(circle at center, #111b32 0%, #090f1c 70%)' }}
            >
              <Sphere stroke="#1f2a44" strokeWidth={0.8} fill="#090f1c" />
              <Graticule stroke="#1a2740" strokeWidth={0.45} />
              <Geographies geography={GEO_URL}>
                {({ geographies }) =>
                  geographies.map((geo) => (
                    <Geography
                      key={geo.rsmKey}
                      geography={geo}
                      fill="#d7dbe2"
                      fillOpacity={0.35}
                      stroke="#202f4c"
                      strokeWidth={0.45}
                    />
                  ))
                }
              </Geographies>

              {flows.slice(0, 120).map((f, i) => (
                <g key={`flow-${i}`}>
                  <Line
                    from={[f.src_lon, f.src_lat]}
                    to={[f.dst_lon, f.dst_lat]}
                    stroke={severityColor(f.severity)}
                    strokeWidth={Math.min(2.6, 0.8 + Math.log2((f.count || 1) + 1) * 0.45)}
                    strokeLinecap="round"
                    style={{ filter: 'drop-shadow(0 0 4px rgba(245,158,11,0.55))', opacity: 0.28 }}
                  />
                  <Line
                    from={[f.src_lon, f.src_lat]}
                    to={[f.dst_lon, f.dst_lat]}
                    stroke={severityColor(f.severity)}
                    strokeWidth={Math.min(1.8, 0.6 + Math.log2((f.count || 1) + 1) * 0.32)}
                    strokeLinecap="round"
                    className="flow-live"
                    style={{ filter: 'drop-shadow(0 0 5px rgba(245,158,11,0.75))', opacity: 0.95 }}
                  />
                </g>
              ))}

              {points.slice(0, 120).map((p, i) => (
                <Marker key={`pt-${i}`} coordinates={[p.lon, p.lat]}>
                  <circle
                    r={Math.min(6, 1.8 + Math.log2((p.count || 1) + 1))}
                    fill={severityColor(p.severity)}
                    fillOpacity={0.95}
                    style={{ filter: severityGlow(p.severity) }}
                  />
                </Marker>
              ))}

              {data?.internal_hub && (
                <Marker coordinates={[data.internal_hub.lon, data.internal_hub.lat]}>
                  <circle r={7} fill="#38bdf8" style={{ filter: 'drop-shadow(0 0 6px rgba(56,189,248,.9))' }} />
                  <text y={-12} textAnchor="middle" fill="#e2e8f0" fontSize={11}>
                    {data.internal_hub.label}
                  </text>
                </Marker>
              )}
            </ComposableMap>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <div className="p-3">
            <h4 className="text-sm font-semibold text-gray-900 dark:text-white mb-2">Top Attack Origins</h4>
            <div className="space-y-2">
              {(data?.origins || []).slice(0, 10).map((o, i) => (
                <div key={`${o.src_ip}-${i}`} className="text-xs flex items-center justify-between border-b border-gray-100 dark:border-gray-800 pb-1">
                  <span className="text-gray-800 dark:text-gray-200">{o.src_ip} - {o.city}, {o.country}</span>
                  <span className="text-gray-500">{o.count}</span>
                </div>
              ))}
            </div>
          </div>
        </Card>
        <Card>
          <div className="p-3">
            <h4 className="text-sm font-semibold text-gray-900 dark:text-white mb-2">Top Attack Flows</h4>
            <div className="space-y-2">
              {(data?.flows || []).slice(0, 10).map((f, i) => (
                <div key={`${f.src_ip}-${f.dst_label}-${i}`} className="text-xs flex items-center justify-between border-b border-gray-100 dark:border-gray-800 pb-1">
                  <span className="text-gray-800 dark:text-gray-200">{`${f.src_ip} -> ${f.dst_label}`}</span>
                  <span className="text-gray-500">{f.count}</span>
                </div>
              ))}
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
