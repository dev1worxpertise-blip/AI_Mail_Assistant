import React, { useCallback, useEffect, useState } from 'react';
import { CalendarCheck2, CheckCircle2, Clock, RefreshCw, Wand2 } from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { FollowUpItem } from '../types';

export const FollowUpManagerPage: React.FC = () => {
  const { user } = useAuth();
  const [items, setItems] = useState<FollowUpItem[]>([]);
  const [draftingId, setDraftingId] = useState<string | null>(null);
  const [scanning, setScanning] = useState(false);

  const load = useCallback(async () => {
    const data = await apiFetch<FollowUpItem[]>('/followups');
    setItems(data);
  }, []);

  useEffect(() => {
    load();
  }, [load, user?.id]);

  const updateStatus = async (id: string, status: string) => {
    await apiFetch(`/followups/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    await load();
  };

  const generateDraft = async (id: string) => {
    setDraftingId(id);
    try {
      await apiFetch(`/followups/${id}/draft`, {
        method: 'POST',
        body: JSON.stringify({ tone: 'diplomatic' }),
      });
      await load();
    } finally {
      setDraftingId(null);
    }
  };

  const scanInbox = async () => {
    setScanning(true);
    try {
      await apiFetch('/followups/extract', { method: 'POST' });
      await load();
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-6 py-7 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
            <CalendarCheck2 className="h-5 w-5 text-indigo-600" /> Follow-up Manager
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Track emails awaiting responses, overdue nudges, and AI-suggested follow-up drafts in your personal style.
          </p>
        </div>
        <button
          onClick={scanInbox}
          disabled={scanning}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${scanning ? 'animate-spin' : ''}`} />
          Scan Mailbox for Follow-ups
        </button>
      </div>

      <div className="grid gap-4">
        {items.map((f) => (
          <div key={f.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge value={f.priority} />
                  <StatusBadge value={f.status} />
                  {f.is_overdue && <StatusBadge value="overdue" label="Overdue" />}
                </div>
                <h3 className="text-sm font-semibold text-slate-900">{f.subject}</h3>
                <p className="text-xs text-slate-600">
                  Contact: <strong>{f.contact_name}</strong> &lt;{f.contact_email}&gt; • {f.reason}
                </p>
                <p className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                  <Clock className="h-3 w-3" /> Due {new Date(f.due_date).toLocaleString()}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => generateDraft(f.id)}
                  disabled={draftingId === f.id}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                >
                  <Wand2 className="h-3.5 w-3.5" />
                  {draftingId === f.id ? 'Drafting...' : 'Suggest Draft'}
                </button>
                {f.status !== 'completed' && (
                  <>
                    <button
                      onClick={() => updateStatus(f.id, 'snoozed')}
                      className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                    >
                      Snooze
                    </button>
                    <button
                      onClick={() => updateStatus(f.id, 'completed')}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-700"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Mark Done
                    </button>
                  </>
                )}
              </div>
            </div>

            {f.suggested_draft && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-1.5">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-indigo-700">Suggested Follow-up Draft (Review before sending)</p>
                <p className="text-xs leading-relaxed text-slate-800 whitespace-pre-wrap">{f.suggested_draft}</p>
              </div>
            )}
          </div>
        ))}
        {items.length === 0 && (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-400">
            No follow-ups currently tracked. Click &ldquo;Scan Mailbox for Follow-ups&rdquo; to detect items awaiting response.
          </div>
        )}
      </div>
    </div>
  );
};
