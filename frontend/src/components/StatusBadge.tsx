import React from 'react';

const STYLES: Record<string, string> = {
  critical: 'bg-rose-50 text-rose-700 border-rose-200',
  high: 'bg-amber-50 text-amber-700 border-amber-200',
  normal: 'bg-sky-50 text-sky-700 border-sky-200',
  low: 'bg-slate-100 text-slate-600 border-slate-200',
  escalation: 'bg-rose-100 text-rose-800 border-rose-300',
  approval_pending: 'bg-[#f6edfc] text-[#6b39bd] border-[#dec5f3]',
  made_by_me: 'bg-[#f6edfc] text-[#9744cc] border-[#dec5f3]',
  owed_to_me: 'bg-amber-50 text-amber-700 border-amber-200',
  open: 'bg-blue-50 text-blue-700 border-blue-200',
  in_progress: 'bg-amber-50 text-amber-700 border-amber-200',
  completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  snoozed: 'bg-slate-100 text-slate-600 border-slate-200',
  overdue: 'bg-rose-50 text-rose-700 border-rose-200',
  sent: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  draft: 'bg-slate-100 text-slate-700 border-slate-200',
  urgent_negative: 'bg-rose-50 text-rose-700 border-rose-200',
  concerned: 'bg-amber-50 text-amber-700 border-amber-200',
  positive: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  neutral: 'bg-slate-100 text-slate-600 border-slate-200',
};

export const StatusBadge: React.FC<{ value: string; label?: string }> = ({ value, label }) => {
  const key = value.toLowerCase();
  const cls = STYLES[key] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium whitespace-nowrap ${cls}`}>
      {label || value.replace(/_/g, ' ')}
    </span>
  );
};
