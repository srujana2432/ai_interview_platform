import { createContext, useContext, useState, useCallback } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('prep_room_token'));
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem('prep_room_user');
    return raw ? JSON.parse(raw) : null;
  });

  const login = useCallback((tokenResponse) => {
    const { access_token, ...userData } = tokenResponse;
    localStorage.setItem('prep_room_token', access_token);
    localStorage.setItem('prep_room_user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('prep_room_token');
    localStorage.removeItem('prep_room_user');
    setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ token, user, login, logout, isAuthenticated: !!token }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
