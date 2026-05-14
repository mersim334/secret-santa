import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { ACCESS_TOKEN_KEY, clearAccessToken, fetchCurrentUser } from "./services/api.js";

const AuthContext = createContext(null);

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth mora biti unutar AuthProvider");
  }
  return ctx;
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authReady, setAuthReady] = useState(false);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem(ACCESS_TOKEN_KEY);
    if (!token) {
      setUser(null);
      return;
    }
    try {
      const u = await fetchCurrentUser();
      setUser(u);
    } catch (e) {
      // Nemoj brisati token na mrežnoj grešci / 5xx — samo kad backend kaže da je token nevažeći.
      if (e?.status === 401) {
        clearAccessToken();
      }
      setUser(null);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const token = localStorage.getItem(ACCESS_TOKEN_KEY);
      if (!token) {
        if (!cancelled) setAuthReady(true);
        return;
      }
      try {
        const u = await fetchCurrentUser();
        if (!cancelled) setUser(u);
      } catch (e) {
        if (e?.status === 401) {
          clearAccessToken();
        }
        if (!cancelled) setUser(null);
      } finally {
        if (!cancelled) setAuthReady(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const logout = useCallback(() => {
    clearAccessToken();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, refreshUser, logout }),
    [user, refreshUser, logout],
  );

  if (!authReady) {
    return (
      <div className="layout auth-boot">
        <p className="muted">Učitavanje…</p>
      </div>
    );
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
