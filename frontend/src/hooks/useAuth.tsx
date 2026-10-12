import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  clearTokens,
  deleteAccount as deleteAccountRequest,
  fetchMe,
  googleSignIn,
  hasStoredSession,
  login as loginRequest,
  register as registerRequest,
  storeTokens,
  type RegisterPayload,
} from "../services/authService";
import { resetSavedJobs } from "./useSavedJobs";
import type { User } from "../types/auth";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  loginWithGoogle: (accessToken: string) => Promise<void>;
  logout: () => void;
  deleteAccount: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const bootstrap = useCallback(async () => {
    if (!hasStoredSession()) {
      setLoading(false);
      return;
    }
    try {
      const me = await fetchMe();
      setUser(me);
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    bootstrap();
  }, [bootstrap]);

  const login = useCallback(async (username: string, password: string) => {
    const session = await loginRequest(username, password);
    storeTokens(session);
    setUser(session.user);
  }, []);

  const register = useCallback(async (payload: RegisterPayload) => {
    const session = await registerRequest(payload);
    storeTokens(session);
    setUser(session.user);
  }, []);

  const loginWithGoogle = useCallback(async (accessToken: string) => {
    const session = await googleSignIn(accessToken);
    storeTokens(session);
    setUser(session.user);
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    resetSavedJobs();
    setUser(null);
  }, []);

  const deleteAccount = useCallback(async () => {
    await deleteAccountRequest();
    logout();
  }, [logout]);

  const value = useMemo(
    () => ({ user, loading, login, register, loginWithGoogle, logout, deleteAccount }),
    [user, loading, login, register, loginWithGoogle, logout, deleteAccount],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
