import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Cpu, Lock, ShieldCheck, Sparkles, Users, Zap } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';

const AI_PROVIDERS = [
  {
    key: 'local_heuristic',
    name: 'Free Local Agent',
    badge: '₹0 / Free',
    desc: 'Zero API cost, runs 100% on your server, instant fallback.',
    defaultModel: 'worxpertise-local-agent-v1',
    presets: ['worxpertise-local-agent-v1'],
    needsKey: false,
    needsEndpoint: false,
    endpointPlaceholder: '',
  },
  {
    key: 'openai',
    name: 'OpenAI API',
    badge: 'Cloud LLM',
    desc: 'High-quality replies & writing style matching.',
    defaultModel: 'gpt-4o-mini',
    presets: ['gpt-4o-mini', 'gpt-4o', 'gpt-4.1-mini'],
    needsKey: true,
    needsEndpoint: false,
    endpointPlaceholder: 'Optional override (default: https://api.openai.com/v1/chat/completions)',
  },
  {
    key: 'azure_openai',
    name: 'Azure OpenAI',
    badge: 'Enterprise',
    desc: 'Microsoft-hosted private models for M365 compliance.',
    defaultModel: 'gpt-4o-mini',
    presets: ['gpt-4o-mini', 'gpt-4o'],
    needsKey: true,
    needsEndpoint: true,
    endpointPlaceholder: 'https://<resource>.openai.azure.com/openai/deployments/<deployment>/chat/completions?api-version=2024-08-01-preview',
  },
  {
    key: 'anthropic',
    name: 'Anthropic Claude',
    badge: 'Cloud LLM',
    desc: 'Nuanced, diplomatic executive email drafting.',
    defaultModel: 'claude-3-5-sonnet-latest',
    presets: ['claude-3-5-sonnet-latest', 'claude-3-5-haiku-latest'],
    needsKey: true,
    needsEndpoint: false,
    endpointPlaceholder: 'Managed automatically (api.anthropic.com)',
  },
  {
    key: 'ollama',
    name: 'Ollama / Self-Hosted',
    badge: 'Private / Free',
    desc: 'Open-weights LLM hosted on your own LAN/server.',
    defaultModel: 'llama3.2',
    presets: ['llama3.2', 'mistral', 'qwen2.5:7b'],
    needsKey: false,
    needsEndpoint: true,
    endpointPlaceholder: 'http://127.0.0.1:11434',
  },
] as const;

interface TestAIResult {
  ok: boolean;
  engine: string;
  latency_ms: number;
  sample_reply?: string;
  error?: string;
}

interface TeamDash {
  privacy_guarantee: string;
  totals: { total_emails: number; escalations: number; open_follow_ups: number; open_commitments: number };
  members: Array<{
    user_name: string;
    department: string;
    role: string;
    total_emails: number;
    escalations: number;
    open_follow_ups: number;
    open_commitments: number;
  }>;
}

interface OrgUser {
  id: string;
  email: string;
  full_name: string;
  job_title: string;
  department: string;
  role: string;
}

interface AuditEntry {
  id: string;
  action: string;
  resource_type: string;
  status: string;
  created_at: string;
  details: Record<string, unknown>;
}

interface GraphInfo {
  active_provider: string;
  entra_configured: boolean;
  scopes: Array<{ scope: string; type: string; purpose: string }>;
  excluded_capabilities: string[];
  adapters: Array<{ provider: string; configured: boolean; status?: string; note?: string }>;
}

export const AdminPage: React.FC = () => {
  const { user } = useAuth();
  const [tab, setTab] = useState<'team' | 'users' | 'ai' | 'graph' | 'audit'>('team');
  const [team, setTeam] = useState<TeamDash | null>(null);
  const [users, setUsers] = useState<OrgUser[]>([]);
  const [audits, setAudits] = useState<AuditEntry[]>([]);
  const [graph, setGraph] = useState<GraphInfo | null>(null);
  const [aiCfg, setAiCfg] = useState({ provider: 'local_heuristic', model_name: 'worxpertise-local-agent-v1', endpoint_url: '', api_key: '', temperature: 0.3, has_api_key: false });
  const [notice, setNotice] = useState('');
  const [aiError, setAiError] = useState('');
  const [testingAi, setTestingAi] = useState(false);
  const [savingAi, setSavingAi] = useState(false);
  const [testResult, setTestResult] = useState<TestAIResult | null>(null);

  useEffect(() => {
    apiFetch<TeamDash>('/admin/team-dashboard').then(setTeam);
    apiFetch<OrgUser[]>('/admin/users').then(setUsers);
    apiFetch<AuditEntry[]>('/admin/audit-logs').then(setAudits);
    apiFetch<GraphInfo>('/admin/graph-permissions').then(setGraph);
    apiFetch<typeof aiCfg>('/admin/ai-config').then((c) => setAiCfg({ ...c, api_key: '' }));
  }, [user?.id]);

  const activeProviderMeta = AI_PROVIDERS.find((p) => p.key === aiCfg.provider) || AI_PROVIDERS[0];

  const selectProvider = (providerKey: string) => {
    const meta = AI_PROVIDERS.find((p) => p.key === providerKey);
    setTestResult(null);
    setAiError('');
    setAiCfg((c) => ({
      ...c,
      provider: providerKey,
      model_name: meta ? meta.defaultModel : c.model_name,
      endpoint_url: providerKey === 'local_heuristic' || providerKey === 'anthropic' ? '' : c.endpoint_url,
    }));
  };

  const saveAI = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingAi(true);
    setAiError('');
    setNotice('');
    try {
      const res = await apiFetch<{ provider: string; model_name: string; has_api_key: boolean }>('/admin/ai-config', {
        method: 'PUT',
        body: JSON.stringify({
          provider: aiCfg.provider,
          model_name: aiCfg.model_name,
          endpoint_url: aiCfg.endpoint_url,
          api_key: aiCfg.api_key || undefined,
          temperature: Number(aiCfg.temperature),
        }),
      });
      setAiCfg((c) => ({ ...c, api_key: '', has_api_key: res.has_api_key }));
      setNotice(
        `Saved active AI engine: ${res.provider} (${res.model_name}). Automatic fallback to Free Local Agent stays enabled.`
      );
    } catch (err) {
      setAiError(err instanceof Error ? err.message : 'Failed to save AI configuration.');
    } finally {
      setSavingAi(false);
    }
  };

  const testAI = async () => {
    setTestingAi(true);
    setAiError('');
    setTestResult(null);
    try {
      const res = await apiFetch<TestAIResult>('/admin/ai-config/test', {
        method: 'POST',
        body: JSON.stringify({
          provider: aiCfg.provider,
          model_name: aiCfg.model_name,
          endpoint_url: aiCfg.endpoint_url,
          api_key: aiCfg.api_key || undefined,
          temperature: Number(aiCfg.temperature),
        }),
      });
      setTestResult(res);
    } catch (err) {
      setAiError(err instanceof Error ? err.message : 'Connection test failed.');
    } finally {
      setTestingAi(false);
    }
  };

  const switchToFreeMode = async () => {
    setSavingAi(true);
    setAiError('');
    setNotice('');
    try {
      await apiFetch('/admin/ai-config', {
        method: 'PUT',
        body: JSON.stringify({
          provider: 'local_heuristic',
          model_name: 'worxpertise-local-agent-v1',
          endpoint_url: '',
          temperature: 0.3,
        }),
      });
      setAiCfg((c) => ({
        ...c,
        provider: 'local_heuristic',
        model_name: 'worxpertise-local-agent-v1',
        endpoint_url: '',
        api_key: '',
      }));
      setTestResult(null);
      setNotice('Switched to Free Local Agent (₹0 external cost). Any saved API key remains safely encrypted if you switch back later.');
    } catch (err) {
      setAiError(err instanceof Error ? err.message : 'Failed to switch mode.');
    } finally {
      setSavingAi(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-6 py-7 space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
          <Users className="h-5 w-5 text-indigo-600" /> User &amp; Access Management
        </h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Aggregate team oversight, RBAC roles, configurable AI models, Microsoft Graph permissions, and immutable audit logs.
        </p>
      </div>

      <div className="inline-flex flex-wrap rounded-xl border border-slate-200 bg-white p-1 text-xs font-medium shadow-sm">
        {([
          ['team', 'Team Dashboard'],
          ['users', 'Users & Roles'],
          ['ai', 'AI Model Config'],
          ['graph', 'Graph & Exchange'],
          ['audit', 'Audit Logs'],
        ] as const).map(([k, lbl]) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            className={`rounded-lg px-3.5 py-1.5 ${tab === k ? 'bg-indigo-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
          >
            {lbl}
          </button>
        ))}
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4" /> {notice}
        </div>
      )}

      {tab === 'team' && team && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3 text-xs text-indigo-900">
            <Lock className="h-4 w-4 shrink-0 text-indigo-600" /> {team.privacy_guarantee}
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
                <tr>
                  <th className="px-5 py-3">Member</th>
                  <th className="px-5 py-3">Department</th>
                  <th className="px-5 py-3">Role</th>
                  <th className="px-5 py-3 text-right">Emails</th>
                  <th className="px-5 py-3 text-right">Escalations</th>
                  <th className="px-5 py-3 text-right">Open Follow-ups</th>
                  <th className="px-5 py-3 text-right">Open Commitments</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {team.members.map((m) => (
                  <tr key={m.user_name} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5 font-semibold text-slate-900">{m.user_name}</td>
                    <td className="px-5 py-3.5 text-slate-600">{m.department}</td>
                    <td className="px-5 py-3.5 capitalize text-slate-600">{m.role}</td>
                    <td className="px-5 py-3.5 text-right font-semibold">{m.total_emails}</td>
                    <td className="px-5 py-3.5 text-right font-semibold text-rose-600">{m.escalations}</td>
                    <td className="px-5 py-3.5 text-right font-semibold text-sky-700">{m.open_follow_ups}</td>
                    <td className="px-5 py-3.5 text-right font-semibold text-emerald-700">{m.open_commitments}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Title</th>
                <th className="px-5 py-3">Department</th>
                <th className="px-5 py-3">RBAC Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3.5 font-semibold text-slate-900">{u.full_name}</td>
                  <td className="px-5 py-3.5 text-slate-600">{u.email}</td>
                  <td className="px-5 py-3.5 text-slate-600">{u.job_title}</td>
                  <td className="px-5 py-3.5 text-slate-600">{u.department}</td>
                  <td className="px-5 py-3.5 capitalize font-medium text-indigo-700">{u.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'ai' && (
        <form onSubmit={saveAI} className="max-w-4xl rounded-2xl border border-[#e6e6e8] bg-white p-6 shadow-wx space-y-5 text-xs">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold text-[#00150e] flex items-center gap-2">
                <Cpu className="h-4 w-4 text-[#e92435]" /> Configurable LLM Provider &amp; Free Fallback
              </h2>
              <p className="text-[11px] text-[#666d6b] mt-0.5">
                Switch anytime between the <strong>Free Local Agent</strong> and paid cloud LLMs. Automatic fallback stays ON so your workflow never breaks.
              </p>
            </div>
            {aiCfg.provider !== 'local_heuristic' && user?.role === 'admin' && (
              <button
                type="button"
                onClick={switchToFreeMode}
                disabled={savingAi}
                className="rounded-full border border-[#d4d6d5] bg-[#f8f8f9] px-3.5 py-1.5 text-[11px] font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435]"
              >
                Switch to Free Local Mode
              </button>
            )}
          </div>

          {/* Visual Provider Cards */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {AI_PROVIDERS.map((p) => {
              const selected = aiCfg.provider === p.key;
              return (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => selectProvider(p.key)}
                  className={`rounded-xl border p-3.5 text-left transition ${
                    selected
                      ? 'border-[#e92435] bg-[#fff2f3]/70 shadow-sm'
                      : 'border-[#e2e2e4] bg-white hover:border-[#b8bcba]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="font-bold text-[#00150e]">{p.name}</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        p.key === 'local_heuristic'
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : 'bg-[#f6edfc] text-[#6b39bd] border border-[#dec5f3]'
                      }`}
                    >
                      {p.badge}
                    </span>
                  </div>
                  <p className="text-[11px] text-[#666d6b] leading-snug">{p.desc}</p>
                </button>
              );
            })}
          </div>

          {/* Model Name + Presets */}
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="font-semibold text-[#4d504d] block">Model Name</label>
              <input
                value={aiCfg.model_name}
                onChange={(e) => setAiCfg({ ...aiCfg, model_name: e.target.value })}
                className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
              />
              <div className="flex flex-wrap gap-1.5 pt-0.5">
                {activeProviderMeta.presets.map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => setAiCfg({ ...aiCfg, model_name: preset })}
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold border ${
                      aiCfg.model_name === preset
                        ? 'border-[#e92435] bg-[#e92435] text-white'
                        : 'border-[#d4d6d5] text-[#5d605f] hover:border-[#e92435]'
                    }`}
                  >
                    {preset}
                  </button>
                ))}
              </div>
            </div>

            <label className="space-y-1.5 block">
              <span className="font-semibold text-[#4d504d]">
                Creativity / Temperature ({Number(aiCfg.temperature).toFixed(1)})
              </span>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={aiCfg.temperature}
                onChange={(e) => setAiCfg({ ...aiCfg, temperature: Number(e.target.value) })}
                className="w-full accent-[#e92435] mt-2"
              />
              <p className="text-[10px] text-[#8d9290]">0.2–0.3 recommended for crisp, reliable enterprise replies.</p>
            </label>
          </div>

          {activeProviderMeta.key !== 'local_heuristic' && (
            <div className="grid sm:grid-cols-2 gap-4">
              {(activeProviderMeta.needsEndpoint || aiCfg.provider === 'openai') && (
                <label className="space-y-1 block sm:col-span-2">
                  <span className="font-semibold text-[#4d504d]">
                    Endpoint URL {activeProviderMeta.needsEndpoint ? '(Required)' : '(Optional)'}
                  </span>
                  <input
                    value={aiCfg.endpoint_url}
                    onChange={(e) => setAiCfg({ ...aiCfg, endpoint_url: e.target.value })}
                    placeholder={activeProviderMeta.endpointPlaceholder}
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
              )}

              {activeProviderMeta.needsKey && (
                <label className="space-y-1 block sm:col-span-2">
                  <span className="font-semibold text-[#4d504d]">
                    API Key (Write-only, encrypted at rest with Fernet — never sent back to browser)
                  </span>
                  <input
                    type="password"
                    value={aiCfg.api_key}
                    onChange={(e) => setAiCfg({ ...aiCfg, api_key: e.target.value })}
                    placeholder={aiCfg.has_api_key ? '•••••••• (Saved — enter only to replace/rotate)' : 'Paste your API key here...'}
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
              )}
            </div>
          )}

          {aiError && (
            <div className="flex items-center gap-2 rounded-xl border border-[#ffc7cd] bg-[#fff2f3] px-3.5 py-2.5 text-[#b4192b]">
              <AlertCircle className="h-4 w-4 shrink-0" /> {aiError}
            </div>
          )}

          {testResult && (
            <div
              className={`rounded-xl border px-4 py-3 space-y-1 ${
                testResult.ok
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                  : 'border-[#ffc7cd] bg-[#fff2f3] text-[#b4192b]'
              }`}
            >
              <p className="font-bold flex items-center gap-1.5">
                {testResult.ok ? <CheckCircle2 className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
                {testResult.ok
                  ? `Connected to ${testResult.engine} in ${testResult.latency_ms} ms`
                  : `Connection failed (${testResult.engine})`}
              </p>
              <p className="text-[11px]">{testResult.ok ? testResult.sample_reply : testResult.error}</p>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#ececee]">
            <div className="inline-flex items-center gap-1.5 text-[11px] text-[#666d6b]">
              <Sparkles className="h-3.5 w-3.5 text-[#9744cc]" />
              Automatic Free Local fallback protects uptime if an API key fails or expires.
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={user?.role !== 'admin' || testingAi}
                onClick={testAI}
                className="inline-flex items-center gap-1.5 rounded-full border border-[#9744cc]/50 bg-[#f6edfc] px-4 py-2 font-semibold text-[#6b39bd] hover:bg-[#9744cc] hover:text-white transition disabled:opacity-50"
              >
                <Zap className="h-3.5 w-3.5" />
                {testingAi ? 'Testing...' : 'Test Connection'}
              </button>
              <button
                disabled={user?.role !== 'admin' || savingAi}
                type="submit"
                className="rounded-full bg-[#e92435] px-5 py-2 font-semibold text-white hover:bg-[#dd1f36] disabled:opacity-50 shadow-sm"
              >
                {user?.role !== 'admin' ? 'Admin Role Required' : savingAi ? 'Saving...' : 'Save AI Configuration'}
              </button>
            </div>
          </div>
        </form>
      )}

      {tab === 'graph' && graph && (
        <div className="space-y-5">
          <div className="grid md:grid-cols-3 gap-4">
            {graph.adapters.map((a) => (
              <div key={a.provider} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm space-y-1 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold uppercase text-slate-900">{a.provider}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${a.provider === graph.active_provider ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>
                    {a.provider === graph.active_provider ? 'Active' : a.status || 'Standby'}
                  </span>
                </div>
                <p className="text-[11px] text-slate-500">{a.note || `Entra configured: ${a.configured ? 'Yes' : 'Pending'}`}</p>
              </div>
            ))}
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
            <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-600" /> Least-Privilege Microsoft Graph Scopes
            </h3>
            <div className="divide-y divide-slate-100 text-xs">
              {graph.scopes.map((s) => (
                <div key={s.scope} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <span className="font-mono font-semibold text-indigo-700">{s.scope}</span>
                  <span className="text-slate-600">{s.purpose}</span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">{s.type}</span>
                </div>
              ))}
            </div>
            <div className="pt-2 border-t border-slate-100 flex flex-wrap gap-2">
              {graph.excluded_capabilities.map((ex) => (
                <span key={ex} className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-[11px] font-medium text-emerald-800">
                  ✓ {ex}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'audit' && (
        <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {audits.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-500 whitespace-nowrap">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">{l.action}</td>
                  <td className="px-4 py-2.5 text-slate-600">{l.resource_type}</td>
                  <td className="px-4 py-2.5 text-emerald-700 font-medium">{l.status}</td>
                  <td className="px-4 py-2.5 text-[11px] text-slate-500 truncate max-w-xs">{JSON.stringify(l.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
