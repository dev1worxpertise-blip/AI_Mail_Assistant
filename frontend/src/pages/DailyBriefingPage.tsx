import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Newspaper, RefreshCw, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { DailyBriefingData, PageKey } from '../types';

export const DailyBriefingPage: React.FC<{ onOpenEmail: (page: PageKey, id: string) => void }> = ({ onOpenEmail }) => {
  const { user } = useAuth();
  const [briefing, setBriefing] = useState<DailyBriefingData | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const res = await apiFetch<DailyBriefingData>('/dashboard/briefing');
    setBriefing(res);
  };

  useEffect(() => {
    load();
  }, [user?.id]);

  const regenerate = async () => {
    setBusy(true);
    try {
      const res = await apiFetch<DailyBriefingData>('/dashboard/briefing/regenerate', { method: 'POST' });
      setBriefing(res);
    } finally {
      setBusy(false);
    }
  };

  if (!briefing) return <div className="p-8 text-sm text-slate-500">Generating briefing...</div>;

  return (
    <div className="mx-auto max-w-5xl px-6 py-7 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
            <Newspaper className="h-5 w-5 text-indigo-600" /> Daily Email Briefing
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">Executive digest generated for {briefing.briefing_date}</p>
        </div>
        <button
          onClick={regenerate}
          disabled={busy}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${busy ? 'animate-spin' : ''}`} /> Regenerate Briefing
        </button>
      </div>

      <div className="wx-cta-banner rounded-2xl p-7 text-white shadow-xl space-y-4 border border-black/20">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#9744cc]/25 px-3 py-1 text-[11px] font-semibold text-[#e8cbff] border border-[#9744cc]/45">
          <Sparkles className="h-3.5 w-3.5" /> Executive Summary
        </span>
        <h2 className="text-xl font-bold leading-snug">{briefing.headline}</h2>
        <p className="text-sm text-[#d3d3d3] leading-relaxed">{briefing.executive_summary}</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">Key Escalations &amp; Pending Approvals</h3>
          <div className="space-y-3">
            {briefing.highlights.map((h, i) => (
              <div key={i} className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase text-rose-700">
                    <AlertTriangle className="h-3 w-3" /> {h.type}
                  </span>
                  {h.email_id && (
                    <button
                      onClick={() => onOpenEmail('inbox', h.email_id!)}
                      className="text-[11px] font-semibold text-indigo-600 hover:underline"
                    >
                      Open →
                    </button>
                  )}
                </div>
                <p className="text-xs font-semibold text-slate-900">{h.title}</p>
                <p className="text-[11px] text-slate-500">{h.sender}</p>
                <p className="text-xs text-slate-600 leading-relaxed">{h.summary}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">Recommended Next Actions</h3>
          <div className="space-y-2.5">
            {briefing.actions.map((a, i) => (
              <div key={i} className="flex items-start gap-2.5 rounded-xl border border-emerald-100 bg-emerald-50/50 p-3.5 text-xs text-slate-800">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                <span>{a}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
