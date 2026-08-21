import React, { useState } from 'react';
import { User, Lock, Eye, EyeOff, AlertTriangle, Loader2, LogIn } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';

/**
 * Schermata di accesso: unica cosa visibile finché non c'è una sessione.
 * Le credenziali sono quelle dell'amministratore del database (lo stesso
 * utente di /admin/).
 */
export default function Login() {
  const { login } = useAuth();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [mostraPassword, setMostraPassword] = useState(false);
  const [errore, setErrore] = useState('');
  const [attesa, setAttesa] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrore('');
    setAttesa(true);

    try {
      await login(username, password);
      // Nessuna navigazione: appena l'utente è valorizzato App mostra il gestionale.
    } catch (err) {
      const status = err.response?.status;
      setErrore(
        status === 400 || status === 401
          ? err.response?.data?.detail || 'Username o password non corretti.'
          : 'Server non raggiungibile. Riprova tra qualche istante.'
      );
      setPassword('');
      setAttesa(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#faf8f5] px-4 py-10">
      <div className="w-full max-w-sm animate-fade-in">

        {/* Intestazione */}
        <div className="flex flex-col items-center text-center mb-6">
          <img src="/logo1.png" alt="" className="w-16 h-16 rounded-xl shadow-sm mb-4" />
          <h1 className="font-display text-3xl font-bold text-bark-950">Vino Neri</h1>
          <p className="text-sm text-bark-500 mt-1">Gestionale cantina</p>
        </div>

        <form onSubmit={handleSubmit} className="card space-y-4">
          <h2 className="section-title !mb-1">Accedi</h2>
          <p className="text-sm text-bark-500 !mt-1">
            Inserisci le credenziali dell'amministratore.
          </p>

          {/* Username */}
          <div>
            <label className="label" htmlFor="username">Username</label>
            <div className="relative">
              <User className="w-4 h-4 text-bark-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                id="username"
                type="text"
                className="input-field pl-10"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                autoComplete="username"
                autoFocus
                required
              />
            </div>
          </div>

          {/* Password */}
          <div>
            <label className="label" htmlFor="password">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-bark-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                id="password"
                type={mostraPassword ? 'text' : 'password'}
                className="input-field pl-10 pr-11"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                onClick={() => setMostraPassword(!mostraPassword)}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 rounded-lg
                           text-bark-400 hover:text-bark-600 hover:bg-bark-100 transition-colors"
                title={mostraPassword ? 'Nascondi password' : 'Mostra password'}
                tabIndex={-1}
              >
                {mostraPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Errore */}
          {errore && (
            <div className="flex items-start gap-2.5 px-3.5 py-3 rounded-lg
                            bg-wine-50 border border-wine-200 animate-fade-in">
              <AlertTriangle className="w-4 h-4 text-wine-700 shrink-0 mt-0.5" />
              <p className="text-sm text-wine-800">{errore}</p>
            </div>
          )}

          <button type="submit" className="btn-primary w-full flex items-center justify-center gap-2" disabled={attesa}>
            {attesa
              ? <><Loader2 className="w-4 h-4 animate-spin" /> Accesso in corso…</>
              : <><LogIn className="w-4 h-4" /> Entra</>}
          </button>
        </form>

        <p className="text-center text-xs text-bark-400 mt-6">
          Accesso riservato · Vino Neri
        </p>
      </div>
    </div>
  );
}
