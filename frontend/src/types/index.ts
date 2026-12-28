export type PageKey =
  | 'dashboard'
  | 'inbox'
  | 'intelligence'
  | 'style'
  | 'training'
  | 'followups'
  | 'commitments'
  | 'briefing'
  | 'search'
  | 'admin';

export interface UserInfo {
  id: string;
  email: string;
  full_name: string;
  job_title: string;
  department: string;
  role: 'admin' | 'manager' | 'member';
  mailbox_provider?: string;
  last_synced_at?: string | null;
}

export interface EmailAttachment {
  id: string;
  name: string;
  content_type: string;
  size: number;
  is_inline?: boolean;
}

export interface EmailSummary {
  id: string;
  conversation_id: string;
  folder: 'inbox' | 'sent';
  subject: string;
  sender_name: string;
  sender_email: string;
  recipients: Array<{ name: string; email: string }>;
  cc?: Array<{ name: string; email: string }>;
  received_at: string;
  is_read: boolean;
  is_automated: boolean;
  priority: 'critical' | 'high' | 'normal' | 'low';
  category: string;
  sentiment: string;
  intent: string;
  urgency_score: number;
  ai_summary: string;
  requires_reply: boolean;
  awaiting_response: boolean;
  is_escalation: boolean;
  action_items: string[];
}

export interface ResponseDraft {
  id: string;
  email_id: string;
  writing_profile_id: string | null;
  tone: string;
  purpose: string;
  generated_body: string;
  edited_body: string;
  pipeline_trace: Array<{ step: number; name: string; detail: string }>;
  status: string;
  confirmation_token: string;
  approved_at?: string | null;
  sent_at?: string | null;
  created_at: string;
  engine_used?: string;
}

export interface EmailDetail extends EmailSummary {
  body_raw: string;
  body_cleaned: string;
  stripped_sections: string[];
  thread: Array<EmailSummary & { body_cleaned: string }>;
  linked_commitments: Array<{ id: string; title: string; direction: string; status: string; due_date: string | null }>;
  linked_follow_ups: Array<{ id: string; reason: string; status: string; due_date: string }>;
  drafts: ResponseDraft[];
}

export interface WritingProfile {
  id: string;
  name: string;
  description: string;
  is_default: boolean;
  preferred_tone: string;
  formality_score: number;
  conversational_score: number;
  directness_score: number;
  diplomatic_score: number;
  avg_sentence_length: number;
  avg_paragraphs: number;
  greeting_patterns: string[];
  closing_patterns: string[];
  frequent_phrases: string[];
  vocabulary_prefs: string[];
  phrases_to_use: string[];
  phrases_to_avoid: string[];
  writing_instructions: string;
  style_summary: string;
  sample_count: number;
  last_trained_at: string | null;
}

export interface StyleSample {
  id: string;
  profile_id: string | null;
  source: string;
  source_email_id: string | null;
  title: string;
  raw_content: string;
  cleaned_content: string;
  excluded_reason: string;
  included_in_training: boolean;
  created_at: string;
}

export interface FollowUpItem {
  id: string;
  email_id: string | null;
  contact_name: string;
  contact_email: string;
  subject: string;
  reason: string;
  due_date: string;
  is_overdue: boolean;
  status: string;
  priority: string;
  suggested_draft: string;
  notes: string;
}

export interface CommitmentItem {
  id: string;
  email_id: string | null;
  title: string;
  direction: 'made_by_me' | 'owed_to_me' | 'approval_pending';
  counterparty_name: string;
  counterparty_email: string;
  due_date: string | null;
  status: string;
  evidence_snippet: string;
  notes: string;
}

export interface DailyBriefingData {
  id: string;
  briefing_date: string;
  headline: string;
  executive_summary: string;
  highlights: Array<{ type: string; title: string; sender: string; summary: string; email_id?: string | null }>;
  actions: string[];
  metrics: Record<string, number>;
  created_at: string;
}

export interface DashboardSummary {
  kpis: {
    total_emails: number;
    important_emails: number;
    pending_responses: number;
    follow_ups_due: number;
    overdue_follow_ups: number;
    open_commitments: number;
    escalations: number;
  };
  category_breakdown: Array<{ name: string; count: number }>;
  priority_breakdown: Array<{ name: string; count: number }>;
  briefing: DailyBriefingData;
  urgent_emails: Array<{
    id: string;
    subject: string;
    sender_name: string;
    priority: string;
    urgency_score: number;
    is_escalation: boolean;
    ai_summary: string;
    received_at: string;
  }>;
}
