import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Eye, Send, Sparkles } from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { EmailSummary, PageKey } from '../types';

export const EmailIntelligencePage: React.FC<{ onOpenEmail: (page: PageKey, id: string) => void }> = ({ onOpenEmail }) => {
  const { user } = useAuth();
  const [emails, setEmails] = useState<EmailSummary[]>([]);
  const [filter, setFilter] = useState<'all' | 'escalations' | 'approvals' | 'automated'>('all');
  const [hideAutomated, setHideAutomated] = useState(true);

  useEffect(() => {
    apiFetch<EmailSummary[]>('/mail/messages?folder=inbox&hide_automated=false').then(setEmails);
  }, [user?.id]);

  const automatedCount = useMemo(() => emails.filter((e) => e.is_automated).length, [emails]);

  const filtered = useMemo(() => {
    return emails
      .filter((e) => {
        if (filter === 'escalations') return e.is_escalation;
        if (filter === 'approvals') return e.intent === 'approval_request';
        if (filter === 'automated') return e.is_automated;
        return hideAutomated ? !e.is_automated : true;
      })
      .sort((a, b) => b.urgency_score - a.urgency_score);
  }, [emails, filter, hideAutomated]);

  return (
    <div className="mx-auto max-w-7xl px-6 py-7 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#00150e] flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-[#e92435]" /> Email Intelligence
          </h1>
          <p className="text-xs text-[#666d6b] mt-0.5">
            Sorted by AI urgency score — showing real actionable emails first, with automated notifications filtered out by default.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {filter === 'all' && (
            <label className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4d504d] cursor-pointer">
              <input
                type="checkbox"
                checked={hideAutomated}
                onChange={(e) => setHideAutomated(e.target.checked)}
                className="rounded border-[#b8bcba] accent-[#e92435]"
              />
              Hide automated ({automatedCount})
            </label>
          )}
          <div className="inline-flex rounded-full border border-[#d4d6d5] bg-white p-1 text-xs font-semibold shadow-sm">
            {([
              ['all', 'Actionable'],
              ['escalations', 'Escalations'],
              ['approvals', 'Approvals'],
              ['automated', 'Automated'],
            ] as const).map(([k, lbl]) => (
              <button
                key={k}
                onClick={() => setFilter(k)}
                className={`rounded-full px-3.5 py-1.5 transition ${
                  filter === k ? 'bg-[#e92435] text-white shadow-sm' : 'text-[#5d605f] hover:text-[#e92435]'
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid gap-4">
        {filtered.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#c7cac9] bg-white p-10 text-center text-xs text-[#666d6b]">
            No emails match this filter right now.
          </div>
        ) : (
          filtered.map((e) => (
            <div key={e.id} className="rounded-2xl border border-[#e6e6e8] bg-white p-5 shadow-wx hover:border-[#e92435]/50 transition">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="space-y-1.5 max-w-3xl">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge value={e.priority} />
                    <StatusBadge value={e.sentiment} />
                    <span className="rounded-full bg-[#f3f3f4] px-2.5 py-0.5 text-[11px] font-medium text-[#4d504d]">
                      {e.category.replace(/_/g, ' ')}
                    </span>
                    <span className="rounded-full bg-[#f6edfc] px-2.5 py-0.5 text-[11px] font-semibold text-[#6b39bd]">
                      Intent: {e.intent.replace(/_/g, ' ')}
                    </span>
                    {e.is_escalation && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-[#ffe1e4] px-2.5 py-0.5 text-[11px] font-bold text-[#b4192b]">
                        <AlertTriangle className="h-3 w-3" /> Escalation
                      </span>
                    )}
                  </div>
                  <h3 className="text-sm font-bold text-[#00150e]">{e.subject}</h3>
                  <p className="text-xs text-[#666d6b]">{e.sender_name} &lt;{e.sender_email}&gt;</p>
                  <p className="text-xs text-[#4d504d] leading-relaxed pt-1">{e.ai_summary}</p>
                  {e.action_items.length > 0 && (
                    <div className="pt-2 space-y-1">
                      {e.action_items.map((a, idx) => (
                        <p key={idx} className="flex items-start gap-1.5 text-xs text-[#4d504d]">
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#e92435] mt-0.5 shrink-0" />
                          <span>{a}</span>
                        </p>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex flex-col items-end gap-3 shrink-0">
                  <div className="text-right">
                    <p className="text-[11px] text-[#666d6b]">Urgency Score</p>
                    <p className={`text-2xl font-bold ${e.urgency_score >= 80 ? 'text-[#e92435]' : e.urgency_score >= 60 ? 'text-amber-600' : 'text-[#4d504d]'}`}>
                      {e.urgency_score}
                    </p>
                  </div>
                  {e.is_automated ? (
                    <button
                      onClick={() => onOpenEmail('inbox', e.id)}
                      className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] bg-[#f8f8f9] px-3.5 py-1.5 text-xs font-semibold text-[#4d504d] hover:border-[#4d504d] transition"
                    >
                      <Eye className="h-3.5 w-3.5" /> View Notification
                    </button>
                  ) : (
                    <button
                      onClick={() => onOpenEmail('inbox', e.id)}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#e92435] px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#dd1f36] shadow-sm transition"
                    >
                      <Send className="h-3.5 w-3.5" /> Open &amp; Draft Reply
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
