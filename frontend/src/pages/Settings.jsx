import { useEffect, useMemo, useState } from 'react';
import { API_BASE_URL } from '../config/api';
import Card from '../components/Card';
import { ToastStack } from '../components/InlineDialogs';
import { WorkspaceHeader } from '../components/CaseUiPrimitives';

const SETTINGS_KEY = 'soc.settings.v1';

const DEFAULTS = {
  integrations: {
    threatIntelUrl: `${API_BASE_URL}/api/threat-intelligence/{indicator}`,
    siemUrl: '',
    webhookUrl: '',
    apiKey: '',
  },
  notifications: {
    emailEnabled: true,
    slackEnabled: false,
    criticalOnly: true,
    digestHours: 1,
    smtpHost: '',
    smtpPort: 587,
    smtpUser: '',
    smtpPassword: '',
    fromEmail: '',
    testToEmail: '',
    useTls: true,
    useSsl: false,
  },
  analysts: [
    { id: 'analyst1', name: 'Nanda kumar', email: 'nanda.kumar@fidelistech.com', level: 'L1' },
    { id: 'analyst2', name: 'Chetan Naik', email: 'chetan.n@fidelistech.com', level: 'L2' },
    { id: 'analyst3', name: 'Basavara Halli', email: 'basavaraj.h@fidelistech.com', level: 'L3' },
  ],
};

export default function Settings() {
  const [settings, setSettings] = useState(DEFAULTS);
  const [toast, setToast] = useState(null);
  const [loadingAnalysts, setLoadingAnalysts] = useState(false);
  const [newAnalyst, setNewAnalyst] = useState({ id: '', name: '', email: '' });
  const [testing, setTesting] = useState({ threatIntel: false, siem: false, webhook: false, email: false });
  const [integrationStatus, setIntegrationStatus] = useState(null);
  const [integrationChecks, setIntegrationChecks] = useState({});
  const [slaPolicy, setSlaPolicy] = useState({});
  const [rag, setRag] = useState({ checking: false, asking: false, stats: null, query: '', answer: '', sources: [] });
  const [ragModels, setRagModels] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    window.setTimeout(() => setToast(null), 3000);
  };

  useEffect(() => {
    try {
      const raw = localStorage.getItem(SETTINGS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        setSettings((prev) => ({
          ...prev,
          ...parsed,
          integrations: { ...prev.integrations, ...(parsed.integrations || {}) },
          notifications: { ...prev.notifications, ...(parsed.notifications || {}) },
          analysts: Array.isArray(parsed.analysts) ? parsed.analysts : prev.analysts,
        }));
      }
    } catch (_) {
      // ignore bad local storage values
    }
  }, []);

  useEffect(() => {
    const loadBackendSettings = async () => {
      try {
        const [intRes, slaRes, ragRes] = await Promise.all([
          fetch(`${API_BASE_URL}/api/settings/integrations`),
          fetch(`${API_BASE_URL}/api/settings/sla-policy`),
          fetch(`${API_BASE_URL}/api/rag/models`),
        ]);
        const intData = await intRes.json();
        const slaData = await slaRes.json();
        const ragData = await ragRes.json().catch(() => ({}));
        if (intRes.ok && intData.success) setIntegrationStatus(intData.integrations);
        if (slaRes.ok && slaData.success) setSlaPolicy(slaData.sla_policy || {});
        if (ragRes.ok && ragData.success) setRagModels(ragData.data || null);
      } catch (_) {
        // Non-blocking for settings UI
      }
    };
    loadBackendSettings();
  }, []);

  useEffect(() => {
    if (window.location.hash === '#rag') {
      window.setTimeout(() => {
        document.getElementById('rag-settings')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 50);
    }
  }, []);

  const mergedAnalysts = useMemo(() => {
    const map = new Map();
    (settings.analysts || []).forEach((a) => {
      if (!a?.id) return;
      map.set(a.id, a);
    });
    return Array.from(map.values());
  }, [settings.analysts]);

  const persist = (next) => {
    setSettings(next);
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(next));
  };

  const saveSettings = () => {
    persist(settings);
    showToast('Settings saved');
  };

  const resetSettings = () => {
    persist(DEFAULTS);
    setIntegrationChecks({});
    showToast('Settings reset to defaults');
  };

  const updateIntegration = (key, value) => {
    const next = {
      ...settings,
      integrations: { ...settings.integrations, [key]: value },
    };
    persist(next);
  };

  const updateNotifications = (key, value) => {
    const next = {
      ...settings,
      notifications: { ...settings.notifications, [key]: value },
    };
    persist(next);
  };

  const addAnalyst = () => {
    if (!newAnalyst.id.trim()) return showToast('Analyst ID is required', 'error');
    const exists = mergedAnalysts.some((a) => a.id === newAnalyst.id.trim());
    if (exists) return showToast('Analyst ID already exists', 'error');
    const next = {
      ...settings,
      analysts: [...mergedAnalysts, { id: newAnalyst.id.trim(), name: newAnalyst.name.trim(), email: newAnalyst.email.trim() }],
    };
    persist(next);
    setNewAnalyst({ id: '', name: '', email: '' });
    showToast('Analyst added');
  };

  const removeAnalyst = (id) => {
    const next = { ...settings, analysts: mergedAnalysts.filter((a) => a.id !== id) };
    persist(next);
    showToast('Analyst removed');
  };

  const importFromWorkload = async () => {
    setLoadingAnalysts(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/analyst-workload/analysts`);
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data?.error || 'Failed');
      const imported = (data.analysts || []).map((a) => ({
        id: a.id || a.name || 'analyst',
        name: a.name || a.id || 'Analyst',
        email: a.email || '',
        level: a.level || '',
      }));
      const next = { ...settings, analysts: imported };
      persist(next);
      showToast('Imported analysts from workload');
    } catch (e) {
      showToast('Could not import analysts', 'error');
    } finally {
      setLoadingAnalysts(false);
    }
  };

  const testThreatIntel = async () => {
    setTesting((prev) => ({ ...prev, threatIntel: true }));
    try {
      const res = await fetch(`${API_BASE_URL}/api/threat-intelligence/8.8.8.8`);
      const data = await res.json();
      if (!res.ok) throw new Error('unreachable');
      setIntegrationChecks((prev) => ({
        ...prev,
        threatIntel: {
          ok: true,
          message: data?.data?.note || 'Threat intel endpoint reachable',
        },
      }));
      showToast('Threat Intel integration looks reachable');
    } catch (_) {
      setIntegrationChecks((prev) => ({
        ...prev,
        threatIntel: { ok: false, message: 'Threat intel test failed' },
      }));
      showToast('Threat Intel test failed (check backend/service config)', 'error');
    } finally {
      setTesting((prev) => ({ ...prev, threatIntel: false }));
    }
  };

  const testSiem = async () => {
    if (!settings.integrations.siemUrl?.trim()) {
      showToast('SIEM API URL is required', 'error');
      return;
    }
    setTesting((prev) => ({ ...prev, siem: true }));
    try {
      const res = await fetch(`${API_BASE_URL}/api/settings/integrations/test-siem`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          siem_url: settings.integrations.siemUrl,
          api_key: settings.integrations.apiKey,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data?.error || 'SIEM test failed');
      setIntegrationChecks((prev) => ({ ...prev, siem: { ok: true, message: data.message } }));
      showToast(data.message || 'SIEM integration reachable');
    } catch (e) {
      setIntegrationChecks((prev) => ({ ...prev, siem: { ok: false, message: e.message } }));
      showToast(`SIEM test failed: ${e.message}`, 'error');
    } finally {
      setTesting((prev) => ({ ...prev, siem: false }));
    }
  };

  const testWebhook = async () => {
    if (!settings.integrations.webhookUrl?.trim()) {
      showToast('Webhook URL is required', 'error');
      return;
    }
    setTesting((prev) => ({ ...prev, webhook: true }));
    try {
      const res = await fetch(`${API_BASE_URL}/api/settings/integrations/test-webhook`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ webhook_url: settings.integrations.webhookUrl }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data?.error || 'Webhook test failed');
      setIntegrationChecks((prev) => ({ ...prev, webhook: { ok: true, message: data.message } }));
      showToast(data.message || 'Webhook reachable');
    } catch (e) {
      setIntegrationChecks((prev) => ({ ...prev, webhook: { ok: false, message: e.message } }));
      showToast(`Webhook test failed: ${e.message}`, 'error');
    } finally {
      setTesting((prev) => ({ ...prev, webhook: false }));
    }
  };

  const testEmailNotification = async () => {
    if (!settings.notifications.testToEmail?.trim()) {
      showToast('Test recipient email is required', 'error');
      return;
    }
    if (settings.notifications.useTls && settings.notifications.useSsl) {
      showToast('Choose only one transport: STARTTLS or SSL', 'error');
      return;
    }
    setTesting((prev) => ({ ...prev, email: true }));
    try {
      const payload = {
        smtp_host: settings.notifications.smtpHost,
        smtp_port: settings.notifications.smtpPort,
        smtp_user: settings.notifications.smtpUser,
        smtp_password: settings.notifications.smtpPassword,
        from_email: settings.notifications.fromEmail || settings.notifications.smtpUser,
        to_email: settings.notifications.testToEmail,
        use_tls: settings.notifications.useTls,
        use_ssl: settings.notifications.useSsl,
      };
      const res = await fetch(`${API_BASE_URL}/api/settings/notifications/test-email`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data?.error || 'Failed');
      showToast(data.message || 'Test email sent');
    } catch (e) {
      showToast(`Email test failed: ${e.message}`, 'error');
    } finally {
      setTesting((prev) => ({ ...prev, email: false }));
    }
  };

  const checkRag = async () => {
    setRag((r) => ({ ...r, checking: true }));
    try {
      const [statsRes, modelsRes] = await Promise.all([
        fetch(`${API_BASE_URL}/api/rag/stats`),
        fetch(`${API_BASE_URL}/api/rag/models`),
      ]);
      const statsData = await statsRes.json();
      const modelsData = await modelsRes.json().catch(() => ({}));
      if (!statsRes.ok || !statsData.success) throw new Error(statsData?.error || 'RAG unavailable');
      setRag((r) => ({ ...r, stats: statsData.data || {} }));
      if (modelsRes.ok && modelsData.success) {
        setRagModels(modelsData.data || null);
      }
      showToast('RAG is reachable');
    } catch (e) {
      showToast(`RAG check failed: ${e.message}`, 'error');
    } finally {
      setRag((r) => ({ ...r, checking: false }));
    }
  };

  const askRag = async () => {
    if (!rag.query.trim()) return showToast('Enter a RAG query first', 'error');
    setRag((r) => ({ ...r, asking: true, answer: '', sources: [] }));
    try {
      const res = await fetch(`${API_BASE_URL}/api/rag/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: rag.query, hours: 24 }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data?.error || 'RAG query failed');
      const payload = data.data || {};
      setRag((r) => ({
        ...r,
        answer: payload.answer || 'No answer returned.',
        sources: Array.isArray(payload.sources) ? payload.sources : [],
      }));
    } catch (e) {
      showToast(`RAG ask failed: ${e.message}`, 'error');
    } finally {
      setRag((r) => ({ ...r, asking: false }));
    }
  };

  return (
    <div className="space-y-4">
      <WorkspaceHeader
        title="Platform Settings"
        subtitle="Manage integrations, analysts, and notification behavior."
        right={(
          <>
            <button className="case-toolbar-btn" onClick={resetSettings}>Reset</button>
            <button className="case-toolbar-btn-primary" onClick={saveSettings}>Save Settings</button>
          </>
        )}
      />

      <Card compact>
        <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-3">Integrations</h3>
        <div className="mb-3 p-2 rounded-sm border border-gray-200 dark:border-gray-700 text-xs">
          <p className="text-gray-700 dark:text-gray-300 font-semibold mb-1">Threat Intel Providers</p>
          <p className="text-gray-500 dark:text-gray-400 mb-2">
            API keys are managed server-side via environment variables. Update keys in <span className="font-mono">.env</span> and restart backend.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
            {['abuseipdb', 'virustotal', 'otx'].map((k) => {
              const p = integrationStatus?.threat_intel?.providers?.[k];
              const configured = Boolean(p?.configured);
              return (
                <div key={k} className="flex items-center justify-between border border-gray-200 dark:border-gray-700 rounded-sm px-2 py-1">
                  <span className="text-gray-800 dark:text-gray-200">{p?.label || k}</span>
                  <span className={configured ? 'text-green-600' : 'text-amber-600'}>
                    {configured ? 'Configured' : 'Missing key'}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
          <input className="case-filter-control" placeholder="Threat Intel URL" value={settings.integrations.threatIntelUrl} onChange={(e) => updateIntegration('threatIntelUrl', e.target.value)} />
          <input className="case-filter-control" placeholder="SIEM API URL" value={settings.integrations.siemUrl} onChange={(e) => updateIntegration('siemUrl', e.target.value)} />
          <input className="case-filter-control" placeholder="Notification Webhook URL" value={settings.integrations.webhookUrl} onChange={(e) => updateIntegration('webhookUrl', e.target.value)} />
          <input className="case-filter-control" placeholder="Integration API Key" type="password" value={settings.integrations.apiKey} onChange={(e) => updateIntegration('apiKey', e.target.value)} />
        </div>
        <div className="mt-3 flex gap-2">
          <button className="case-toolbar-btn-primary" onClick={testThreatIntel} disabled={testing.threatIntel}>
            {testing.threatIntel ? 'Testing...' : 'Test Threat Intel'}
          </button>
          <button className="case-toolbar-btn" onClick={testSiem} disabled={testing.siem}>
            {testing.siem ? 'Testing SIEM...' : 'Test SIEM'}
          </button>
          <button className="case-toolbar-btn" onClick={testWebhook} disabled={testing.webhook}>
            {testing.webhook ? 'Testing Webhook...' : 'Test Webhook'}
          </button>
        </div>
        <div className="mt-2 space-y-1">
          {Object.entries(integrationChecks).map(([k, v]) => (
            <p key={k} className={`text-xs ${v?.ok ? 'text-green-600' : 'text-amber-600'}`}>
              {k}: {v?.message}
            </p>
          ))}
        </div>
      </Card>

      <Card compact>
        <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-3">Analyst Management</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
          <input className="case-filter-control" placeholder="Analyst ID" value={newAnalyst.id} onChange={(e) => setNewAnalyst((p) => ({ ...p, id: e.target.value }))} />
          <input className="case-filter-control" placeholder="Display name" value={newAnalyst.name} onChange={(e) => setNewAnalyst((p) => ({ ...p, name: e.target.value }))} />
          <input className="case-filter-control" placeholder="Email (optional)" value={newAnalyst.email} onChange={(e) => setNewAnalyst((p) => ({ ...p, email: e.target.value }))} />
        </div>
        <div className="mt-3 flex gap-2">
          <button className="case-toolbar-btn-primary" onClick={addAnalyst}>Add Analyst</button>
          <button className="case-toolbar-btn" onClick={importFromWorkload} disabled={loadingAnalysts}>
            {loadingAnalysts ? 'Importing...' : 'Import From Workload'}
          </button>
        </div>
        <div className="mt-3 space-y-2">
          {mergedAnalysts.length === 0 ? (
            <p className="text-xs text-gray-500 dark:text-gray-400">No analysts configured.</p>
          ) : (
            mergedAnalysts.map((a) => (
              <div key={a.id} className="flex items-center justify-between border border-gray-200 dark:border-gray-700 rounded-sm px-2 py-1.5">
                <div>
                  <p className="text-sm text-gray-900 dark:text-white">{a.name || a.id}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">{a.id}{a.email ? ` • ${a.email}` : ''}</p>
                </div>
                <button className="case-toolbar-btn" onClick={() => removeAnalyst(a.id)}>Remove</button>
              </div>
            ))
          )}
        </div>
      </Card>

      <Card compact>
        <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-3">Notifications</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
          <label className="flex items-center gap-2 text-gray-800 dark:text-gray-200">
            <input type="checkbox" checked={settings.notifications.emailEnabled} onChange={(e) => updateNotifications('emailEnabled', e.target.checked)} />
            Email notifications
          </label>
          <label className="flex items-center gap-2 text-gray-800 dark:text-gray-200">
            <input type="checkbox" checked={settings.notifications.slackEnabled} onChange={(e) => updateNotifications('slackEnabled', e.target.checked)} />
            Slack/webhook notifications
          </label>
          <label className="flex items-center gap-2 text-gray-800 dark:text-gray-200">
            <input type="checkbox" checked={settings.notifications.criticalOnly} onChange={(e) => updateNotifications('criticalOnly', e.target.checked)} />
            Critical-only mode
          </label>
          <div className="flex items-center gap-2">
            <span className="text-gray-800 dark:text-gray-200">Digest (hours)</span>
            <input
              className="case-filter-control w-20"
              type="number"
              min="1"
              max="24"
              value={settings.notifications.digestHours}
              onChange={(e) => updateNotifications('digestHours', Number(e.target.value || 1))}
            />
          </div>
        </div>
        <div className="mt-3 grid grid-cols-1 md:grid-cols-3 gap-2">
          <input className="case-filter-control" placeholder="SMTP host" value={settings.notifications.smtpHost} onChange={(e) => updateNotifications('smtpHost', e.target.value)} />
          <input className="case-filter-control" placeholder="SMTP port" type="number" value={settings.notifications.smtpPort} onChange={(e) => updateNotifications('smtpPort', Number(e.target.value || 587))} />
          <input className="case-filter-control" placeholder="SMTP user" value={settings.notifications.smtpUser} onChange={(e) => updateNotifications('smtpUser', e.target.value)} />
          <input className="case-filter-control" placeholder="SMTP password" type="password" value={settings.notifications.smtpPassword} onChange={(e) => updateNotifications('smtpPassword', e.target.value)} />
          <input className="case-filter-control" placeholder="From email" value={settings.notifications.fromEmail} onChange={(e) => updateNotifications('fromEmail', e.target.value)} />
          <input className="case-filter-control" placeholder="Test recipient email" value={settings.notifications.testToEmail} onChange={(e) => updateNotifications('testToEmail', e.target.value)} />
          <label className="flex items-center gap-2 text-gray-800 dark:text-gray-200 text-xs">
            <input
              type="checkbox"
              checked={settings.notifications.useTls}
              onChange={(e) => {
                const checked = e.target.checked;
                updateNotifications('useTls', checked);
                if (checked) updateNotifications('useSsl', false);
              }}
            />
            Use STARTTLS
          </label>
          <label className="flex items-center gap-2 text-gray-800 dark:text-gray-200 text-xs">
            <input
              type="checkbox"
              checked={settings.notifications.useSsl}
              onChange={(e) => {
                const checked = e.target.checked;
                updateNotifications('useSsl', checked);
                if (checked) updateNotifications('useTls', false);
              }}
            />
            Use SSL
          </label>
        </div>
        <div className="mt-3">
          <button className="case-toolbar-btn-primary" onClick={testEmailNotification} disabled={testing.email}>
            {testing.email ? 'Testing Email...' : 'Send Test Email'}
          </button>
        </div>
      </Card>

      <Card compact>
        <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-3">Current SLA Policy</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {Object.entries(slaPolicy).map(([sev, hours]) => (
            <div key={sev} className="border border-gray-200 dark:border-gray-700 rounded-sm px-2 py-1.5">
              <p className="text-xs text-gray-500 dark:text-gray-400">{sev}</p>
              <p className="text-sm font-semibold text-gray-900 dark:text-white">{hours}h</p>
            </div>
          ))}
          {Object.keys(slaPolicy).length === 0 && (
            <p className="text-xs text-gray-500 dark:text-gray-400">SLA policy unavailable</p>
          )}
        </div>
      </Card>

      <Card compact bodyClassName="space-y-4" >
        <div id="rag-settings" className="scroll-mt-6">
          <h3 className="text-base font-semibold text-gray-900 dark:text-white mb-1">AI and RAG Workspace</h3>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            Review local model routing, test health, and ask the SOC assistant directly.
          </p>
        </div>
        {ragModels?.active && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
            <div className="border border-gray-200 dark:border-gray-700 rounded-sm px-3 py-2">
              <p className="text-xs text-gray-500 dark:text-gray-400">Primary RAG model</p>
              <p className="text-sm font-semibold text-gray-900 dark:text-white">{ragModels.active.llm_model || 'Unavailable'}</p>
            </div>
            <div className="border border-gray-200 dark:border-gray-700 rounded-sm px-3 py-2">
              <p className="text-xs text-gray-500 dark:text-gray-400">Investigation model</p>
              <p className="text-sm font-semibold text-gray-900 dark:text-white">{ragModels.active.investigation_model || 'Unavailable'}</p>
            </div>
            <div className="border border-gray-200 dark:border-gray-700 rounded-sm px-3 py-2">
              <p className="text-xs text-gray-500 dark:text-gray-400">Embedding pipeline</p>
              <p className="text-sm font-semibold text-gray-900 dark:text-white">
                {ragModels.active.embedding_model || 'Unavailable'}
              </p>
              <p className="text-[11px] text-gray-500 dark:text-gray-400 mt-0.5">
                Backend: {ragModels.active.embedding_backend || 'unknown'}
              </p>
            </div>
          </div>
        )}
        {Array.isArray(ragModels?.available_models) && ragModels.available_models.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-gray-600 dark:text-gray-300 mb-2">Local model inventory</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {ragModels.available_models.map((model) => (
                <div key={model.name} className="border border-gray-200 dark:border-gray-700 rounded-sm px-3 py-2">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-gray-900 dark:text-white">{model.name}</p>
                      <p className="text-[11px] text-gray-500 dark:text-gray-400">
                        {(model.details?.family || 'unknown family')} | {(model.details?.parameter_size || 'n/a')}
                      </p>
                    </div>
                    <span className="text-[11px] text-gray-500 dark:text-gray-400 whitespace-nowrap">
                      {typeof model.size === 'number' && model.size > 1024 * 1024
                        ? `${(model.size / (1024 * 1024 * 1024)).toFixed(1)} GB`
                        : `${model.size ?? 'n/a'}`}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        <div>
          <h4 className="text-sm font-semibold text-gray-900 dark:text-white mb-2">RAG usage guide</h4>
        <div className="text-sm text-gray-700 dark:text-gray-300 space-y-1 mb-3">
          <p>Use RAG in these places for best results:</p>
          <p>1) Alert triage: ask for similar incidents by source IP/rule.</p>
          <p>2) Incident detail: ask containment and closure recommendations with evidence.</p>
          <p>3) Performance tab: ask recurring attack pattern explanations.</p>
          <p>4) Always verify citations/sources before taking action.</p>
        </div>
        </div>
        <div className="flex gap-2 mb-3">
          <button className="case-toolbar-btn-primary" onClick={checkRag} disabled={rag.checking}>
            {rag.checking ? 'Checking RAG...' : 'Check RAG Health'}
          </button>
          {rag.stats && (
            <span className="text-xs text-green-600 dark:text-green-400 self-center">
              RAG connected
            </span>
          )}
        </div>
        <div className="grid grid-cols-1 gap-2">
          <textarea
            className="case-filter-control h-auto py-2"
            rows={3}
            placeholder="Ask RAG: summarize similar incidents for source IP x.x.x.x in last 24h"
            value={rag.query}
            onChange={(e) => setRag((r) => ({ ...r, query: e.target.value }))}
          />
          <button className="case-toolbar-btn" onClick={askRag} disabled={rag.asking}>
            {rag.asking ? 'Asking RAG...' : 'Ask RAG'}
          </button>
        </div>
        {rag.answer && (
          <div className="mt-3 border border-gray-200 dark:border-gray-700 rounded-sm p-2">
            <p className="text-sm text-gray-900 dark:text-white whitespace-pre-wrap">{rag.answer}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">Sources: {rag.sources.length}</p>
          </div>
        )}
      </Card>

      <ToastStack toast={toast} />
    </div>
  );
}
