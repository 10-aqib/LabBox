import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import apiClient from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const cached = localStorage.getItem("labbox_user");
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(localStorage.getItem("labbox_access_token")));

  const clearSession = useCallback(() => {
    localStorage.removeItem("labbox_access_token");
    localStorage.removeItem("labbox_refresh_token");
    localStorage.removeItem("labbox_user");
    setUser(null);
  }, []);

  const refreshMe = useCallback(async () => {
    const token = localStorage.getItem("labbox_access_token");
    if (!token) {
      setLoading(false);
      return null;
    }
    try {
      const res = await apiClient.get("/auth/me");
      setUser(res.data.user);
      localStorage.setItem("labbox_user", JSON.stringify(res.data.user));
      return res.data.user;
    } catch {
      clearSession();
      return null;
    } finally {
      setLoading(false);
    }
  }, [clearSession]);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  const login = async ({ email, password, portal }) => {
    const res = await apiClient.post("/auth/login", { email, password, portal });
    localStorage.setItem("labbox_access_token", res.data.access_token);
    localStorage.setItem("labbox_refresh_token", res.data.refresh_token);
    localStorage.setItem("labbox_user", JSON.stringify(res.data.user));
    // Also set cookie if on same origin for Traefik ForwardAuth
    document.cookie = `labbox_token=${res.data.access_token}; path=/; SameSite=Lax`;
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async ({ email, full_name, password }) => {
    const res = await apiClient.post("/auth/register", { email, full_name, password });
    localStorage.setItem("labbox_access_token", res.data.access_token);
    localStorage.setItem("labbox_refresh_token", res.data.refresh_token);
    localStorage.setItem("labbox_user", JSON.stringify(res.data.user));
    document.cookie = `labbox_token=${res.data.access_token}; path=/; SameSite=Lax`;
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem("labbox_refresh_token");
    try {
      await apiClient.post("/auth/logout", { refresh_token: refreshToken });
    } catch {
      // Clear local session regardless of server response
    } finally {
      document.cookie = "labbox_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
      clearSession();
    }
  };

  const updateProfile = async (full_name) => {
    const res = await apiClient.put("/auth/me", { full_name });
    setUser(res.data.user);
    localStorage.setItem("labbox_user", JSON.stringify(res.data.user));
    return res.data.user;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        refreshMe,
        updateProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}

