import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Inbox,
  Mail,
  RefreshCw,
  Reply,
  Sparkles,
  Star,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { DashboardSummary, PageKey } from '../types';

interface DashboardPageProps {
  onNavigate: (page: PageKey, emailId?: string) => void;
  onBadgesUpdate?: (b: { escalations: number; followUps: number; pending: number }) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onNavigate, onBadgesUpdate }) => {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [reanalyzing, setReanalyzing] = useState(false);
  const [notice, setNotice] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<DashboardSummary>('/dashboard/summary');
      setData(res);
      onBadgesUpdate?.({
        escalations: res.kpis.escalations,
        followUps: res.kpis.follow_ups_due,
        pending: res.kpis.pending_responses,
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id]);

  const regenerateBriefing = async () => {
    setRegenerating(true);
    try {
      await apiFetch('/dashboard/briefing/regenerate', { method: 'POST' });
      await load();
    } finally {
      setRegenerating(false);
    }
  };

  const reanalyzeMailbox = async () => {
    setReanalyzing(true);
    setNotice('');
    try {
      const res = await apiFetch<{
        total_emails: number;
        newly_automated_or_promo: number;
        removed_stale_followups: number;
        added_commitments: number;
      }>('/mail/reanalyze-all', { method: 'POST' });
      setNotice(
        `Re-analyzed ${res.total_emails} emails: filtered ${res.newly_automated_or_promo} promo/automated, removed ${res.removed_stale_followups} stale follow-up(s), found ${res.added_commitments} new commitment(s).`
      );
      await load();
    } finally {
      setReanalyzing(false);
    }
  };

  if (loading && !data) {
    return <div className="p-8 text-sm text-slate-500">Loading executive dashboard...</div>;
  }
  if (!data) return null;

  const kpiCards = [
    { label: 'Total Emails', value: data.kpis.total_emails, icon: Mail, accent: 'text-[#4d504d] bg-[#f3f3f4]', target: 'inbox' as PageKey },
    { label: 'Important Emails', value: data.kpis.important_emails, icon: Star, accent: 'text-amber-700 bg-amber-50', target: 'intelligence' as PageKey },
    { label: 'Pending Responses', value: data.kpis.pending_responses, icon: Reply, accent: 'text-[#9744cc] bg-[#f6edfc]', target: 'inbox' as PageKey },
    { label: 'Follow-ups Due', value: data.kpis.follow_ups_due, icon: CalendarClock, accent: 'text-sky-700 bg-sky-50', target: 'followups' as PageKey, sub: data.kpis.overdue_follow_ups > 0 ? `${data.kpis.overdue_follow_ups} overdue` : undefined },
    { label: 'Open Commitments', value: data.kpis.open_commitments, icon: CheckCircle2, accent: 'text-emerald-700 bg-emerald-50', target: 'commitments' as PageKey },
    { label: 'Escalations', value: data.kpis.escalations, icon: AlertTriangle, accent: 'text-[#e92435] bg-[#fff2f3]', target: 'intelligence' as PageKey },
  ];

  const maxCat = Math.max(1, ...data.category_breakdown.map((c) => c.count));

  return (
    <div className="mx-auto max-w-7xl px-6 py-7 space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#00150e]">
            Welcome back, <span className="text-[#e92435]">{user?.full_name.split(' ')[0]}</span>
          </h1>
          <p className="text-xs text-[#666d6b] mt-1 font-medium">
            worxpertise® AI Mail Assistant • Private mailbox insights for <span className="text-[#00150e] font-semibold">{user?.email}</span>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={reanalyzeMailbox}
            disabled={reanalyzing}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] bg-white px-4 py-2 text-xs font-semibold text-[#4d504d] hover:border-[#9744cc] hover:text-[#9744cc] shadow-sm transition disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${reanalyzing ? 'animate-spin' : ''}`} />
            {reanalyzing ? 'Re-analyzing...' : 'Re-analyze Mailbox'}
          </button>
          <button
            onClick={() => onNavigate('inbox')}
            className="inline-flex items-center gap-2 rounded-full border border-[#d4d6d5] bg-white px-4 py-2 text-xs font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435] shadow-sm transition"
          >
            <Inbox className="h-3.5 w-3.5" /> Open Smart Inbox
          </button>
          <button
            onClick={() => onNavigate('style')}
            className="inline-flex items-center gap-2 rounded-full bg-[#e92435] px-4 py-2 text-xs font-semibold text-white hover:bg-[#dd1f36] shadow-md shadow-[#e92435]/20 transition"
          >
            <Sparkles className="h-3.5 w-3.5" /> Writing Style AI
          </button>
        </div>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          {notice}
        </div>
      )}

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpiCards.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <button
              key={kpi.label}
              onClick={() => onNavigate(kpi.target)}
              className="group flex flex-col justify-between rounded-2xl border border-[#e6e6e8] bg-white p-4 text-left shadow-wx transition hover:border-[#e92435]/60 hover:shadow-wxHover"
            >
              <div className="flex items-center justify-between w-full">
                <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${kpi.accent}`}>
                  <Icon className="h-4.5 w-4.5" />
                </div>
                <ArrowRight className="h-3.5 w-3.5 text-[#c2c5c4] group-hover:text-[#e92435] transition-colors" />
              </div>
              <div className="mt-4">
                <p className="text-2xl font-bold tracking-tight text-[#00150e]">{kpi.value}</p>
                <p className="text-[11px] font-semibold text-[#5d605f] mt-0.5">{kpi.label}</p>
                {kpi.sub && <p className="text-[11px] font-semibold text-[#e92435] mt-1">{kpi.sub}</p>}
              </div>
            </button>
          );
        })}
      </div>

      {/* Worxpertise Dark CTA-Style AI Daily Briefing Hero */}
      <div className="wx-cta-banner rounded-2xl p-6 text-white shadow-xl border border-black/20">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-2.5">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-[#9744cc]/25 px-3 py-1 text-[11px] font-semibold text-[#e8cbff] border border-[#9744cc]/45">
              <Sparkles className="h-3 w-3" /> AI Daily Email Briefing • {data.briefing.briefing_date}
            </div>
            <h2 className="text-lg font-bold leading-snug">{data.briefing.headline}</h2>
            <p className="text-sm text-[#d3d3d3] leading-relaxed">{data.briefing.executive_summary}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={regenerateBriefing}
              disabled={regenerating}
              className="inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/20 disabled:opacity-60 transition"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
              Refresh
            </button>
            <button
              onClick={() => onNavigate('briefing')}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#e92435] px-4 py-2 text-xs font-semibold text-white hover:bg-[#dd1f36] shadow-md transition"
            >
              Full Briefing <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div className="mt-5 grid md:grid-cols-3 gap-3">
          {data.briefing.actions.slice(0, 3).map((act, idx) => (
            <div key={idx} className="rounded-xl border border-white/15 bg-white/5 p-3.5 text-xs text-[#e2e4e5] leading-relaxed">
              <span className="font-bold text-[#ff8892] mr-1.5">Action {idx + 1}:</span>
              {act}
            </div>
          ))}
        </div>
      </div>

      {/* Bottom 2-column grid */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Urgent threads */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Priority Inbox Queue</h3>
              <p className="text-xs text-slate-500">Top emails ranked by AI urgency score and escalation risk</p>
            </div>
            <button
              onClick={() => onNavigate('inbox')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700"
            >
              View all →
            </button>
          </div>
          <div className="divide-y divide-slate-100">
            {data.urgent_emails.map((em) => (
              <button
                key={em.id}
                onClick={() => onNavigate('inbox', em.id)}
                className="w-full px-5 py-3.5 text-left hover:bg-slate-50 transition flex items-start justify-between gap-4"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-slate-900 truncate">{em.subject}</span>
                    {em.is_escalation && <StatusBadge value="escalation" label="Escalation" />}
                  </div>
                  <p className="text-xs text-slate-500 line-clamp-1">{em.ai_summary}</p>
                  <p className="text-[11px] font-medium text-slate-400">{em.sender_name}</p>
                </div>
                <div className="shrink-0 text-right space-y-1">
                  <StatusBadge value={em.priority} />
                  <p className="text-[11px] font-semibold text-slate-500">Score {em.urgency_score}</p>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Category & Priority distribution */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-5">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">Inbox Intelligence Mix</h3>
            <p className="text-xs text-slate-500">Classification across actionable inbound mail</p>
          </div>
          <div className="space-y-3">
            {data.category_breakdown.map((cat) => (
              <div key={cat.name} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">{cat.name}</span>
                  <span className="font-semibold text-slate-900">{cat.count}</span>
                </div>
                <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-indigo-500"
                    style={{ width: `${Math.round((cat.count / maxCat) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="border-t border-slate-100 pt-4">
            <p className="text-xs font-semibold text-slate-700 mb-2.5">By Priority</p>
            <div className="grid grid-cols-2 gap-2">
              {data.priority_breakdown.map((p) => (
                <div key={p.name} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                  <span className="capitalize text-slate-600">{p.name}</span>
                  <span className="font-bold text-slate-900">{p.count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
