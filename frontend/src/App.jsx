import React from 'react';
import { BrowserRouter, Routes, Route, NavLink, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import {
  LayoutDashboard, Warehouse, Package, Settings,
  ChevronLeft, ChevronRight, ShoppingCart, BarChart3,
  LogOut, UserRound, Loader2,
} from 'lucide-react';
import { ConfirmProvider, useConfirm } from './components/ConfirmDialog';
import { AuthProvider, useAuth } from './auth/AuthContext';
import MobileApp from './mobile/MobileApp';
import { isMobileDevice } from './utils/device';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Magazzino from './pages/Magazzino';
import Imbottigliamento from './pages/Imbottigliamento';
import Ordini from './pages/Ordini';
import DashboardOrdini from './pages/DashboardOrdini';
import Configurazione from './pages/Configurazione';

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard Magazzino' },
  { to: '/magazzino', icon: Warehouse, label: 'Magazzino' },
  { to: '/imbottigliamento', icon: Package, label: 'Imbottigliamento' },
  { to: '/ordini', icon: ShoppingCart, label: 'Ordini' },
  { to: '/dashboard-ordini', icon: BarChart3, label: 'Dashboard Ordini' },
  { to: '/configurazione', icon: Settings, label: 'Configurazione' },
];

function Sidebar({ collapsed, setCollapsed }) {
  const { user, logout } = useAuth();
  const confirm = useConfirm();

  const handleLogout = async () => {
    const ok = await confirm({
      title: 'Uscire dal gestionale?',
      message: 'Per rientrare servirà inserire di nuovo username e password.',
      confirmLabel: 'Esci',
      variant: 'warning',
    });
    if (ok) logout();
  };

  return (
    <aside className={`fixed left-0 top-0 h-full bg-bark-950 text-bark-100 z-30 
      transition-all duration-300 flex flex-col ${collapsed ? 'w-[72px]' : 'w-64'}`}>
      
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 h-16 border-b border-bark-800/50">
        <img src="/logo1.png" alt="Logo" className="w-8 h-8 shrink-0 rounded" />
        {!collapsed && (
          <span className="font-display text-lg font-bold text-white tracking-tight">
            Vino Neri
          </span>
        )}
      </div>

      {/* Nav */}
      <nav className="flex-1 py-4 space-y-1 px-3">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200
               ${isActive
                 ? 'bg-wine-700/30 text-wine-300 font-semibold'
                 : 'text-bark-400 hover:bg-bark-800/60 hover:text-bark-200'
               } ${collapsed ? 'justify-center' : ''}`
            }
            title={label}
          >
            <Icon className="w-5 h-5 shrink-0" />
            {!collapsed && <span className="text-sm">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* Utente collegato */}
      <div className="px-3 py-3 border-t border-bark-800/50">
        {collapsed ? (
          <button
            onClick={handleLogout}
            title={`Esci (${user?.username})`}
            className="flex w-full items-center justify-center py-2 rounded-lg
                       text-bark-400 hover:bg-bark-800/60 hover:text-wine-300 transition-colors"
          >
            <LogOut className="w-5 h-5" />
          </button>
        ) : (
          <div className="flex items-center gap-2.5">
            <div className="flex w-8 h-8 shrink-0 items-center justify-center rounded-full
                            bg-wine-700/30 text-wine-300">
              <UserRound className="w-4 h-4" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-bark-200">{user?.username}</p>
              <p className="text-[0.6875rem] text-bark-500">
                {user?.is_superuser ? 'Amministratore' : 'Utente'}
              </p>
            </div>
            <button
              onClick={handleLogout}
              title="Esci"
              className="p-1.5 rounded-lg text-bark-400 hover:bg-bark-800/60
                         hover:text-wine-300 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="flex items-center justify-center h-12 border-t border-bark-800/50
                   text-bark-500 hover:text-bark-300 transition-colors"
      >
        {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
      </button>
    </aside>
  );
}

function DesktopApp() {
  const [collapsed, setCollapsed] = React.useState(false);

  return (
    <div className="flex min-h-screen bg-[#faf8f5]">
      <Sidebar collapsed={collapsed} setCollapsed={setCollapsed} />
      <main className={`flex-1 transition-all duration-300 ${collapsed ? 'ml-[72px]' : 'ml-64'}`}>
        <div className="p-8 max-w-7xl mx-auto">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            {/* Compatibilità retroattiva: vecchi link a /tipologie redirezionano a Configurazione */}
            <Route path="/tipologie" element={<Navigate to="/configurazione" replace />} />
            <Route path="/magazzino" element={<Magazzino />} />
            <Route path="/imbottigliamento" element={<Imbottigliamento />} />
            <Route path="/ordini" element={<Ordini />} />
            <Route path="/dashboard-ordini" element={<DashboardOrdini />} />
            <Route path="/configurazione" element={<Configurazione />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}

/** Attesa della verifica della sessione all'avvio (una frazione di secondo). */
function Avvio() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-4 bg-[#faf8f5]">
      <img src="/logo1.png" alt="" className="w-14 h-14 rounded-xl shadow-sm" />
      <Loader2 className="w-5 h-5 text-bark-400 animate-spin" />
    </div>
  );
}

/**
 * Decide cosa mostrare in base alla sessione: senza login non viene montata
 * nessuna pagina del gestionale (e comunque le API risponderebbero 403).
 */
function AppAutenticata({ mobile }) {
  const { user, loading } = useAuth();

  if (loading) return <Avvio />;
  if (!user) return <Login />;
  return mobile ? <MobileApp /> : <DesktopApp />;
}

export default function App() {
  // Calcolato una sola volta: il tipo di dispositivo non cambia in corsa.
  const mobile = React.useMemo(() => isMobileDevice(), []);

  return (
    <BrowserRouter>
      <AuthProvider>
        <ConfirmProvider>
          <Toaster
            position={mobile ? 'top-center' : 'top-right'}
            toastOptions={{
              duration: 3000,
              style: {
                fontFamily: '"Source Sans 3", sans-serif',
                borderRadius: '10px',
                background: '#2f2019',
                color: '#faf8f5',
              },
            }}
          />
          <AppAutenticata mobile={mobile} />
        </ConfirmProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
