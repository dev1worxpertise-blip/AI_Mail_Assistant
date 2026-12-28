import React, { useEffect, useState } from 'react';
import { CheckCircle2, Lock, ShieldCheck, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';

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
  const [aiCfg, setAiCfg] = useState({ provider: 'local_heuristic', model_name: '', endpoint_url: '', api_key: '', temperature: 0.3, has_api_key: false });
  const [notice, setNotice] = useState('');

  useEffect(() => {
    apiFetch<TeamDash>('/admin/team-dashboard').then(setTeam);
    apiFetch<OrgUser[]>('/admin/users').then(setUsers);
    apiFetch<AuditEntry[]>('/admin/audit-logs').then(setAudits);
    apiFetch<GraphInfo>('/admin/graph-permissions').then(setGraph);
    apiFetch<typeof aiCfg>('/admin/ai-config').then((c) => setAiCfg({ ...c, api_key: '' }));
  }, [user?.id]);

  const saveAI = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/admin/ai-config', {
      method: 'PUT',
      body: JSON.stringify({
        provider: aiCfg.provider,
        model_name: aiCfg.model_name,
        endpoint_url: aiCfg.endpoint_url,
        api_key: aiCfg.api_key || undefined,
        temperature: Number(aiCfg.temperature),
      }),
    });
    setNotice('AI provider configuration saved (API key encrypted at rest).');
    setAiCfg((c) => ({ ...c, api_key: '' }));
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
        <form onSubmit={saveAI} className="max-w-2xl rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4 text-xs">
          <h2 className="text-sm font-semibold text-slate-900">Configurable LLM Provider &amp; Model</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            <label className="space-y-1">
              <span className="font-medium text-slate-700">Provider</span>
              <select
                value={aiCfg.provider}
                onChange={(e) => setAiCfg({ ...aiCfg, provider: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              >
                <option value="local_heuristic">Local Heuristic Agent (Zero External Cost)</option>
                <option value="azure_openai">Azure OpenAI Service</option>
                <option value="openai">OpenAI API</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="ollama">Self-Hosted Ollama / vLLM</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-slate-700">Model Name</span>
              <input
                value={aiCfg.model_name}
                onChange={(e) => setAiCfg({ ...aiCfg, model_name: e.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2"
              />
            </label>
          </div>
          <label className="block space-y-1">
            <span className="font-medium text-slate-700">Endpoint URL (Optional / Azure / Ollama)</span>
            <input
              value={aiCfg.endpoint_url}
              onChange={(e) => setAiCfg({ ...aiCfg, endpoint_url: e.target.value })}
              placeholder="https://your-resource.openai.azure.com/..."
              className="w-full rounded-lg border border-slate-200 px-3 py-2"
            />
          </label>
          <label className="block space-y-1">
            <span className="font-medium text-slate-700">API Key (Write-only, encrypted at rest with Fernet)</span>
            <input
              type="password"
              value={aiCfg.api_key}
              onChange={(e) => setAiCfg({ ...aiCfg, api_key: e.target.value })}
              placeholder={aiCfg.has_api_key ? '•••••••• (Configured — enter to rotate)' : 'Paste API key...'}
              className="w-full rounded-lg border border-slate-200 px-3 py-2"
            />
          </label>
          <button
            disabled={user?.role !== 'admin'}
            type="submit"
            className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {user?.role === 'admin' ? 'Save AI Configuration' : 'Admin Role Required'}
          </button>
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
