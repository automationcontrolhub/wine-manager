import React, { createContext, useContext, useCallback, useEffect, useState } from 'react';
import { auth, setUnauthorizedHandler } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // Finché non si sa se il cookie di sessione è ancora valido non si può
  // decidere cosa mostrare: senza questo stato la schermata di login
  // comparirebbe per un istante a ogni refresh anche da autenticati.
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let annullato = false;

    auth.me()
      .then((d) => { if (!annullato) setUser(d.user); })
      .catch(() => { if (!annullato) setUser(null); })
      .finally(() => { if (!annullato) setLoading(false); });

    return () => { annullato = true; };
  }, []);

  // Sessione scaduta lato server durante l'uso: si torna al login.
  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    return () => setUnauthorizedHandler(null);
  }, []);

  const login = useCallback(async (username, password) => {
    const d = await auth.login(username, password);
    setUser(d.user);
    return d.user;
  }, []);

  const logout = useCallback(async () => {
    // Anche se la chiamata fallisce (rete giù, sessione già chiusa) l'utente
    // deve comunque uscire dall'interfaccia.
    try {
      await auth.logout();
    } finally {
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth deve essere usato dentro AuthProvider');
  return ctx;
}
