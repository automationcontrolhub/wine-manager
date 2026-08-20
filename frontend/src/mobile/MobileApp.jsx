import React, { useRef } from 'react';
import { Routes, Route, NavLink, Navigate } from 'react-router-dom';
import { LayoutDashboard, BarChart3 } from 'lucide-react';

import Dashboard from '../pages/Dashboard';
import DashboardOrdini from '../pages/DashboardOrdini';
import { useTableCards } from './useTableCards';

/**
 * Da mobile l'applicazione è di sola consultazione: esistono unicamente le due
 * dashboard, entrambe già read-only (fanno solo GET). Magazzino,
 * Imbottigliamento, Ordini e Configurazione — le sezioni che scrivono sul
 * database — non sono raggiungibili, nemmeno digitando l'URL a mano.
 */
const tabs = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Magazzino' },
  { to: '/dashboard-ordini', icon: BarChart3, label: 'Ordini' },
];

export default function MobileApp() {
  const content = useRef(null);
  useTableCards(content);

  return (
    <div className="mobile-shell flex min-h-screen flex-col bg-[#faf8f5]">
      <header className="mobile-header">
        <img src="/logo1.png" alt="" className="h-7 w-7 shrink-0 rounded" />
        <span className="font-display text-base font-bold tracking-tight text-white">
          Vino Neri
        </span>
      </header>

      <main ref={content} className="mobile-content flex-1">
        <Routes>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/dashboard-ordini" element={<DashboardOrdini />} />
          {/* Qualsiasi altra rotta (comprese quelle della versione desktop)
              riporta alla dashboard magazzino. */}
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </main>

      <nav className="mobile-tabbar">
        {tabs.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex flex-1 flex-col items-center justify-center gap-1 py-2.5
               text-xs font-semibold transition-colors
               ${isActive ? 'text-wine-700' : 'text-bark-400'}`
            }
          >
            <Icon className="h-5 w-5" />
            {label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
