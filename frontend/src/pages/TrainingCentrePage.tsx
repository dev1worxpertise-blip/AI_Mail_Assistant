import React, { useCallback, useEffect, useState } from 'react';
import { BrainCircuit, CheckCircle2, Star, Trash2, Upload } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { EmailSummary, StyleSample } from '../types';

interface FeedbackRow {
  id: string;
  draft_id: string;
  rating: number;
  comment: string;
  was_edited: boolean;
  learned_notes: string;
  created_at: string;
}

export const TrainingCentrePage: React.FC = () => {
  const { user } = useAuth();
  const [samples, setSamples] = useState<StyleSample[]>([]);
  const [sentEmails, setSentEmails] = useState<EmailSummary[]>([]);
  const [feedback, setFeedback] = useState<FeedbackRow[]>([]);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [notice, setNotice] = useState('');

  const load = useCallback(async () => {
    const [sm, sent, fb] = await Promise.all([
      apiFetch<StyleSample[]>('/training/samples'),
      apiFetch<EmailSummary[]>('/mail/messages?folder=sent&hide_automated=false'),
      apiFetch<FeedbackRow[]>('/training/feedback'),
    ]);
    setSamples(sm);
    setSentEmails(sent);
    setFeedback(fb);
  }, []);

  useEffect(() => {
    load();
  }, [load, user?.id]);

  const addManualSample = async (e: React.FormEvent) => {
    e.preventDefault();
    if (content.trim().length < 10) return;
    await apiFetch('/training/samples', {
      method: 'POST',
      body: JSON.stringify({ title: title || 'Custom Sample', raw_content: content }),
    });
    setTitle('');
    setContent('');
    setNotice('Sample added and automatically cleaned of signatures/quoted chains.');
    await load();
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    await apiFetch('/training/samples/upload', { method: 'POST', body: fd });
    setNotice(`Uploaded '${file.name}' into your personal training set.`);
    await load();
    e.target.value = '';
  };

  const addFromSent = async (id: string) => {
    await apiFetch('/training/samples/from-sent', {
      method: 'POST',
      body: JSON.stringify({ email_ids: [id] }),
    });
    setNotice('Added Sent Item to your personal AI training set.');
    await load();
  };

  const removeSample = async (id: string) => {
    await apiFetch(`/training/samples/${id}`, { method: 'DELETE' });
    await load();
  };

  return (
    <div className="mx-auto max-w-7xl px-6 py-7 space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
          <BrainCircuit className="h-5 w-5 text-indigo-600" /> AI Training Centre
        </h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Curate your private sample emails, pick existing Sent Items, and review feedback captured for <strong>{user?.full_name}</strong>.
        </p>
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {notice}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Upload / Paste Sample */}
        <form onSubmit={addManualSample} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Add or Upload Sample Email</h2>
            <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer">
              <Upload className="h-3.5 w-3.5" /> Upload .txt/.eml
              <input type="file" accept=".txt,.eml,.md" className="hidden" onChange={handleFileUpload} />
            </label>
          </div>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Sample label (e.g., Executive Project Update)"
            className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs"
          />
          <textarea
            rows={5}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste an email you wrote. Signatures, disclaimers, and quoted reply chains will be automatically stripped."
            className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs"
          />
          <button type="submit" className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700">
            Save Training Sample
          </button>
        </form>

        {/* Select existing Sent Items */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Select From Your Sent Items</h2>
          <div className="max-h-64 overflow-y-auto divide-y divide-slate-100 scrollbar-thin">
            {sentEmails.map((em) => {
              const already = samples.some((s) => s.source_email_id === em.id);
              return (
                <div key={em.id} className="flex items-center justify-between gap-3 py-2.5 text-xs">
                  <div className="min-w-0">
                    <p className="font-medium text-slate-800 truncate">{em.subject}</p>
                    <p className="text-[11px] text-slate-400">
                      {em.is_automated ? 'Automated (excluded automatically)' : em.ai_summary.slice(0, 75)}
                    </p>
                  </div>
                  <button
                    disabled={already || em.is_automated}
                    onClick={() => addFromSent(em.id)}
                    className="shrink-0 rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                  >
                    {already ? 'Added' : em.is_automated ? 'Auto' : 'Add'}
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Active Samples */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">Active Training Corpus ({samples.length} items)</h2>
        <div className="grid md:grid-cols-2 gap-3">
          {samples.map((s) => (
            <div key={s.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 space-y-1.5 text-xs">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-semibold text-slate-900">{s.title}</p>
                  <p className="text-[10px] uppercase tracking-wide text-indigo-600 font-semibold">{s.source.replace(/_/g, ' ')}</p>
                </div>
                <button onClick={() => removeSample(s.id)} className="text-slate-400 hover:text-rose-600">
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <p className="text-[11px] text-slate-600 line-clamp-3 whitespace-pre-wrap">{s.cleaned_content}</p>
              {s.excluded_reason && <p className="text-[10px] text-amber-700">Excluded: {s.excluded_reason}</p>}
            </div>
          ))}
        </div>
      </div>

      {/* Feedback history */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">Response Feedback Log ({feedback.length})</h2>
        {feedback.length === 0 ? (
          <p className="text-xs text-slate-400">Rate generated replies inside Smart Inbox to build your continuous learning feedback log.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {feedback.map((f) => (
              <div key={f.id} className="flex flex-wrap items-center justify-between gap-3 py-2.5 text-xs">
                <div>
                  <div className="flex items-center gap-1">
                    {Array.from({ length: f.rating }).map((_, idx) => (
                      <Star key={idx} className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                    ))}
                    <span className="ml-2 text-slate-600">{f.comment || f.learned_notes}</span>
                  </div>
                </div>
                <span className="text-[11px] text-slate-400">{f.was_edited ? 'Edited by user' : 'Accepted as drafted'}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
