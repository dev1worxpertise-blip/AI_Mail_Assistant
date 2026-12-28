import React, { useState } from 'react';
import { Lock, ShieldCheck } from 'lucide-react';
import { Layout } from './components/Layout';
import { WorxpertiseLogo } from './components/WorxpertiseLogo';
import { useAuth } from './context/AuthContext';
import { AdminPage } from './pages/AdminPage';
import { CommitmentTrackerPage } from './pages/CommitmentTrackerPage';
import { DailyBriefingPage } from './pages/DailyBriefingPage';
import { DashboardPage } from './pages/DashboardPage';
import { EmailIntelligencePage } from './pages/EmailIntelligencePage';
import { FollowUpManagerPage } from './pages/FollowUpManagerPage';
import { SearchAssistantPage } from './pages/SearchAssistantPage';
import { SmartInboxPage } from './pages/SmartInboxPage';
import { TrainingCentrePage } from './pages/TrainingCentrePage';
import { WritingStylePage } from './pages/WritingStylePage';
import type { PageKey } from './types';

export const App: React.FC = () => {
  const { user, loading, config, authError, demoUsers, loginDemo, loginMicrosoft } = useAuth();
  const [page, setPage] = useState<PageKey>('dashboard');
  const [focusedEmailId, setFocusedEmailId] = useState<string | null>(null);
  const [badges, setBadges] = useState({ escalations: 0, followUps: 0, pending: 0 });

  const navigate = (nextPage: PageKey, emailId?: string) => {
    setFocusedEmailId(emailId || null);
    setPage(nextPage);
  };

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#f3f3f4] text-[#4d504d]">
        <div className="flex flex-col items-center space-y-3">
          <WorxpertiseLogo variant="light" subtitle="AI Mail Assistant" />
          <p className="text-xs font-medium text-[#666d6b]">Initializing secure Exchange Online workspace...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#f3f3f4] p-6">
        <div className="max-w-md w-full rounded-2xl border border-[#e2e2e4] bg-white p-9 shadow-wx space-y-6">
          <div className="flex flex-col items-center text-center space-y-3">
            <WorxpertiseLogo variant="light" subtitle="Enterprise AI Mail Assistant" />
            <p className="text-xs text-[#5d605f] leading-relaxed pt-1">
              AI-first email intelligence, personal writing style learning, and executive briefing — securely integrated with{' '}
              <span className="font-semibold text-[#9744cc]">Microsoft 365 / Exchange Online</span>.
            </p>
          </div>

          {authError && (
            <div className="rounded-xl border border-[#ffc7cd] bg-[#fff2f3] px-3.5 py-2.5 text-xs text-[#b4192b]">
              {authError}
            </div>
          )}

          {config?.entra_configured ? (
            <button
              onClick={loginMicrosoft}
              className="w-full flex items-center justify-center gap-2.5 rounded-full bg-[#e92435] px-5 py-3 text-sm font-semibold text-white hover:bg-[#dd1f36] transition shadow-md shadow-[#e92435]/25"
            >
              <ShieldCheck className="h-4.5 w-4.5" />
              Sign in with Microsoft 365
            </button>
          ) : (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-800">
              Microsoft Entra ID credentials are not configured yet. Add <code className="font-mono">ENTRA_TENANT_ID</code>,{' '}
              <code className="font-mono">ENTRA_CLIENT_ID</code>, and <code className="font-mono">ENTRA_CLIENT_SECRET</code> to{' '}
              <code className="font-mono">backend/.env</code> to enable live Exchange Online sign-in.
            </div>
          )}

          {config?.allow_demo_auth && demoUsers.length > 0 && (
            <div className="space-y-2.5 border-t border-[#ececee] pt-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-[#666d6b] text-center">
                Or continue with local demo mailbox
              </p>
              <div className="grid gap-2">
                {demoUsers.map((du) => (
                  <button
                    key={du.id}
                    onClick={() => loginDemo(du.email)}
                    className="w-full rounded-xl border border-[#e2e2e4] bg-[#f8f8f9] px-3.5 py-2.5 text-left text-xs hover:border-[#e92435] hover:bg-white transition"
                  >
                    <p className="font-semibold text-[#00150e]">{du.full_name}</p>
                    <p className="text-[11px] text-[#666d6b]">{du.email} • {du.job_title}</p>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="flex items-center justify-center gap-1.5 text-[11px] text-[#666d6b]">
            <Lock className="h-3 w-3 text-[#e92435]" /> Least-privilege access • Explicit approval before sending
          </div>
        </div>
      </div>
    );
  }

  return (
    <Layout activePage={page} onNavigate={navigate} badges={badges}>
      {page === 'dashboard' && <DashboardPage onNavigate={navigate} onBadgesUpdate={setBadges} />}
      {page === 'inbox' && <SmartInboxPage initialEmailId={focusedEmailId} />}
      {page === 'intelligence' && <EmailIntelligencePage onOpenEmail={navigate} />}
      {page === 'style' && <WritingStylePage onNavigate={navigate} />}
      {page === 'training' && <TrainingCentrePage />}
      {page === 'followups' && <FollowUpManagerPage />}
      {page === 'commitments' && <CommitmentTrackerPage />}
      {page === 'briefing' && <DailyBriefingPage onOpenEmail={navigate} />}
      {page === 'search' && <SearchAssistantPage onOpenEmail={navigate} />}
      {page === 'admin' && <AdminPage />}
    </Layout>
  );
};

export default App;
