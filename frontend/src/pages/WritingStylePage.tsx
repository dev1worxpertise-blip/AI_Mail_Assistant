import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  Brain,
  CheckCircle2,
  Edit3,
  Feather,
  FolderOpen,
  Play,
  Plus,
  RefreshCw,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import { StyleMetricBars } from '../components/StyleRadarBars';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { PageKey, WritingProfile } from '../types';

interface AnalysisReport {
  analyzed_count: number;
  excluded_count: number;
  excluded_items: Array<{ title: string; reason: string }>;
  paragraph_structure: string;
  style_summary: string;
}

export const WritingStylePage: React.FC<{ onNavigate: (p: PageKey) => void }> = ({ onNavigate }) => {
  const { user } = useAuth();
  const [profiles, setProfiles] = useState<WritingProfile[]>([]);
  const [selected, setSelected] = useState<WritingProfile | null>(null);
  const [busy, setBusy] = useState('');
  const [notice, setNotice] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  // Active modals — guarantees every button opens immediately above the fold!
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [previewModalOpen, setPreviewModalOpen] = useState(false);
  const [reportModalOpen, setReportModalOpen] = useState(false);

  const [analysisPreview, setAnalysisPreview] = useState<AnalysisReport | null>(null);

  const [editForm, setEditForm] = useState({
    name: '',
    preferred_tone: 'professional',
    formality_score: 70,
    directness_score: 65,
    greeting_patterns: 'Hi [Name],',
    closing_patterns: 'Regards,',
    phrases_to_use: '',
    phrases_to_avoid: '',
    writing_instructions: '',
  });

  // Preview response
  const [previewTone, setPreviewTone] = useState('professional');
  const [previewPrompt, setPreviewPrompt] = useState(
    'Hi, can you confirm whether the Q1 infrastructure migration checklist will be signed off by Thursday and share any open budget risks?'
  );
  const [previewOutput, setPreviewOutput] = useState('');
  const [previewEngine, setPreviewEngine] = useState('');

  // New profile inline
  const [newName, setNewName] = useState('');

  const syncFormFromProfile = (p: WritingProfile) => {
    setEditForm({
      name: p.name,
      preferred_tone: p.preferred_tone,
      formality_score: p.formality_score,
      directness_score: p.directness_score,
      greeting_patterns: p.greeting_patterns.join(', '),
      closing_patterns: p.closing_patterns.join(', '),
      phrases_to_use: p.phrases_to_use.join(', '),
      phrases_to_avoid: p.phrases_to_avoid.join(', '),
      writing_instructions: p.writing_instructions,
    });
  };

  const loadProfiles = useCallback(async (keepId?: string) => {
    try {
      const list = await apiFetch<WritingProfile[]>('/writing-style/profiles');
      setProfiles(list);
      const chosen = list.find((p) => p.id === (keepId || selected?.id)) || list.find((p) => p.is_default) || list[0] || null;
      setSelected(chosen);
      if (chosen) syncFormFromProfile(chosen);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load writing profiles.');
    }
  }, [selected?.id]);

  useEffect(() => {
    setSelected(null);
    setAnalysisPreview(null);
    setPreviewOutput('');
    setNotice('');
    setErrorMsg('');
    loadProfiles();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id]);

  const runAnalyseSent = async () => {
    setBusy('analyse');
    setErrorMsg('');
    try {
      const report = await apiFetch<AnalysisReport>('/writing-style/analyse-sent', { method: 'POST' });
      setAnalysisPreview(report);
      setReportModalOpen(true);
      setNotice(`Analysed ${report.analyzed_count} Sent Items (${report.excluded_count} automated/short items excluded).`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to analyse Sent Items.');
    } finally {
      setBusy('');
    }
  };

  const runTrain = async (endpoint: '/writing-style/train' | '/writing-style/relearn', label: string) => {
    if (!selected) return;
    setBusy(label);
    setErrorMsg('');
    try {
      const res = await apiFetch<{ profile: WritingProfile; report: AnalysisReport }>(endpoint, {
        method: 'POST',
        body: JSON.stringify({ profile_id: selected.id, include_samples: true }),
      });
      setSelected(res.profile);
      syncFormFromProfile(res.profile);
      setAnalysisPreview(res.report);
      await loadProfiles(res.profile.id);
      setNotice(`${label} complete — updated '${res.profile.name}' from ${res.profile.sample_count} cleaned emails.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : `${label} failed.`);
    } finally {
      setBusy('');
    }
  };

  const openEditModal = () => {
    if (!selected) return;
    setErrorMsg('');
    syncFormFromProfile(selected);
    setEditModalOpen(true);
  };

  const savePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setBusy('save');
    setErrorMsg('');
    try {
      const updated = await apiFetch<WritingProfile>(`/writing-style/profiles/${selected.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          name: editForm.name.trim() || selected.name,
          preferred_tone: editForm.preferred_tone,
          formality_score: Number(editForm.formality_score),
          directness_score: Number(editForm.directness_score),
          greeting_patterns: editForm.greeting_patterns.split(',').map((s) => s.trim()).filter(Boolean),
          closing_patterns: editForm.closing_patterns.split(',').map((s) => s.trim()).filter(Boolean),
          phrases_to_use: editForm.phrases_to_use.split(',').map((s) => s.trim()).filter(Boolean),
          phrases_to_avoid: editForm.phrases_to_avoid.split(',').map((s) => s.trim()).filter(Boolean),
          writing_instructions: editForm.writing_instructions,
        }),
      });
      setSelected(updated);
      syncFormFromProfile(updated);
      setEditModalOpen(false);
      await loadProfiles(updated.id);
      setNotice(`Saved manual writing preferences for '${updated.name}'.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to save writing preferences.');
    } finally {
      setBusy('');
    }
  };

  const generatePreview = async (toneOverride?: string) => {
    if (!selected) return;
    setBusy('preview');
    setErrorMsg('');
    try {
      const res = await apiFetch<{ preview_body: string; engine_used?: string }>('/writing-style/preview', {
        method: 'POST',
        body: JSON.stringify({
          profile_id: selected.id,
          tone: toneOverride || previewTone,
          sample_prompt: previewPrompt,
        }),
      });
      setPreviewOutput(res.preview_body);
      setPreviewEngine(res.engine_used || '');
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to generate preview response.');
    } finally {
      setBusy('');
    }
  };

  const openPreviewModal = async () => {
    if (!selected) return;
    setPreviewTone(selected.preferred_tone || 'professional');
    setPreviewModalOpen(true);
    await generatePreview(selected.preferred_tone || 'professional');
  };

  const createProfile = async () => {
    if (!newName.trim()) return;
    setErrorMsg('');
    try {
      const created = await apiFetch<WritingProfile>('/writing-style/profiles', {
        method: 'POST',
        body: JSON.stringify({ name: newName.trim(), description: 'Custom user writing style profile.' }),
      });
      setNewName('');
      await loadProfiles(created.id);
      setNotice(`Created profile '${created.name}'.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to create profile.');
    }
  };

  const deleteProfile = async (p: WritingProfile) => {
    if (p.is_default) return;
    setErrorMsg('');
    try {
      await apiFetch(`/writing-style/profiles/${p.id}`, { method: 'DELETE' });
      await loadProfiles();
      setNotice(`Deleted profile '${p.name}'.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to delete profile.');
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-6 py-7 space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-[#00150e] flex items-center gap-2">
            <Feather className="h-5 w-5 text-[#e92435]" /> Personal Writing Style Intelligence
          </h1>
          <p className="text-xs text-[#666d6b] mt-0.5">
            Automatically learned from <span className="font-semibold text-[#00150e]">{user?.full_name}</span>&apos;s cleaned Sent Items. Strictly isolated per user.
          </p>
        </div>

        {/* All 6 Required Controls */}
        <div className="flex flex-wrap gap-2">
          <button
            onClick={runAnalyseSent}
            disabled={!!busy}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435] shadow-sm transition disabled:opacity-60"
          >
            <Sparkles className={`h-3.5 w-3.5 text-[#9744cc] ${busy === 'analyse' ? 'animate-spin' : ''}`} />
            {busy === 'analyse' ? 'Analysing...' : 'Analyse Sent Emails'}
          </button>
          <button
            onClick={() => runTrain('/writing-style/train', 'Train My AI')}
            disabled={!!busy || !selected}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#e92435] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#dd1f36] shadow-sm transition disabled:opacity-60"
          >
            <Brain className="h-3.5 w-3.5" />
            {busy === 'Train My AI' ? 'Training...' : 'Train My AI'}
          </button>
          <button
            onClick={openEditModal}
            disabled={!selected}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435] shadow-sm transition disabled:opacity-60"
          >
            <Edit3 className="h-3.5 w-3.5" /> Edit Writing Preferences
          </button>
          <button
            onClick={() => onNavigate('training')}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#d4d6d5] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#4d504d] hover:border-[#e92435] hover:text-[#e92435] shadow-sm transition"
          >
            <FolderOpen className="h-3.5 w-3.5" /> Manage Sample Emails
          </button>
          <button
            onClick={openPreviewModal}
            disabled={!!busy || !selected}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#9744cc]/40 bg-[#f6edfc] px-3.5 py-1.5 text-xs font-semibold text-[#6b39bd] hover:bg-[#9744cc] hover:text-white shadow-sm transition disabled:opacity-60"
          >
            <Play className="h-3.5 w-3.5" /> Preview Generated Responses
          </button>
          <button
            onClick={() => runTrain('/writing-style/relearn', 'Relearn Writing Style')}
            disabled={!!busy || !selected}
            className="inline-flex items-center gap-1.5 rounded-full bg-[#2f3230] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-black shadow-sm transition disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busy === 'Relearn Writing Style' ? 'animate-spin' : ''}`} />
            {busy === 'Relearn Writing Style' ? 'Relearning...' : 'Relearn Writing Style'}
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-[#ffc7cd] bg-[#fff2f3] px-4 py-2.5 text-xs font-medium text-[#b4192b]">
          <span className="flex items-center gap-2"><AlertCircle className="h-4 w-4 shrink-0" /> {errorMsg}</span>
          <button onClick={() => setErrorMsg('')}><X className="h-3.5 w-3.5" /></button>
        </div>
      )}

      {notice && (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <span className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 shrink-0" /> {notice}</span>
          <button onClick={() => setNotice('')}><X className="h-3.5 w-3.5" /></button>
        </div>
      )}

      <div className="grid lg:grid-cols-4 gap-6">
        {/* Saved profiles column */}
        <div className="rounded-2xl border border-[#e6e6e8] bg-white p-4 shadow-wx space-y-3 h-fit">
          <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-[#666d6b]">Saved Writing Profiles</p>
          <div className="space-y-2">
            {profiles.map((p) => (
              <div
                key={p.id}
                onClick={() => {
                  setSelected(p);
                  syncFormFromProfile(p);
                }}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    setSelected(p);
                    syncFormFromProfile(p);
                  }
                }}
                className={`w-full cursor-pointer rounded-xl border p-3 text-left transition ${
                  selected?.id === p.id
                    ? 'border-[#e92435] bg-[#fff2f3]/60'
                    : 'border-[#e6e6e8] hover:border-[#b8bcba] hover:bg-[#f8f8f9]'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#00150e] truncate">{p.name}</span>
                  <div className="flex items-center gap-1 shrink-0">
                    {p.is_default && (
                      <span className="rounded-full bg-[#e92435] px-2 py-0.5 text-[9px] font-bold text-white">DEFAULT</span>
                    )}
                    {!p.is_default && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteProfile(p);
                        }}
                        className="text-slate-400 hover:text-[#e92435]"
                        title="Delete profile"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
                <p className="text-[11px] text-[#666d6b] mt-1 line-clamp-2">{p.description}</p>
                <p className="text-[10px] text-[#8d9290] mt-1.5">{p.sample_count} emails analysed</p>
              </div>
            ))}
          </div>

          <div className="pt-2 border-t border-[#ececee] flex gap-1.5">
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && createProfile()}
              placeholder="New profile name..."
              className="flex-1 min-w-0 rounded-full border border-[#d4d6d5] px-3 py-1.5 text-xs focus:border-[#e92435] focus:outline-none"
            />
            <button
              onClick={createProfile}
              className="rounded-full bg-[#2f3230] px-2.5 py-1.5 text-white hover:bg-[#e92435] transition"
              title="Create writing profile"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {/* Profile Intelligence */}
        {selected && (
          <div className="lg:col-span-3 space-y-5">
            <div className="rounded-2xl border border-[#e6e6e8] bg-white p-6 shadow-wx space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-bold text-[#00150e]">{selected.name}</h2>
                  <p className="text-xs text-[#5d605f] mt-1 max-w-2xl leading-relaxed">{selected.style_summary}</p>
                </div>
                <div className="text-right text-xs text-[#666d6b]">
                  <p>Avg sentence: <strong className="text-[#00150e]">{selected.avg_sentence_length} words</strong></p>
                  <p>Avg structure: <strong className="text-[#00150e]">{selected.avg_paragraphs} paragraphs</strong></p>
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-6 pt-1">
                <StyleMetricBars
                  items={[
                    { label: 'Formality Level', value: selected.formality_score, colorClass: 'bg-[#e92435]' },
                    { label: 'Conversational Warmth', value: selected.conversational_score, colorClass: 'bg-[#9744cc]' },
                    { label: 'Directness', value: selected.directness_score, colorClass: 'bg-[#4d504d]' },
                    { label: 'Diplomatic Balance', value: selected.diplomatic_score, colorClass: 'bg-emerald-600' },
                  ]}
                />

                <div className="space-y-3 text-xs">
                  <div>
                    <p className="font-semibold text-[#4d504d] mb-1.5">Greeting Patterns</p>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.greeting_patterns.map((g) => (
                        <span key={g} className="rounded-full bg-[#fff2f3] border border-[#ffc7cd] px-2.5 py-0.5 font-medium text-[#b4192b]">{g}</span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="font-semibold text-[#4d504d] mb-1.5">Closing Patterns</p>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.closing_patterns.map((c) => (
                        <span key={c} className="rounded-full bg-[#f3f3f4] border border-[#d4d6d5] px-2.5 py-0.5 font-medium text-[#4d504d]">{c}</span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="font-semibold text-[#4d504d] mb-1.5">Frequently Used Expressions</p>
                    <div className="flex flex-wrap gap-1.5">
                      {(selected.frequent_phrases.length ? selected.frequent_phrases : ['No phrases detected yet']).map((ph) => (
                        <span key={ph} className="rounded-full border border-[#e2e2e4] px-2.5 py-0.5 text-[#5d605f]">{ph}</span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="font-semibold text-[#4d504d] mb-1.5">Vocabulary Preferences</p>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.vocabulary_prefs.slice(0, 10).map((v) => (
                        <span key={v} className="rounded-full bg-[#f6edfc] border border-[#dec5f3] px-2.5 py-0.5 text-[#6b39bd]">{v}</span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4 border-t border-[#ececee] pt-4 text-xs">
                <div>
                  <p className="font-semibold text-emerald-700 mb-1">Phrases to Use</p>
                  <p className="text-[#5d605f]">{selected.phrases_to_use.join(' • ') || 'None configured — click Edit Writing Preferences'}</p>
                </div>
                <div>
                  <p className="font-semibold text-[#e92435] mb-1">Phrases to Avoid</p>
                  <p className="text-[#5d605f]">{selected.phrases_to_avoid.join(' • ') || 'None configured — click Edit Writing Preferences'}</p>
                </div>
              </div>

              {selected.writing_instructions && (
                <div className="rounded-xl bg-[#f3f3f4] border border-[#e2e2e4] p-3.5 text-xs">
                  <p className="font-semibold text-[#4d504d] mb-0.5">Manual Writing Instructions</p>
                  <p className="text-[#5d605f]">{selected.writing_instructions}</p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* ===== MODAL 1: Edit Writing Preferences ===== */}
      {editModalOpen && selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
          <form
            onSubmit={savePreferences}
            className="w-full max-w-2xl rounded-2xl border border-[#e2e2e4] bg-white shadow-2xl overflow-hidden"
          >
            <div className="flex items-center justify-between border-b border-[#ececee] bg-[#f8f8f9] px-6 py-4">
              <div>
                <h3 className="text-sm font-bold text-[#00150e]">Edit Writing Preferences — {selected.name}</h3>
                <p className="text-[11px] text-[#666d6b]">Manually fine-tune how Worxpertise AI writes replies for this profile.</p>
              </div>
              <button type="button" onClick={() => setEditModalOpen(false)} className="rounded-full p-1.5 text-[#666d6b] hover:bg-slate-200">
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="p-6 space-y-4 text-xs max-h-[70vh] overflow-y-auto scrollbar-thin">
              <div className="grid sm:grid-cols-2 gap-4">
                <label className="space-y-1">
                  <span className="font-semibold text-[#4d504d]">Profile Name</span>
                  <input
                    value={editForm.name}
                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
                <label className="space-y-1">
                  <span className="font-semibold text-[#4d504d]">Preferred Default Tone</span>
                  <select
                    value={editForm.preferred_tone}
                    onChange={(e) => setEditForm({ ...editForm, preferred_tone: e.target.value })}
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  >
                    <option value="professional">Professional</option>
                    <option value="friendly">Friendly</option>
                    <option value="assertive">Assertive</option>
                    <option value="diplomatic">Diplomatic</option>
                    <option value="short_and_direct">Short and Direct</option>
                  </select>
                </label>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <label className="space-y-1">
                  <span className="font-semibold text-[#4d504d]">Formality Level ({editForm.formality_score}/100)</span>
                  <input
                    type="range" min={10} max={95} value={editForm.formality_score}
                    onChange={(e) => setEditForm({ ...editForm, formality_score: Number(e.target.value) })}
                    className="w-full accent-[#e92435]"
                  />
                </label>
                <label className="space-y-1">
                  <span className="font-semibold text-[#4d504d]">Directness ({editForm.directness_score}/100)</span>
                  <input
                    type="range" min={10} max={95} value={editForm.directness_score}
                    onChange={(e) => setEditForm({ ...editForm, directness_score: Number(e.target.value) })}
                    className="w-full accent-[#9744cc]"
                  />
                </label>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <label className="space-y-1">
                  <span className="font-semibold text-[#4d504d]">Greeting Patterns (comma-separated)</span>
                  <input
                    value={editForm.greeting_patterns}
                    onChange={(e) => setEditForm({ ...editForm, greeting_patterns: e.target.value })}
                    placeholder="Hi [Name], Dear [Name],"
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
                <label className="space-y-1">
                  <span className="font-semibold text-[#4d504d]">Closing Patterns (comma-separated)</span>
                  <input
                    value={editForm.closing_patterns}
                    onChange={(e) => setEditForm({ ...editForm, closing_patterns: e.target.value })}
                    placeholder="Regards, Best regards,"
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <label className="space-y-1">
                  <span className="font-semibold text-emerald-700">Phrases to Use (comma-separated)</span>
                  <input
                    value={editForm.phrases_to_use}
                    onChange={(e) => setEditForm({ ...editForm, phrases_to_use: e.target.value })}
                    placeholder="Going forward, As a next step"
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
                <label className="space-y-1">
                  <span className="font-semibold text-[#e92435]">Phrases to Avoid (comma-separated)</span>
                  <input
                    value={editForm.phrases_to_avoid}
                    onChange={(e) => setEditForm({ ...editForm, phrases_to_avoid: e.target.value })}
                    placeholder="Per my last email, Hope this finds you well"
                    className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                  />
                </label>
              </div>

              <label className="block space-y-1">
                <span className="font-semibold text-[#4d504d]">Custom Writing Instructions</span>
                <textarea
                  rows={3}
                  value={editForm.writing_instructions}
                  onChange={(e) => setEditForm({ ...editForm, writing_instructions: e.target.value })}
                  className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                />
              </label>
            </div>

            <div className="flex justify-end gap-2.5 border-t border-[#ececee] bg-[#f8f8f9] px-6 py-4">
              <button
                type="button"
                onClick={() => setEditModalOpen(false)}
                className="rounded-full border border-[#d4d6d5] bg-white px-4 py-2 text-xs font-semibold text-[#4d504d]"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={busy === 'save'}
                className="rounded-full bg-[#e92435] px-5 py-2 text-xs font-semibold text-white hover:bg-[#dd1f36] disabled:opacity-60"
              >
                {busy === 'save' ? 'Saving...' : 'Save Preferences'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* ===== MODAL 2: Preview Generated Responses ===== */}
      {previewModalOpen && selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-2xl rounded-2xl border border-[#e2e2e4] bg-white shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b border-[#ececee] bg-[#f8f8f9] px-6 py-4">
              <div>
                <h3 className="text-sm font-bold text-[#00150e]">Preview Generated Response — {selected.name}</h3>
                <p className="text-[11px] text-[#666d6b]">
                  Test how your writing profile responds across different tones {previewEngine ? `• ${previewEngine}` : ''}
                </p>
              </div>
              <button onClick={() => setPreviewModalOpen(false)} className="rounded-full p-1.5 text-[#666d6b] hover:bg-slate-200">
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="p-6 space-y-4 text-xs">
              <label className="block space-y-1">
                <span className="font-semibold text-[#4d504d]">Sample Incoming Email</span>
                <textarea
                  rows={2}
                  value={previewPrompt}
                  onChange={(e) => setPreviewPrompt(e.target.value)}
                  className="w-full rounded-lg border border-[#d4d6d5] px-3 py-2 focus:border-[#e92435] focus:outline-none"
                />
              </label>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-1.5">
                  {([
                    ['professional', 'Professional'],
                    ['friendly', 'Friendly'],
                    ['assertive', 'Assertive'],
                    ['diplomatic', 'Diplomatic'],
                    ['short_and_direct', 'Short & Direct'],
                  ] as const).map(([key, lbl]) => (
                    <button
                      key={key}
                      onClick={() => {
                        setPreviewTone(key);
                        generatePreview(key);
                      }}
                      className={`rounded-full px-3 py-1.5 text-[11px] font-semibold border transition ${
                        previewTone === key
                          ? 'border-[#e92435] bg-[#e92435] text-white'
                          : 'border-[#d4d6d5] bg-white text-[#4d504d] hover:border-[#e92435]'
                      }`}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>

                <button
                  onClick={() => generatePreview()}
                  disabled={busy === 'preview'}
                  className="rounded-full bg-[#2f3230] px-3.5 py-1.5 text-[11px] font-semibold text-white hover:bg-black"
                >
                  {busy === 'preview' ? 'Generating...' : 'Regenerate'}
                </button>
              </div>

              <div className="min-h-[160px] rounded-xl border border-[#e2e2e4] bg-[#f8f8f9] p-4 text-xs leading-relaxed text-[#00150e] whitespace-pre-wrap">
                {busy === 'preview' ? 'Generating preview in your personal style...' : previewOutput || 'Select a tone above to generate a preview.'}
              </div>
            </div>

            <div className="flex justify-end border-t border-[#ececee] bg-[#f8f8f9] px-6 py-4">
              <button
                onClick={() => setPreviewModalOpen(false)}
                className="rounded-full bg-[#e92435] px-5 py-2 text-xs font-semibold text-white hover:bg-[#dd1f36]"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ===== MODAL 3: Sent Items Cleaning & Analysis Report ===== */}
      {reportModalOpen && analysisPreview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-2xl rounded-2xl border border-[#e2e2e4] bg-white shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b border-[#ececee] bg-[#f8f8f9] px-6 py-4">
              <div>
                <h3 className="text-sm font-bold text-[#00150e]">Sent Items Analysis Report</h3>
                <p className="text-[11px] text-[#666d6b]">Signatures, quoted chains &amp; automated messages are excluded automatically.</p>
              </div>
              <button onClick={() => setReportModalOpen(false)} className="rounded-full p-1.5 text-[#666d6b] hover:bg-slate-200">
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="p-6 space-y-4 text-xs max-h-[65vh] overflow-y-auto scrollbar-thin">
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5">
                  <p className="text-xl font-bold text-emerald-700">{analysisPreview.analyzed_count}</p>
                  <p className="text-[11px] font-medium text-emerald-800">Clean Sent Items Analysed</p>
                </div>
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-3.5">
                  <p className="text-xl font-bold text-amber-700">{analysisPreview.excluded_count}</p>
                  <p className="text-[11px] font-medium text-amber-800">Automated / Short Excluded</p>
                </div>
              </div>

              <p className="text-[#4d504d] leading-relaxed">{analysisPreview.style_summary}</p>
              <p className="text-[#666d6b]"><strong>Paragraph structure:</strong> {analysisPreview.paragraph_structure}</p>

              {analysisPreview.excluded_items.length > 0 && (
                <div className="space-y-1.5 pt-2">
                  <p className="font-semibold text-[#4d504d]">Excluded Messages</p>
                  {analysisPreview.excluded_items.map((ex, i) => (
                    <div key={i} className="rounded-lg bg-amber-50 border border-amber-100 px-3 py-2 text-amber-900">
                      <strong>{ex.title}</strong> — {ex.reason}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="flex justify-end border-t border-[#ececee] bg-[#f8f8f9] px-6 py-4">
              <button
                onClick={() => setReportModalOpen(false)}
                className="rounded-full bg-[#e92435] px-5 py-2 text-xs font-semibold text-white hover:bg-[#dd1f36]"
              >
                Close Report
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
