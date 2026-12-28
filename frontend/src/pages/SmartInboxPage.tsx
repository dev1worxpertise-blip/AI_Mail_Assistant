import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  Eye,
  Mail,
  MailCheck,
  MailOpen,
  Paperclip,
  RefreshCw,
  Reply,
  ReplyAll,
  Save,
  Send,
  Sparkles,
  Star,
  ThumbsUp,
  Wand2,
} from 'lucide-react';
import { ConfirmSendModal } from '../components/ConfirmSendModal';
import { StatusBadge } from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';
import { apiFetch, getStoredToken } from '../lib/api';
import type { EmailAttachment, EmailDetail, EmailSummary, ResponseDraft, WritingProfile } from '../types';

const TONES = [
  { key: 'professional', label: 'Professional' },
  { key: 'friendly', label: 'Friendly' },
  { key: 'assertive', label: 'Assertive' },
  { key: 'diplomatic', label: 'Diplomatic' },
  { key: 'short_and_direct', label: 'Short & Direct' },
];

function formatBytes(bytes: number): string {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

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

  // Attachments
  const [attachments, setAttachments] = useState<EmailAttachment[]>([]);
  const [loadingAtt, setLoadingAtt] = useState(false);
  const [togglingRead, setTogglingRead] = useState(false);

  // Smart Response state + Reply-All / CC / Save to Outlook Drafts
  const [profiles, setProfiles] = useState<WritingProfile[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState<string>('');
  const [tone, setTone] = useState('professional');
  const [customInstruction, setCustomInstruction] = useState('');
  const [replyAll, setReplyAll] = useState(false);
  const [ccInput, setCcInput] = useState('');
  const [generating, setGenerating] = useState(false);
  const [savingOutlook, setSavingOutlook] = useState(false);
  const [outlookWebLink, setOutlookWebLink] = useState('');
  const [draft, setDraft] = useState<ResponseDraft | null>(null);
  const [draftText, setDraftText] = useState('');
  const [showPipeline, setShowPipeline] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [sending, setSending] = useState(false);
  const [banner, setBanner] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  // Feedback
  const [rating, setRating] = useState(5);
  const [fbComment, setFbComment] = useState('');
  const [fbSaved, setFbSaved] = useState(false);

  const parsedCcList = ccInput
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);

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
    setAttachments([]);
    setOutlookWebLink('');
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
      setAttachments([]);
      return;
    }
    setErrorMsg('');
    setOutlookWebLink('');
    setReplyAll(false);
    setCcInput('');

    apiFetch<EmailDetail>(`/mail/messages/${selectedId}`)
      .then((d) => {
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
      })
      .catch((err) => setErrorMsg(err instanceof Error ? err.message : 'Unable to load email.'));

    setLoadingAtt(true);
    apiFetch<{ attachments: EmailAttachment[] }>(`/mail/messages/${selectedId}/attachments`)
      .then((res) => setAttachments(res.attachments || []))
      .catch(() => setAttachments([]))
      .finally(() => setLoadingAtt(false));
  }, [selectedId]);

  const applyReplyMode = (useAll: boolean) => {
    setReplyAll(useAll);
    if (!detail) return;
    if (!useAll) {
      setCcInput('');
      return;
    }
    const myEmail = (user?.email || '').toLowerCase();
    const senderEmail = (detail.sender_email || '').toLowerCase();
    const allAddrs = [...(detail.recipients || []), ...(detail.cc || [])]
      .map((r) => r.email?.trim())
      .filter((addr): addr is string => !!addr && addr.toLowerCase() !== myEmail && addr.toLowerCase() !== senderEmail);
    setCcInput(Array.from(new Set(allAddrs)).join(', '));
  };

  const handleToggleRead = async () => {
    if (!detail) return;
    setTogglingRead(true);
    setErrorMsg('');
    try {
      const next = !detail.is_read;
      await apiFetch(`/mail/messages/${detail.id}/read`, {
        method: 'PATCH',
        body: JSON.stringify({ is_read: next }),
      });
      setDetail({ ...detail, is_read: next });
      setMessages((prev) => prev.map((m) => (m.id === detail.id ? { ...m, is_read: next } : m)));
      setBanner(next ? 'Marked as Read (synced with Outlook).' : 'Marked as Unread (synced with Outlook).');
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to update read status.');
    } finally {
      setTogglingRead(false);
    }
  };

  const handleDownloadAttachment = async (att: EmailAttachment) => {
    if (!detail) return;
    setErrorMsg('');
    try {
      const apiBase = import.meta.env.VITE_API_BASE_URL || '/api/v1';
      const token = getStoredToken();
      const resp = await fetch(`${apiBase}/mail/messages/${detail.id}/attachments/${att.id}/download`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) throw new Error(`Download failed (${resp.status})`);
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = att.name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Attachment download failed.');
    }
  };

  const handleSync = async () => {
    setSyncing(true);
    setErrorMsg('');
    try {
      const res = await apiFetch<{ new_messages: number; provider: string }>('/mail/sync', { method: 'POST' });
      setBanner(`Synced via ${res.provider} (${res.new_messages} new messages).`);
      await loadList();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Mailbox sync failed.');
    } finally {
      setSyncing(false);
    }
  };

  const handleGenerateReply = async () => {
    if (!detail) return;
    setGenerating(true);
    setBanner('');
    setErrorMsg('');
    setOutlookWebLink('');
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
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to generate reply.');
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
    setBanner('Edits saved.');
    return updated;
  };

  const handleSaveToOutlook = async () => {
    if (!draft) return;
    setSavingOutlook(true);
    setErrorMsg('');
    try {
      if (draftText !== draft.edited_body) await handleSaveDraft();
      const res = await apiFetch<{ status: string; provider: string; web_link?: string }>(
        `/mail/drafts/${draft.id}/save-to-outlook`,
        {
          method: 'POST',
          body: JSON.stringify({ cc_emails: parsedCcList, reply_all: replyAll }),
        }
      );
      if (res.web_link) setOutlookWebLink(res.web_link);
      setBanner(
        res.provider === 'graph'
          ? `Saved directly to your Outlook Drafts folder (${replyAll ? 'Reply All' : 'Reply'})!`
          : 'Draft saved locally (mock mode).'
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Could not save draft to Outlook.');
    } finally {
      setSavingOutlook(false);
    }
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
    setErrorMsg('');
    try {
      const res = await apiFetch<{ status: string; delivery: { note?: string } }>(`/mail/drafts/${draft.id}/send`, {
        method: 'POST',
        body: JSON.stringify({
          approved_by_user: true,
          confirmation_token: draft.confirmation_token,
          cc_emails: parsedCcList,
          reply_all: replyAll,
        }),
      });
      setConfirmOpen(false);
      setDraft({ ...draft, status: 'sent' });
      setBanner(res.delivery?.note || 'Email approved and sent successfully (audit log recorded).');
      await loadList();
    } catch (err) {
      setConfirmOpen(false);
      setErrorMsg(err instanceof Error ? err.message : 'Failed to send email.');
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
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e2e2e4] bg-white px-5 py-3.5">
        <div className="flex items-center gap-3">
          <h1 className="text-base font-bold text-[#00150e]">Smart Inbox</h1>
          <div className="inline-flex rounded-full bg-[#f3f3f4] p-0.5 text-xs font-semibold">
            {(['inbox', 'sent'] as const).map((f) => (
              <button
                key={f}
                onClick={() => {
                  setFolder(f);
                  setSelectedId(null);
                }}
                className={`rounded-full px-3.5 py-1 capitalize transition ${
                  folder === f ? 'bg-[#e92435] text-white shadow-sm' : 'text-[#5d605f] hover:text-[#00150e]'
                }`}
              >
                {f === 'sent' ? 'Sent Items' : 'Inbox'}
              </button>
            ))}
          </div>
          {folder === 'inbox' && (
            <button
              onClick={() => setEscalationsOnly((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-semibold ${
                escalationsOnly ? 'border-[#ffc7cd] bg-[#fff2f3] text-[#b4192b]' : 'border-[#d4d6d5] text-[#4d504d] hover:bg-slate-50'
              }`}
            >
              <AlertTriangle className="h-3.5 w-3.5" /> Escalations
            </button>
          )}
          <label className="flex items-center gap-1.5 text-xs font-medium text-[#4d504d] cursor-pointer">
            <input
              type="checkbox"
              checked={hideAutomated}
              onChange={(e) => setHideAutomated(e.target.checked)}
              className="rounded border-[#b8bcba] accent-[#e92435]"
            />
            Hide automated
          </label>
        </div>

        <button
          onClick={handleSync}
          disabled={syncing}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435] transition"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} />
          Sync Mailbox
        </button>
      </div>

      {/* 2-pane split body */}
      <div className="flex flex-1 min-h-0 overflow-hidden">
        {/* List pane */}
        <div className="w-80 xl:w-96 shrink-0 border-r border-[#e2e2e4] bg-white overflow-y-auto scrollbar-thin divide-y divide-[#ececee]">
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
                    active ? 'bg-[#fff2f3]/75 border-l-3 border-l-[#e92435]' : 'hover:bg-[#f8f8f9]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className={`text-xs truncate flex items-center gap-1.5 ${!m.is_read ? 'font-bold text-[#00150e]' : 'font-medium text-[#4d504d]'}`}>
                      {!m.is_read && <span className="h-2 w-2 rounded-full bg-[#e92435] shrink-0" />}
                      <span className="truncate">
                        {m.folder === 'sent' ? `To: ${m.recipients[0]?.name || m.recipients[0]?.email || ''}` : m.sender_name || m.sender_email}
                      </span>
                    </span>
                    <StatusBadge value={m.priority} />
                  </div>
                  <p className={`text-xs truncate ${!m.is_read ? 'font-semibold text-[#00150e]' : 'text-[#4d504d]'}`}>
                    {m.subject}
                  </p>
                  <p className="text-[11px] text-[#666d6b] line-clamp-2 mt-1 leading-relaxed">{m.ai_summary}</p>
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
        <div className="flex-1 overflow-y-auto bg-[#f3f3f4] p-6 scrollbar-thin">
          {!detail ? (
            <div className="flex h-full flex-col items-center justify-center text-[#8d9290]">
              <Mail className="h-10 w-10 mb-2 opacity-40" />
              <p className="text-sm">Select an email to inspect AI intelligence and draft a reply.</p>
            </div>
          ) : (
            <div className="mx-auto max-w-4xl space-y-5">
              {errorMsg && (
                <div className="flex items-center gap-2 rounded-xl border border-[#ffc7cd] bg-[#fff2f3] px-4 py-2.5 text-xs font-medium text-[#b4192b]">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {errorMsg}
                </div>
              )}

              {banner && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
                  <span className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 shrink-0" />
                    {banner}
                  </span>
                  {outlookWebLink && (
                    <a
                      href={outlookWebLink}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-full bg-emerald-700 px-3 py-1 text-[11px] font-semibold text-white hover:bg-emerald-800"
                    >
                      Open in Outlook <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
              )}

              {/* Message Header Card */}
              <div className="rounded-2xl border border-[#e6e6e8] bg-white p-6 shadow-wx space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="space-y-1 min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge value={detail.priority} />
                      <StatusBadge value={detail.sentiment} />
                      {detail.is_escalation && <StatusBadge value="escalation" label="Escalation Alert" />}
                      <span className="text-[11px] text-[#666d6b] font-medium">Urgency {detail.urgency_score}/100</span>
                    </div>
                    <h2 className="text-lg font-bold text-[#00150e]">{detail.subject}</h2>
                    <p className="text-xs text-[#666d6b]">
                      From <span className="font-semibold text-[#00150e]">{detail.sender_name}</span> &lt;{detail.sender_email}&gt; •{' '}
                      {new Date(detail.received_at).toLocaleString()}
                    </p>
                    {detail.cc && detail.cc.length > 0 && (
                      <p className="text-[11px] text-[#666d6b]">
                        CC: {detail.cc.map((c) => c.name || c.email).join(', ')}
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <button
                      onClick={handleToggleRead}
                      disabled={togglingRead}
                      className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] px-3 py-1.5 text-[11px] font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435] transition"
                    >
                      {detail.is_read ? <MailOpen className="h-3.5 w-3.5" /> : <MailCheck className="h-3.5 w-3.5" />}
                      {detail.is_read ? 'Mark Unread' : 'Mark Read'}
                    </button>
                    <button
                      onClick={() => setShowRaw((v) => !v)}
                      className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] px-3 py-1.5 text-[11px] font-semibold text-[#4d504d] hover:bg-slate-50"
                    >
                      <Eye className="h-3.5 w-3.5" /> {showRaw ? 'Cleaned' : 'Raw'}
                    </button>
                  </div>
                </div>

                {/* Attachments Strip */}
                {(loadingAtt || attachments.length > 0) && (
                  <div className="rounded-xl border border-[#e2e2e4] bg-[#f8f8f9] px-4 py-3 space-y-2">
                    <p className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-[#4d504d]">
                      <Paperclip className="h-3.5 w-3.5 text-[#9744cc]" />
                      {loadingAtt ? 'Checking attachments...' : `Attachments (${attachments.length})`}
                    </p>
                    {attachments.length > 0 && (
                      <div className="flex flex-wrap gap-2">
                        {attachments.map((att) => (
                          <button
                            key={att.id}
                            onClick={() => handleDownloadAttachment(att)}
                            className="inline-flex items-center gap-2 rounded-full border border-[#d4d6d5] bg-white px-3 py-1.5 text-xs font-medium text-[#00150e] hover:border-[#e92435] hover:text-[#e92435] transition"
                          >
                            <Paperclip className="h-3 w-3 text-[#666d6b]" />
                            <span className="max-w-[200px] truncate">{att.name}</span>
                            <span className="text-[10px] text-[#8d9290]">{formatBytes(att.size)}</span>
                            <Download className="h-3 w-3" />
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* AI Summary Strip */}
                <div className="rounded-xl border border-[#dec5f3] bg-[#f6edfc]/75 p-4 space-y-2">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-[#6b39bd]">
                    <Sparkles className="h-3.5 w-3.5" /> AI Email Intelligence Summary
                  </div>
                  <p className="text-xs text-[#2f3230] leading-relaxed">{detail.ai_summary}</p>
                  {detail.action_items.length > 0 && (
                    <div className="pt-1">
                      <p className="text-[11px] font-semibold text-[#6b39bd] mb-1">Extracted Action Items:</p>
                      <ul className="list-disc pl-4 space-y-0.5 text-xs text-[#4d504d]">
                        {detail.action_items.map((ai, i) => (
                          <li key={i}>{ai}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {/* Body */}
                <div className="rounded-xl border border-[#ececee] bg-[#f8f8f9] p-4 text-xs leading-relaxed text-[#00150e] whitespace-pre-wrap">
                  {showRaw ? detail.body_raw : detail.body_cleaned}
                </div>
                {!showRaw && detail.stripped_sections.length > 0 && (
                  <p className="text-[11px] text-[#8d9290]">
                    Auto-cleaned for AI analysis: excluded {detail.stripped_sections.join(', ').replace(/_/g, ' ')}.
                  </p>
                )}

                {/* Thread Context */}
                {detail.thread.length > 1 && (
                  <div className="border-t border-[#ececee] pt-3">
                    <p className="text-[11px] font-bold uppercase tracking-wide text-[#8d9290] mb-2">
                      Conversation History ({detail.thread.length} messages)
                    </p>
                    <div className="space-y-2">
                      {detail.thread.map((t) => (
                        <div key={t.id} className="rounded-lg border border-[#ececee] bg-white px-3 py-2 text-[11px]">
                          <div className="flex justify-between text-[#666d6b] mb-0.5">
                            <span className="font-semibold text-[#00150e]">{t.sender_name || t.sender_email}</span>
                            <span>{new Date(t.received_at).toLocaleDateString()}</span>
                          </div>
                          <p className="text-[#5d605f] line-clamp-2">{t.body_cleaned}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Automated notice */}
              {detail.folder === 'inbox' && detail.is_automated && (
                <div className="rounded-2xl border border-[#e2e2e4] bg-[#f8f8f9] px-5 py-4 text-xs text-[#5d605f]">
                  <strong className="text-[#00150e]">Automated notification:</strong> Reply drafting is disabled for automated / no-reply senders ({detail.sender_email}).
                </div>
              )}

              {/* Smart Response Generator */}
              {detail.folder === 'inbox' && !detail.is_automated && (
                <div className="rounded-2xl border border-[#e6e6e8] bg-white p-6 shadow-wx space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-[#e92435] text-white">
                        <Wand2 className="h-4 w-4" />
                      </div>
                      <div>
                        <h3 className="text-sm font-bold text-[#00150e]">Smart Response Generator</h3>
                        <p className="text-[11px] text-[#666d6b]">Reply, Reply-All, CC &amp; Save directly to Outlook Drafts</p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {/* Reply / Reply All toggle */}
                      <div className="inline-flex rounded-full bg-[#f3f3f4] p-0.5 text-[11px] font-semibold">
                        <button
                          onClick={() => applyReplyMode(false)}
                          className={`inline-flex items-center gap-1 rounded-full px-3 py-1 transition ${
                            !replyAll ? 'bg-[#2f3230] text-white' : 'text-[#5d605f]'
                          }`}
                        >
                          <Reply className="h-3 w-3" /> Reply
                        </button>
                        <button
                          onClick={() => applyReplyMode(true)}
                          className={`inline-flex items-center gap-1 rounded-full px-3 py-1 transition ${
                            replyAll ? 'bg-[#2f3230] text-white' : 'text-[#5d605f]'
                          }`}
                        >
                          <ReplyAll className="h-3 w-3" /> Reply All
                        </button>
                      </div>

                      <select
                        value={selectedProfileId}
                        onChange={(e) => setSelectedProfileId(e.target.value)}
                        className="rounded-full border border-[#d4d6d5] bg-[#f8f8f9] px-3 py-1.5 text-xs font-medium text-[#4d504d]"
                      >
                        {profiles.map((p) => (
                          <option key={p.id} value={p.id}>
                            Profile: {p.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* CC input */}
                  <div className="flex items-center gap-2 text-xs">
                    <span className="font-semibold text-[#666d6b] shrink-0">CC:</span>
                    <input
                      value={ccInput}
                      onChange={(e) => setCcInput(e.target.value)}
                      placeholder="Optional CC emails (comma-separated) — auto-filled when Reply All is selected"
                      className="flex-1 rounded-full border border-[#d4d6d5] px-3.5 py-1.5 text-xs focus:border-[#e92435] focus:outline-none"
                    />
                  </div>

                  {/* Tone chips */}
                  <div className="flex flex-wrap items-center gap-2">
                    {TONES.map((t) => (
                      <button
                        key={t.key}
                        onClick={() => setTone(t.key)}
                        className={`rounded-full px-3.5 py-1.5 text-xs font-semibold border transition ${
                          tone === t.key
                            ? 'border-[#e92435] bg-[#e92435] text-white shadow-sm'
                            : 'border-[#d4d6d5] bg-white text-[#4d504d] hover:border-[#e92435]'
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
                      className="flex-1 min-w-[240px] rounded-full border border-[#d4d6d5] px-4 py-2 text-xs focus:border-[#e92435] focus:outline-none"
                    />
                    <button
                      onClick={handleGenerateReply}
                      disabled={generating}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#e92435] px-5 py-2 text-xs font-semibold text-white hover:bg-[#dd1f36] disabled:opacity-60 shadow-sm"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      {generating ? 'Drafting...' : 'Generate Reply'}
                    </button>
                  </div>

                  {/* Draft Editor */}
                  {draft && (
                    <div className="space-y-3 pt-2 border-t border-[#ececee]">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                        <span className="font-medium text-[#666d6b]">
                          Purpose: <span className="text-[#00150e] font-semibold">{draft.purpose}</span>
                        </span>
                        <div className="flex items-center gap-2">
                          <StatusBadge value={draft.status} />
                          <button
                            onClick={() => setShowPipeline((v) => !v)}
                            className="text-[#9744cc] font-semibold hover:underline"
                          >
                            {showPipeline ? 'Hide' : 'View'} 8-step AI pipeline
                          </button>
                        </div>
                      </div>

                      {showPipeline && (
                        <div className="grid sm:grid-cols-2 gap-2 rounded-xl bg-[#f8f8f9] border border-[#e2e2e4] p-3">
                          {draft.pipeline_trace.map((st) => (
                            <div key={st.step} className="text-[11px] leading-snug">
                              <span className="font-semibold text-[#e92435]">
                                {st.step}. {st.name}:
                              </span>{' '}
                              <span className="text-[#5d605f]">{st.detail}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      <textarea
                        rows={9}
                        value={draftText}
                        onChange={(e) => setDraftText(e.target.value)}
                        disabled={draft.status === 'sent'}
                        className="w-full rounded-xl border border-[#d4d6d5] p-3.5 text-xs leading-relaxed text-[#00150e] focus:border-[#e92435] focus:outline-none disabled:bg-[#f3f3f4]"
                      />

                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex flex-wrap items-center gap-2">
                          {draft.status !== 'sent' && (
                            <>
                              <button
                                onClick={handleSaveDraft}
                                className="rounded-full border border-[#d4d6d5] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#4d504d] hover:bg-slate-50"
                              >
                                Save Edits
                              </button>
                              <button
                                onClick={handleSaveToOutlook}
                                disabled={savingOutlook}
                                className="inline-flex items-center gap-1.5 rounded-full border border-[#9744cc]/50 bg-[#f6edfc] px-3.5 py-1.5 text-xs font-semibold text-[#6b39bd] hover:bg-[#9744cc] hover:text-white transition disabled:opacity-60"
                              >
                                <Save className="h-3.5 w-3.5" />
                                {savingOutlook ? 'Saving...' : 'Save to Outlook Drafts'}
                              </button>
                              <button
                                onClick={openApprovalModal}
                                className="inline-flex items-center gap-1.5 rounded-full bg-emerald-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                              >
                                <Send className="h-3.5 w-3.5" /> Review &amp; Approve Send
                              </button>
                            </>
                          )}
                        </div>
                        <span className="text-[11px] text-[#8d9290]">Explicit approval required before sending</span>
                      </div>

                      {/* Feedback loop */}
                      <div className="rounded-xl border border-[#ececee] bg-[#f8f8f9] p-3.5 flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-2">
                          <ThumbsUp className="h-3.5 w-3.5 text-[#e92435]" />
                          <span className="text-xs font-medium text-[#4d504d]">Rate reply to refine your AI style:</span>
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
                            className="flex-1 rounded-full border border-[#d4d6d5] bg-white px-3 py-1 text-xs"
                          />
                          <button
                            onClick={handleFeedback}
                            className="rounded-full bg-[#2f3230] px-3.5 py-1 text-xs font-semibold text-white hover:bg-black"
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
        ccList={parsedCcList}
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
