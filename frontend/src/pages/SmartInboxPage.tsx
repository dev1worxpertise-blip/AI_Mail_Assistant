import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  Mail,
  RefreshCw,
  Send,
  Sparkles,
  Star,
  ThumbsUp,
  Wand2,
} from 'lucide-react';
import { ConfirmSendModal } from '../components/ConfirmSendModal';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { EmailDetail, EmailSummary, ResponseDraft, WritingProfile } from '../types';

const TONES = [
  { key: 'professional', label: 'Professional' },
  { key: 'friendly', label: 'Friendly' },
  { key: 'assertive', label: 'Assertive' },
  { key: 'diplomatic', label: 'Diplomatic' },
  { key: 'short_and_direct', label: 'Short & Direct' },
];

export const SmartInboxPage: React.FC<{ initialEmailId?: string | null }> = ({ initialEmailId }) => {
  const { user } = useAuth();
  const [folder, setFolder] = useState<'inbox' | 'sent'>('inbox');
  const [escalationsOnly, setEscalationsOnly] = useState(false);
  const [hideAutomated, setHideAutomated] = useState(true);
  const [messages, setMessages] = useState<EmailSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(initialEmailId || null);
  const [detail, setDetail] = useState<EmailDetail | null>(null);
  const [showRaw, setShowRaw] = useState(false);
  const [syncing, setSyncing] = useState(false);

  // Smart Response state
  const [profiles, setProfiles] = useState<WritingProfile[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState<string>('');
  const [tone, setTone] = useState('professional');
  const [customInstruction, setCustomInstruction] = useState('');
  const [generating, setGenerating] = useState(false);
  const [draft, setDraft] = useState<ResponseDraft | null>(null);
  const [draftText, setDraftText] = useState('');
  const [showPipeline, setShowPipeline] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [sending, setSending] = useState(false);
  const [banner, setBanner] = useState<string>('');

  // Feedback
  const [rating, setRating] = useState(5);
  const [fbComment, setFbComment] = useState('');
  const [fbSaved, setFbSaved] = useState(false);

  const loadList = useCallback(async () => {
    const params = new URLSearchParams({ folder, hide_automated: String(hideAutomated) });
    if (escalationsOnly && folder === 'inbox') params.set('escalations_only', 'true');
    const items = await apiFetch<EmailSummary[]>(`/mail/messages?${params}`);
    setMessages(items);
    if (!selectedId && items.length > 0) setSelectedId(items[0].id);
  }, [folder, escalationsOnly, hideAutomated, selectedId]);

  useEffect(() => {
    setSelectedId(initialEmailId || null);
    setDraft(null);
    setDraftText('');
  }, [user?.id, initialEmailId]);

  useEffect(() => {
    loadList();
    apiFetch<WritingProfile[]>('/writing-style/profiles').then((p) => {
      setProfiles(p);
      const def = p.find((x) => x.is_default) || p[0];
      if (def) setSelectedProfileId(def.id);
    });
  }, [loadList, user?.id]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    apiFetch<EmailDetail>(`/mail/messages/${selectedId}`).then((d) => {
      setDetail(d);
      setBanner('');
      setFbSaved(false);
      if (d.drafts.length > 0) {
        setDraft(d.drafts[0]);
        setDraftText(d.drafts[0].edited_body);
      } else {
        setDraft(null);
        setDraftText('');
      }
    });
  }, [selectedId]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      const res = await apiFetch<{ new_messages: number; provider: string }>('/mail/sync', { method: 'POST' });
      setBanner(`Synced via ${res.provider} (${res.new_messages} new messages).`);
      await loadList();
    } finally {
      setSyncing(false);
    }
  };

  const handleGenerateReply = async () => {
    if (!detail) return;
    setGenerating(true);
    setBanner('');
    setFbSaved(false);
    try {
      const d = await apiFetch<ResponseDraft>(`/mail/messages/${detail.id}/generate-reply`, {
        method: 'POST',
        body: JSON.stringify({
          tone,
          writing_profile_id: selectedProfileId || null,
          custom_instruction: customInstruction,
        }),
      });
      setDraft(d);
      setDraftText(d.edited_body);
      setShowPipeline(true);
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveDraft = async (): Promise<ResponseDraft | null> => {
    if (!draft) return null;
    const updated = await apiFetch<ResponseDraft>(`/mail/drafts/${draft.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ edited_body: draftText }),
    });
    setDraft(updated);
    return updated;
  };

  const openApprovalModal = async () => {
    if (!draft) return;
    if (draftText !== draft.edited_body) {
      await handleSaveDraft();
    }
    setConfirmOpen(true);
  };

  const handleApprovedSend = async () => {
    if (!draft) return;
    setSending(true);
    try {
      const res = await apiFetch<{ status: string; delivery: { note?: string } }>(`/mail/drafts/${draft.id}/send`, {
        method: 'POST',
        body: JSON.stringify({
          approved_by_user: true,
          confirmation_token: draft.confirmation_token,
        }),
      });
      setConfirmOpen(false);
      setDraft({ ...draft, status: 'sent' });
      setBanner(res.delivery?.note || 'Email approved and sent successfully (audit log recorded).');
      await loadList();
    } finally {
      setSending(false);
    }
  };

  const handleFeedback = async () => {
    if (!draft) return;
    if (draftText !== draft.edited_body) await handleSaveDraft();
    await apiFetch(`/mail/drafts/${draft.id}/feedback`, {
      method: 'POST',
      body: JSON.stringify({ rating, comment: fbComment }),
    });
    setFbSaved(true);
    setFbComment('');
  };

  return (
    <div className="flex h-full flex-col">
      {/* Top toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-5 py-3.5">
        <div className="flex items-center gap-3">
          <h1 className="text-base font-semibold text-slate-900">Smart Inbox</h1>
          <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-xs font-medium">
            {(['inbox', 'sent'] as const).map((f) => (
              <button
                key={f}
                onClick={() => {
                  setFolder(f);
                  setSelectedId(null);
                }}
                className={`rounded-md px-3 py-1 capitalize transition ${
                  folder === f ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                {f === 'sent' ? 'Sent Items' : 'Inbox'}
              </button>
            ))}
          </div>
          {folder === 'inbox' && (
            <button
              onClick={() => setEscalationsOnly((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-medium ${
                escalationsOnly ? 'border-rose-300 bg-rose-50 text-rose-700' : 'border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              <AlertTriangle className="h-3.5 w-3.5" /> Escalations
            </button>
          )}
          <label className="flex items-center gap-1.5 text-xs text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={hideAutomated}
              onChange={(e) => setHideAutomated(e.target.checked)}
              className="rounded border-slate-300 text-indigo-600"
            />
            Hide automated
          </label>
        </div>

        <button
          onClick={handleSync}
          disabled={syncing}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} />
          Sync Mailbox
        </button>
      </div>

      {/* 2-pane split body */}
      <div className="flex flex-1 min-h-0 overflow-hidden">
        {/* List pane */}
        <div className="w-80 xl:w-96 shrink-0 border-r border-slate-200 bg-white overflow-y-auto scrollbar-thin divide-y divide-slate-100">
          {messages.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-400">No messages match current filter.</div>
          ) : (
            messages.map((m) => {
              const active = selectedId === m.id;
              return (
                <button
                  key={m.id}
                  onClick={() => setSelectedId(m.id)}
                  className={`w-full p-4 text-left transition ${
                    active ? 'bg-indigo-50/70 border-l-2 border-l-indigo-600' : 'hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className={`text-xs truncate ${!m.is_read ? 'font-bold text-slate-900' : 'font-medium text-slate-700'}`}>
                      {m.folder === 'sent' ? `To: ${m.recipients[0]?.name || m.recipients[0]?.email || ''}` : m.sender_name || m.sender_email}
                    </span>
                    <StatusBadge value={m.priority} />
                  </div>
                  <p className={`text-xs truncate ${!m.is_read ? 'font-semibold text-slate-900' : 'text-slate-700'}`}>
                    {m.subject}
                  </p>
                  <p className="text-[11px] text-slate-500 line-clamp-2 mt-1 leading-relaxed">{m.ai_summary}</p>
                  <div className="flex flex-wrap items-center gap-1.5 mt-2">
                    {m.is_escalation && <StatusBadge value="escalation" label="Escalation" />}
                    {m.intent === 'approval_request' && <StatusBadge value="approval_pending" label="Approval" />}
                    {m.is_automated && <StatusBadge value="low" label="Automated" />}
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Reading + Smart Response pane */}
        <div className="flex-1 overflow-y-auto bg-slate-50 p-6 scrollbar-thin">
          {!detail ? (
            <div className="flex h-full flex-col items-center justify-center text-slate-400">
              <Mail className="h-10 w-10 mb-2 opacity-40" />
              <p className="text-sm">Select an email to inspect AI intelligence and draft a reply.</p>
            </div>
          ) : (
            <div className="mx-auto max-w-4xl space-y-5">
              {banner && (
                <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  {banner}
                </div>
              )}

              {/* Message Header Card */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge value={detail.priority} />
                      <StatusBadge value={detail.sentiment} />
                      {detail.is_escalation && <StatusBadge value="escalation" label="Escalation Alert" />}
                      <span className="text-[11px] text-slate-500 font-medium">Urgency {detail.urgency_score}/100</span>
                    </div>
                    <h2 className="text-lg font-semibold text-slate-900">{detail.subject}</h2>
                    <p className="text-xs text-slate-500">
                      From <span className="font-medium text-slate-800">{detail.sender_name}</span> &lt;{detail.sender_email}&gt; •{' '}
                      {new Date(detail.received_at).toLocaleString()}
                    </p>
                  </div>
                  <button
                    onClick={() => setShowRaw((v) => !v)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-[11px] font-medium text-slate-600 hover:bg-slate-50"
                  >
                    <Eye className="h-3.5 w-3.5" /> {showRaw ? 'Show Cleaned Body' : 'Show Raw Body'}
                  </button>
                </div>

                {/* AI Summary Strip */}
                <div className="rounded-xl border border-indigo-100 bg-indigo-50/70 p-4 space-y-2">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-800">
                    <Sparkles className="h-3.5 w-3.5" /> AI Email Intelligence Summary
                  </div>
                  <p className="text-xs text-slate-700 leading-relaxed">{detail.ai_summary}</p>
                  {detail.action_items.length > 0 && (
                    <div className="pt-1">
                      <p className="text-[11px] font-semibold text-indigo-700 mb-1">Extracted Action Items:</p>
                      <ul className="list-disc pl-4 space-y-0.5 text-xs text-slate-700">
                        {detail.action_items.map((ai, i) => (
                          <li key={i}>{ai}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {/* Body */}
                <div className="rounded-xl border border-slate-100 bg-slate-50 p-4 text-xs leading-relaxed text-slate-800 whitespace-pre-wrap">
                  {showRaw ? detail.body_raw : detail.body_cleaned}
                </div>
                {!showRaw && detail.stripped_sections.length > 0 && (
                  <p className="text-[11px] text-slate-400">
                    Auto-cleaned for AI analysis: excluded {detail.stripped_sections.join(', ').replace(/_/g, ' ')}.
                  </p>
                )}

                {/* Thread Context */}
                {detail.thread.length > 1 && (
                  <div className="border-t border-slate-100 pt-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400 mb-2">
                      Conversation History ({detail.thread.length} messages)
                    </p>
                    <div className="space-y-2">
                      {detail.thread.map((t) => (
                        <div key={t.id} className="rounded-lg border border-slate-100 bg-white px-3 py-2 text-[11px]">
                          <div className="flex justify-between text-slate-500 mb-0.5">
                            <span className="font-semibold text-slate-700">{t.sender_name || t.sender_email}</span>
                            <span>{new Date(t.received_at).toLocaleDateString()}</span>
                          </div>
                          <p className="text-slate-600 line-clamp-2">{t.body_cleaned}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Smart Response Generator */}
              {detail.folder === 'inbox' && detail.is_automated && (
                <div className="rounded-2xl border border-[#e2e2e4] bg-[#f8f8f9] px-5 py-4 text-xs text-[#5d605f]">
                  <strong className="text-[#00150e]">Automated notification:</strong> Reply drafting is disabled for automated / no-reply senders ({detail.sender_email}).
                </div>
              )}

              {detail.folder === 'inbox' && !detail.is_automated && (
                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
                        <Wand2 className="h-4 w-4" />
                      </div>
                      <div>
                        <h3 className="text-sm font-semibold text-slate-900">Smart Response Generator</h3>
                        <p className="text-[11px] text-slate-500">Contextual reply powered by your personal writing style profile</p>
                      </div>
                    </div>

                    <select
                      value={selectedProfileId}
                      onChange={(e) => setSelectedProfileId(e.target.value)}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700"
                    >
                      {profiles.map((p) => (
                        <option key={p.id} value={p.id}>
                          Profile: {p.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* Tone chips */}
                  <div className="flex flex-wrap items-center gap-2">
                    {TONES.map((t) => (
                      <button
                        key={t.key}
                        onClick={() => setTone(t.key)}
                        className={`rounded-full px-3.5 py-1.5 text-xs font-medium border transition ${
                          tone === t.key
                            ? 'border-indigo-600 bg-indigo-600 text-white shadow-sm'
                            : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                        }`}
                      >
                        {t.label}
                      </button>
                    ))}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <input
                      value={customInstruction}
                      onChange={(e) => setCustomInstruction(e.target.value)}
                      placeholder="Optional instruction (e.g., propose a 30-min call Thursday, ask for credit note breakdown)..."
                      className="flex-1 min-w-[240px] rounded-lg border border-slate-200 px-3 py-2 text-xs focus:border-indigo-500 focus:outline-none"
                    />
                    <button
                      onClick={handleGenerateReply}
                      disabled={generating}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      {generating ? 'Drafting...' : 'Generate Reply'}
                    </button>
                  </div>

                  {/* Draft Editor */}
                  {draft && (
                    <div className="space-y-3 pt-2 border-t border-slate-100">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                        <span className="font-medium text-slate-600">
                          Purpose: <span className="text-slate-900">{draft.purpose}</span>
                        </span>
                        <div className="flex items-center gap-2">
                          <StatusBadge value={draft.status} />
                          <button
                            onClick={() => setShowPipeline((v) => !v)}
                            className="text-indigo-600 font-medium hover:underline"
                          >
                            {showPipeline ? 'Hide' : 'View'} 8-step AI pipeline
                          </button>
                        </div>
                      </div>

                      {showPipeline && (
                        <div className="grid sm:grid-cols-2 gap-2 rounded-xl bg-slate-50 border border-slate-200 p-3">
                          {draft.pipeline_trace.map((st) => (
                            <div key={st.step} className="text-[11px] leading-snug">
                              <span className="font-semibold text-indigo-700">
                                {st.step}. {st.name}:
                              </span>{' '}
                              <span className="text-slate-600">{st.detail}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      <textarea
                        rows={9}
                        value={draftText}
                        onChange={(e) => setDraftText(e.target.value)}
                        disabled={draft.status === 'sent'}
                        className="w-full rounded-xl border border-slate-200 p-3.5 text-xs leading-relaxed text-slate-800 focus:border-indigo-500 focus:outline-none disabled:bg-slate-100"
                      />

                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-2">
                          {draft.status !== 'sent' && (
                            <>
                              <button
                                onClick={handleSaveDraft}
                                className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                              >
                                Save Edits
                              </button>
                              <button
                                onClick={openApprovalModal}
                                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                              >
                                <Send className="h-3.5 w-3.5" /> Review & Approve Send
                              </button>
                            </>
                          )}
                        </div>
                        <span className="text-[11px] text-slate-400">Explicit approval required before sending</span>
                      </div>

                      {/* Feedback loop */}
                      <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-2">
                          <ThumbsUp className="h-3.5 w-3.5 text-indigo-600" />
                          <span className="text-xs font-medium text-slate-700">Rate reply to refine your AI style:</span>
                          <div className="flex gap-0.5">
                            {[1, 2, 3, 4, 5].map((s) => (
                              <button key={s} onClick={() => setRating(s)}>
                                <Star className={`h-4 w-4 ${s <= rating ? 'fill-amber-400 text-amber-400' : 'text-slate-300'}`} />
                              </button>
                            ))}
                          </div>
                        </div>
                        <div className="flex items-center gap-2 flex-1 min-w-[200px]">
                          <input
                            value={fbComment}
                            onChange={(e) => setFbComment(e.target.value)}
                            placeholder="Optional note (e.g., warmer opening)"
                            className="flex-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs"
                          />
                          <button
                            onClick={handleFeedback}
                            className="rounded-lg bg-slate-900 px-3 py-1 text-xs font-medium text-white hover:bg-slate-800"
                          >
                            {fbSaved ? 'Saved ✓' : 'Submit'}
                          </button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <ConfirmSendModal
        open={confirmOpen}
        recipient={detail ? `${detail.sender_name} <${detail.sender_email}>` : ''}
        subject={detail ? (detail.subject.toLowerCase().startsWith('re:') ? detail.subject : `Re: ${detail.subject}`) : ''}
        body={draftText}
        tone={draft?.tone || tone}
        provider={user?.mailbox_provider}
        sending={sending}
        onCancel={() => setConfirmOpen(false)}
        onConfirm={handleApprovedSend}
      />
    </div>
  );
};
