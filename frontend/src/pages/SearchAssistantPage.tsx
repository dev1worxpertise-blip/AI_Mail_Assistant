import React, { useState } from 'react';
import { Search, Sparkles } from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { apiFetch } from '../lib/api';
import type { PageKey } from '../types';

interface SearchResult {
  query: string;
  answer: string;
  inferred_filters: string[];
  match_count: number;
  matches: Array<{
    id: string;
    subject: string;
    sender_name: string;
    sender_email: string;
    folder: string;
    priority: string;
    category: string;
    ai_summary: string;
    relevance_score: number;
  }>;
}

const SAMPLE_QUERIES = [
  'Show urgent SLA escalations',
  'Which emails need my approval?',
  'Find compliance and ISO 27001 audit deadlines',
  'What did I promise in Sent Items?',
];

export const SearchAssistantPage: React.FC<{ onOpenEmail: (page: PageKey, id: string) => void }> = ({ onOpenEmail }) => {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<SearchResult | null>(null);
  const [loading, setLoading] = useState(false);

  const runSearch = async (q: string) => {
    const trimmed = q.trim();
    if (trimmed.length < 2) return;
    setLoading(true);
    try {
      const res = await apiFetch<SearchResult>('/search/ask', {
        method: 'POST',
        body: JSON.stringify({ query: trimmed }),
      });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-6 py-7 space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
          <Search className="h-5 w-5 text-indigo-600" /> Email Search Assistant
        </h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Ask natural-language questions across your isolated mailbox — strictly scoped to your authenticated account.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          runSearch(query);
        }}
        className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm space-y-3"
      >
        <div className="flex gap-2">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask anything about your emails, approvals, deadlines, or senders..."
            className="flex-1 rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            <Sparkles className="h-3.5 w-3.5" /> {loading ? 'Searching...' : 'Ask AI'}
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {SAMPLE_QUERIES.map((sq) => (
            <button
              key={sq}
              type="button"
              onClick={() => {
                setQuery(sq);
                runSearch(sq);
              }}
              className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] font-medium text-slate-600 hover:border-indigo-300 hover:text-indigo-700"
            >
              {sq}
            </button>
          ))}
        </div>
      </form>

      {result && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-indigo-200 bg-indigo-50/70 p-5 space-y-2">
            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-indigo-800">
              <Sparkles className="h-4 w-4" /> AI Synthesized Answer
              {result.inferred_filters.map((f) => (
                <span key={f} className="rounded-full bg-white px-2 py-0.5 text-[10px] font-medium text-indigo-700 border border-indigo-200">
                  filter: {f}
                </span>
              ))}
            </div>
            <p className="text-sm text-slate-800 leading-relaxed">{result.answer}</p>
          </div>

          <div className="space-y-3">
            {result.matches.map((m) => (
              <button
                key={m.id}
                onClick={() => onOpenEmail('inbox', m.id)}
                className="w-full rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm hover:border-indigo-300 transition flex items-start justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <StatusBadge value={m.priority} />
                    <span className="text-[11px] uppercase tracking-wide text-slate-400 font-semibold">{m.folder}</span>
                    <span className="text-xs font-semibold text-slate-900">{m.subject}</span>
                  </div>
                  <p className="text-xs text-slate-600">{m.ai_summary}</p>
                  <p className="text-[11px] text-slate-400">{m.sender_name} &lt;{m.sender_email}&gt;</p>
                </div>
                <span className="shrink-0 rounded-lg bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700">
                  {m.relevance_score}% match
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
