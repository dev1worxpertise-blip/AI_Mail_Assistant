import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, CheckSquare, RefreshCw } from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { CommitmentItem } from '../types';

const TABS = [
  { key: 'all', label: 'All Commitments' },
  { key: 'made_by_me', label: 'Made by Me' },
  { key: 'approval_pending', label: 'Pending Approvals' },
  { key: 'owed_to_me', label: 'Owed to Me' },
] as const;

export const CommitmentTrackerPage: React.FC = () => {
  const { user } = useAuth();
  const [items, setItems] = useState<CommitmentItem[]>([]);
  const [tab, setTab] = useState<string>('all');
  const [scanning, setScanning] = useState(false);

  const load = useCallback(async () => {
    const data = await apiFetch<CommitmentItem[]>('/commitments');
    setItems(data);
  }, []);

  useEffect(() => {
    load();
  }, [load, user?.id]);

  const scan = async () => {
    setScanning(true);
    try {
      await apiFetch('/commitments/extract', { method: 'POST' });
      await load();
    } finally {
      setScanning(false);
    }
  };

  const setStatus = async (id: string, status: string) => {
    await apiFetch(`/commitments/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    await load();
  };

  const filtered = tab === 'all' ? items : items.filter((c) => c.direction === tab);

  return (
    <div className="mx-auto max-w-6xl px-6 py-7 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
            <CheckSquare className="h-5 w-5 text-indigo-600" /> Commitment Tracker
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Promised delivery dates, pending sign-offs, and commitments extracted from your private Inbox &amp; Sent Items.
          </p>
        </div>
        <button
          onClick={scan}
          disabled={scanning}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${scanning ? 'animate-spin' : ''}`} />
          Extract Commitments
        </button>
      </div>

      <div className="inline-flex flex-wrap rounded-xl border border-slate-200 bg-white p-1 text-xs font-medium shadow-sm">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`rounded-lg px-3.5 py-1.5 transition ${
              tab === t.key ? 'bg-indigo-600 text-white' : 'text-slate-600 hover:bg-slate-50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="grid gap-3.5">
        {filtered.map((c) => (
          <div key={c.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1.5 max-w-3xl">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge value={c.direction} />
                <StatusBadge value={c.status} />
                {c.due_date && (
                  <span className="text-[11px] font-medium text-slate-500">
                    Due {new Date(c.due_date).toLocaleDateString()}
                  </span>
                )}
              </div>
              <h3 className="text-sm font-semibold text-slate-900">{c.title}</h3>
              <p className="text-xs text-slate-500">
                Counterparty: <strong>{c.counterparty_name}</strong> ({c.counterparty_email})
              </p>
              {c.evidence_snippet && (
                <p className="rounded-lg bg-slate-50 border border-slate-100 px-3 py-2 text-[11px] italic text-slate-600">
                  &ldquo;{c.evidence_snippet}&rdquo;
                </p>
              )}
            </div>

            {c.status !== 'completed' && (
              <div className="flex items-center gap-2 shrink-0">
                {c.status !== 'in_progress' && (
                  <button
                    onClick={() => setStatus(c.id, 'in_progress')}
                    className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    In Progress
                  </button>
                )}
                <button
                  onClick={() => setStatus(c.id, 'completed')}
                  className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-700"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Complete
                </button>
              </div>
            )}
          </div>
        ))}
        {filtered.length === 0 && (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-400">
            No commitments in this category.
          </div>
        )}
      </div>
    </div>
  );
};
