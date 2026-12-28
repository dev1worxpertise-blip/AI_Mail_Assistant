import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiFetch, getStoredToken, setStoredToken } from '../lib/api';
import type { UserInfo } from '../types';

const PKCE_VERIFIER_KEY = 'wx_entra_pkce_verifier';
const PKCE_STATE_KEY = 'wx_entra_oauth_state';

interface AuthConfig {
  app_name: string;
  allow_demo_auth: boolean;
  entra_configured: boolean;
  email_provider: string;
  llm_provider: string;
  llm_model: string;
  database_mode: string;
}

interface AuthContextValue {
  user: UserInfo | null;
  demoUsers: UserInfo[];
  config: AuthConfig | null;
  loading: boolean;
  authError: string;
  loginDemo: (email: string) => Promise<void>;
  loginMicrosoft: () => Promise<void>;
  logout: () => void;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [demoUsers, setDemoUsers] = useState<UserInfo[]>([]);
  const [config, setConfig] = useState<AuthConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [authError, setAuthError] = useState('');

  const loginDemo = useCallback(async (email: string) => {
    setAuthError('');
    const res = await apiFetch<{ access_token: string; user: UserInfo }>('/auth/demo/login', {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
    setStoredToken(res.access_token);
    setUser(res.user);
  }, []);

  const loginMicrosoft = useCallback(async () => {
    setAuthError('');
    const res = await apiFetch<{ authorize_url: string; state: string; code_verifier: string }>('/auth/entra/login');
    sessionStorage.setItem(PKCE_VERIFIER_KEY, res.code_verifier);
    sessionStorage.setItem(PKCE_STATE_KEY, res.state);
    window.location.href = res.authorize_url;
  }, []);

  const refreshMe = useCallback(async () => {
    const me = await apiFetch<UserInfo & { mailbox?: { provider: string; last_synced_at: string | null } }>('/auth/me');
    setUser({
      ...me,
      mailbox_provider: me.mailbox?.provider,
      last_synced_at: me.mailbox?.last_synced_at,
    });
  }, []);

  const logout = useCallback(() => {
    setStoredToken(null);
    sessionStorage.removeItem(PKCE_VERIFIER_KEY);
    sessionStorage.removeItem(PKCE_STATE_KEY);
    setUser(null);
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const cfg = await apiFetch<AuthConfig>('/auth/config');
        setConfig(cfg);

        // Handle Microsoft Entra ID OAuth 2.0 callback
        const url = new URL(window.location.href);
        if (url.pathname === '/auth/callback') {
          const code = url.searchParams.get('code');
          const state = url.searchParams.get('state');
          const errDesc = url.searchParams.get('error_description') || url.searchParams.get('error');
          const savedVerifier = sessionStorage.getItem(PKCE_VERIFIER_KEY);
          const savedState = sessionStorage.getItem(PKCE_STATE_KEY);

          // Clear query params immediately so auth code is never left in browser history
          window.history.replaceState({}, document.title, '/');
          sessionStorage.removeItem(PKCE_VERIFIER_KEY);
          sessionStorage.removeItem(PKCE_STATE_KEY);

          if (errDesc) {
            setAuthError(`Microsoft sign-in failed: ${errDesc}`);
            return;
          }
          if (!code || !savedVerifier) {
            setAuthError('Missing OAuth authorization code or PKCE verifier. Please try signing in again.');
            return;
          }
          if (savedState && state !== savedState) {
            setAuthError('OAuth state mismatch detected. Sign-in aborted for security.');
            return;
          }

          const res = await apiFetch<{ access_token: string; user: UserInfo }>('/auth/entra/callback', {
            method: 'POST',
            body: JSON.stringify({ code, code_verifier: savedVerifier, state }),
          });
          setStoredToken(res.access_token);
          setUser(res.user);
          return;
        }

        if (getStoredToken()) {
          try {
            await refreshMe();
            if (cfg.allow_demo_auth) {
              setDemoUsers(await apiFetch<UserInfo[]>('/auth/demo/users'));
            }
            return;
          } catch {
            setStoredToken(null);
          }
        }

        if (cfg.allow_demo_auth) {
          const users = await apiFetch<UserInfo[]>('/auth/demo/users');
          setDemoUsers(users);
          if (!cfg.entra_configured && users.length > 0) {
            await loginDemo(users[0].email);
          }
        }
      } catch (err) {
        setAuthError(err instanceof Error ? err.message : 'Unable to initialize authentication.');
      } finally {
        setLoading(false);
      }
    })();
  }, [loginDemo, refreshMe]);

  return (
    <AuthContext.Provider value={{ user, demoUsers, config, loading, authError, loginDemo, loginMicrosoft, logout, refreshMe }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
