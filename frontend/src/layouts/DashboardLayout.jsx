import { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  LayoutDashboard,
  FileSearch,
  ListOrdered,
  Repeat,
  Map,
  TrendingUp,
  UserCheck,
  Building2,
  BarChart2,
  ShieldCheck,
  FileSpreadsheet,
  Users,
  Handshake,
  Globe,
  Award,
  Phone,
  Database,
  AlertCircle,
  Plus,
  Menu,
  X,
  Shield,
  Server,
  Sliders,
  Landmark,
  ShieldAlert,
  KeyRound,
  Eye,
} from 'lucide-react';
import { useCivic } from '../context/CivicContext';
import { HonestyBanner } from '../components/HonestyBadge';
import AddPanchayatModal from '../components/AddPanchayatModal';
import MobileServerModal from '../components/MobileServerModal';

export default function DashboardLayout() {
  const {
    panchayats,
    selectedPanchayatId,
    setSelectedPanchayatId,
    currentPanchayat,
    role,
    setRole,
    lang,
    setLang,
    fontScale,
    setFontScale,
    highContrast,
    setHighContrast,
    authUser,
    t,
    toasts,
    setAddPanchayatOpen,
    backendError,
  } = useCivic();

  const [mobileNav, setMobileNav] = useState(false);
  const [serverModalOpen, setServerModalOpen] = useState(false);

  const OFFICIAL = ['Super Admin', 'Panchayat Admin', 'Panchayat Official'];
  const ADMIN = ['Super Admin', 'Panchayat Admin'];
  const ALL = ['Citizen', 'Panchayat Admin', 'Panchayat Official', 'Government Department / Resolver', 'NGO / CSR Partner', 'Charity / Welfare Organization', 'Community Partner', 'Public Viewer', 'Super Admin'];

  const navGroups = [
    {
      title: 'Panchayat Intelligence',
      items: [
        { to: '/', label: t.nav.overview, icon: LayoutDashboard, roles: ALL },
        { to: '/issues', label: t.nav.issues, icon: FileSearch, roles: ALL.filter((r) => r !== 'Public Viewer') },
        { to: '/priority', label: t.nav.priority, icon: ListOrdered, roles: [...OFFICIAL, 'Government Department / Resolver'] },
        { to: '/recurring', label: t.nav.recurring, icon: Repeat, roles: OFFICIAL },
        { to: '/map', label: t.nav.map, icon: Map, roles: ALL },
        { to: '/predictions', label: t.nav.predictions, icon: TrendingUp, roles: OFFICIAL },
        { to: '/decisionlab', label: 'DecisionLab', icon: Sliders, roles: OFFICIAL },
        { to: '/resolver', label: t.nav.resolver, icon: UserCheck, roles: [...OFFICIAL, 'Government Department / Resolver'] },
        { to: '/works', label: t.nav.works, icon: Building2, roles: ALL },
        { to: '/dev-insights', label: t.nav.devInsights, icon: BarChart2, roles: OFFICIAL },
        { to: '/evidence', label: t.nav.evidence, icon: ShieldCheck, roles: ALL.filter((r) => r !== 'Public Viewer') },
        { to: '/reports', label: t.nav.reports, icon: FileSpreadsheet, roles: OFFICIAL },
      ],
    },
    {
      title: 'Stakeholder Portals',
      items: [
        { to: '/governance', label: 'Governance Hub', icon: Landmark, roles: ALL },
        { to: '/citizen', label: t.nav.citizen, icon: Users, roles: ['Citizen', ...ADMIN] },
        { to: '/ngo', label: t.nav.ngo, icon: Handshake, roles: ['NGO / CSR Partner', 'Charity / Welfare Organization', 'Community Partner', ...ADMIN] },
        { to: '/public', label: t.nav.public, icon: Globe, roles: ALL },
        { to: '/bounty', label: t.nav.bounty, icon: Award, roles: ALL },
      ],
    },
    {
      title: 'Account & Transparency',
      items: [
        { to: '/login', label: authUser ? 'Account & Session' : 'Login / Register', icon: KeyRound, roles: ALL },
        { to: '/admin', label: 'Admin & Audit Logs', icon: ShieldAlert, roles: ADMIN },
        { to: '/contacts', label: t.nav.contacts, icon: Phone, roles: ALL },
        { to: '/data-sources', label: t.nav.sources, icon: Database, roles: ALL },
        { to: '/limitations', label: t.nav.limitations, icon: AlertCircle, roles: ALL },
      ],
    },
  ];

  const SidebarContent = (
    <div className="w-64 bg-white border-r border-slate-200 flex flex-col h-full">
      <div className="h-16 px-4 border-b border-slate-200 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-civic-600 text-white flex items-center justify-center">
            <Shield className="w-4 h-4" />
          </div>
          <div>
            <div className="text-sm font-extrabold tracking-tight text-slate-900">{t.appTitle}</div>
            <div className="text-[10px] font-semibold text-slate-500">PAI Theme 8 Prototype</div>
          </div>
        </div>
        <button onClick={() => setMobileNav(false)} className="lg:hidden p-1 text-slate-500">
          <X className="w-4 h-4" />
        </button>
      </div>



      <nav className="flex-1 overflow-y-auto p-3 space-y-4">
        {navGroups.map((grp) => {
          const visible = grp.items.filter((i) => i.roles.includes(role));
          if (!visible.length) return null;
          return (
            <div key={grp.title}>
              <div className="px-2 pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                {grp.title}
              </div>
              <div className="space-y-0.5">
                {visible.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === '/'}
                      onClick={() => setMobileNav(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-semibold transition-colors ${
                          isActive
                            ? 'bg-civic-600 text-white'
                            : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                        }`
                      }
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      <div className="p-3 border-t border-slate-200 text-[11px] text-slate-500">
        <div>Not a replacement for Meri Panchayat.</div>
        <div className="font-semibold text-slate-700 mt-0.5">Intelligence & Decision-Support Layer</div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      <aside className="hidden lg:block shrink-0">{SidebarContent}</aside>

      {mobileNav && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileNav(false)} />
          <div className="relative z-10 h-full">{SidebarContent}</div>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Governance Header */}
        <header className="bg-white border-b border-slate-200 px-4 lg:px-6 py-3 sticky top-0 z-30">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <button onClick={() => setMobileNav(true)} className="lg:hidden p-1.5 rounded-lg border border-slate-200 text-slate-600">
                <Menu className="w-5 h-5" />
              </button>

              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-extrabold text-slate-900 text-sm sm:text-base">{t.appTitle}</span>
                  <span className="text-xs text-slate-500 hidden sm:inline">— {t.appSubtitle}</span>
                </div>
                <div className="text-[11px] text-slate-600 mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5">
                  <span>
                    Block: <strong>{currentPanchayat?.block || 'Kundrathur'}</strong>
                  </span>
                  <span>
                    District: <strong>{currentPanchayat?.district || 'Kancheepuram'}</strong>
                  </span>
                  <span>
                    State: <strong>{currentPanchayat?.state || 'Tamil Nadu'}</strong>
                  </span>
                  {currentPanchayat?.lgd_code && (
                    <span className="text-emerald-700 font-semibold">LGD: {currentPanchayat.lgd_code}</span>
                  )}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {/* Panchayat Selector */}
              <div className="flex items-center gap-1">
                <select
                  aria-label="Select Panchayat"
                  value={selectedPanchayatId}
                  onChange={(e) => {
                    if (e.target.value === '__add__') {
                      setAddPanchayatOpen(true);
                    } else {
                      setSelectedPanchayatId(e.target.value);
                    }
                  }}
                  className="text-xs font-bold bg-slate-50 border border-slate-300 rounded-lg px-2.5 py-1.5 text-slate-800"
                >
                  {panchayats.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                  <option value="__add__">+ Other Panchayat...</option>
                </select>
                <button
                  onClick={() => setAddPanchayatOpen(true)}
                  title="Add Another Panchayat"
                  className="p-1.5 rounded-lg border border-slate-300 text-slate-600 hover:bg-slate-50 cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Language Switcher */}
              <select
                aria-label="Language"
                value={lang}
                onChange={(e) => setLang(e.target.value)}
                className="text-xs font-semibold bg-white border border-slate-300 rounded-lg px-2 py-1.5 text-slate-700"
              >
                <option value="en">English</option>
                <option value="ta">தமிழ்</option>
                <option value="hi">हिन्दी</option>
              </select>

              {/* 9-Role Selector */}
              <select
                aria-label="Role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="text-xs font-semibold bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-slate-700"
              >
                {ALL.map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>

              <button
                onClick={() => setFontScale((s) => (s === 100 ? 115 : s === 115 ? 130 : 100))}
                className="btn-secondary text-xs py-1.5 px-2.5"
                title="Cycle Font Size (100% / 115% / 130%)"
              >
                A+ ({fontScale}%)
              </button>
              <button
                onClick={() => setHighContrast((c) => !c)}
                className={`btn-secondary text-xs py-1.5 px-2 inline-flex items-center gap-1 ${highContrast ? 'bg-slate-900 text-white border-slate-900' : ''}`}
                title="Toggle High Contrast"
              >
                <Eye className="w-3.5 h-3.5" />
              </button>

              <button
                onClick={() => setServerModalOpen(true)}
                className="btn-secondary text-xs py-1.5 px-2.5 inline-flex items-center gap-1"
                title="Mobile Backend URL"
              >
                <Server className="w-3.5 h-3.5" />
                <span className="hidden xl:inline">Server</span>
              </button>

            </div>
          </div>
        </header>

        <main className="flex-1 p-4 pb-20 lg:pb-6 lg:p-6 max-w-[1600px] w-full mx-auto space-y-5">
          <HonestyBanner />

          {backendError && (
            <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800">
              <strong>Backend Connection Error:</strong> {backendError}. Ensure FastAPI is running on port 8000 (`uvicorn backend.main:app --host 0.0.0.0 --port 8000`).
            </div>
          )}

          <Outlet />
        </main>

        {/* Mobile Bottom Navigation Bar */}
        <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-slate-200 grid grid-cols-5 text-[10px] font-semibold">
          {[
            { to: '/', label: 'Overview', icon: LayoutDashboard },
            { to: '/citizen', label: 'Report', icon: Users },
            { to: '/map', label: 'Map', icon: Map },
            { to: '/evidence', label: 'Verify', icon: ShieldCheck },
            { to: '/contacts', label: 'SOS', icon: Phone },
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <NavLink
                key={tab.to}
                to={tab.to}
                end={tab.to === '/'}
                className={({ isActive }) =>
                  `flex flex-col items-center justify-center py-2 gap-0.5 ${
                    isActive ? 'text-civic-600 bg-civic-50/50' : 'text-slate-500'
                  }`
                }
              >
                <Icon className="w-4 h-4" />
                <span>{tab.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Toast Stack */}
      <div className="fixed top-20 right-4 z-[60] flex flex-col gap-2 max-w-sm w-full pointer-events-none">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`pointer-events-auto px-4 py-3 rounded-xl border shadow-md text-xs font-semibold ${
              toast.type === 'success'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                : toast.type === 'error'
                  ? 'bg-red-50 border-red-200 text-red-900'
                  : 'bg-civic-50 border-civic-200 text-civic-900'
            }`}
          >
            {toast.message}
          </div>
        ))}
      </div>

      <AddPanchayatModal />
      <MobileServerModal open={serverModalOpen} onClose={() => setServerModalOpen(false)} />
    </div>
  );
}

