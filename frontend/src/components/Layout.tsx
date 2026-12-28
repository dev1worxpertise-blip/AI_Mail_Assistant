import React from 'react';
import {
  BrainCircuit,
  CalendarCheck2,
  CheckSquare,
  Feather,
  Inbox,
  LayoutDashboard,
  Newspaper,
  Search,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import type { PageKey } from '../types';
import { WorxpertiseLogo } from './WorxpertiseLogo';

interface LayoutProps {
  activePage: PageKey;
  onNavigate: (page: PageKey) => void;
  badges?: { escalations?: number; followUps?: number; pending?: number };
  children: React.ReactNode;
}

const NAV_GROUPS: Array<{ label: string; items: Array<{ key: PageKey; title: string; icon: React.FC<{ className?: string }> }> }> = [
  {
    label: 'Workspace',
    items: [
      { key: 'dashboard', title: 'Dashboard', icon: LayoutDashboard },
      { key: 'inbox', title: 'Smart Inbox', icon: Inbox },
      { key: 'intelligence', title: 'Email Intelligence', icon: Sparkles },
      { key: 'briefing', title: 'Daily Briefing', icon: Newspaper },
      { key: 'search', title: 'Search Assistant', icon: Search },
    ],
  },
  {
    label: 'Writing AI',
    items: [
      { key: 'style', title: 'Writing Style', icon: Feather },
      { key: 'training', title: 'AI Training Centre', icon: BrainCircuit },
    ],
  },
  {
    label: 'Execution',
    items: [
      { key: 'followups', title: 'Follow-up Manager', icon: CalendarCheck2 },
      { key: 'commitments', title: 'Commitments', icon: CheckSquare },
    ],
  },
  {
    label: 'Governance',
    items: [
      { key: 'admin', title: 'Users & Access', icon: Users },
    ],
  },
];

export const Layout: React.FC<LayoutProps> = ({ activePage, onNavigate, badges, children }) => {
  const { user, demoUsers, config, loginDemo, loginMicrosoft, logout } = useAuth();

  const getBadge = (key: PageKey) => {
    if (key === 'inbox' && badges?.pending) return badges.pending;
    if (key === 'followups' && badges?.followUps) return badges.followUps;
    if (key === 'intelligence' && badges?.escalations) return badges.escalations;
    return 0;
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#f3f3f4] text-[#00150e]">
      {/* Worxpertise Charcoal Sidebar */}
      <aside className="flex w-64 shrink-0 flex-col bg-[#2f3230] text-[#e2e4e5] border-r border-[#3f4240] shadow-xl">
        {/* Authentic Worxpertise Brand Header */}
        <div className="px-5 py-5 border-b border-white/10 bg-[#262827]">
          <WorxpertiseLogo variant="dark" subtitle="AI Mail Assistant" />
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5 scrollbar-thin">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <p className="px-3 mb-1.5 text-[10px] font-bold uppercase tracking-[0.12em] text-[#a5aaa8]">
                {group.label}
              </p>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = activePage === item.key;
                  const badge = getBadge(item.key);
                  return (
                    <button
                      key={item.key}
                      onClick={() => onNavigate(item.key)}
                      className={`w-full flex items-center justify-between rounded-full px-3.5 py-2 text-[12.5px] font-medium transition-all ${
                        active
                          ? 'bg-[#e92435] text-white shadow-md shadow-[#e92435]/25'
                          : 'text-[#d3d6d5] hover:bg-white/10 hover:text-white'
                      }`}
                    >
                      <span className="flex items-center gap-2.5 truncate">
                        <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-white' : 'text-[#a5aaa8]'}`} />
                        <span className="truncate">{item.title}</span>
                      </span>
                      {badge > 0 && (
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            active
                              ? 'bg-white text-[#e92435]'
                              : 'bg-[#9744cc]/30 text-[#e7c9ff] border border-[#9744cc]/40'
                          }`}
                        >
                          {badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Connection + User Footer */}
        <div className="border-t border-white/10 p-3.5 space-y-3 bg-[#262827]">
          <div className="flex items-center gap-2 rounded-xl bg-black/30 px-3 py-2 text-[11px] border border-white/10">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
            <div className="min-w-0">
              <p className="font-semibold text-white truncate">
                {user?.mailbox_provider === 'graph' ? 'Exchange Online (Graph)' : 'Mock Exchange Mode'}
              </p>
              <p className="text-[10px] text-[#b4b9b7] truncate">
                Isolated • {config?.llm_provider || 'local_heuristic'}
              </p>
            </div>
          </div>

          {config?.entra_configured && user?.mailbox_provider !== 'graph' && (
            <button
              onClick={loginMicrosoft}
              className="w-full rounded-full bg-[#e92435] px-3 py-2 text-[11px] font-semibold text-white hover:bg-[#dd1f36] transition shadow-sm"
            >
              Connect Microsoft 365
            </button>
          )}

          {user && (
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2 px-1">
                <div className="flex items-center gap-2.5 min-w-0">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#9744cc]/25 text-[#e4c1ff] text-xs font-bold border border-[#9744cc]/45">
                    {user.full_name.split(' ').map((n) => n[0]).join('').slice(0, 2)}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-white truncate">{user.full_name}</p>
                    <p className="text-[10px] text-[#b4b9b7] truncate">{user.job_title || user.email} • {user.role}</p>
                  </div>
                </div>
                {user.mailbox_provider === 'graph' && (
                  <button
                    onClick={logout}
                    className="shrink-0 rounded-full border border-white/15 px-2.5 py-1 text-[10px] font-medium text-[#d3d6d5] hover:bg-[#e92435] hover:border-[#e92435] hover:text-white transition"
                  >
                    Sign out
                  </button>
                )}
              </div>
              {config?.allow_demo_auth && demoUsers.length > 1 && user.mailbox_provider !== 'graph' && (
                <select
                  aria-label="Switch isolated user mailbox"
                  value={user.email}
                  onChange={(e) => loginDemo(e.target.value)}
                  className="w-full rounded-full border border-white/15 bg-black/30 px-3 py-1.5 text-[11px] text-white focus:border-[#e92435] focus:outline-none"
                >
                  {demoUsers.map((du) => (
                    <option key={du.id} value={du.email} className="bg-[#2f3230]">
                      Switch: {du.full_name} ({du.department})
                    </option>
                  ))}
                </select>
              )}
            </div>
          )}
        </div>
      </aside>

      {/* Main Content Canvas */}
      <main className="flex-1 overflow-y-auto scrollbar-thin bg-[#f3f3f4]">{children}</main>
    </div>
  );
};
