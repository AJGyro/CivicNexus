import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api, getAuthToken, setAuthToken } from '../services/api';
import en from '../locales/en.json';
import ta from '../locales/ta.json';
import hi from '../locales/hi.json';

const LOCALES = { en, ta, hi };

const CivicContext = createContext(null);

export function CivicProvider({ children }) {
  const [panchayats, setPanchayats] = useState([]);
  const [selectedPanchayatId, setSelectedPanchayatId] = useState('gp-moulivakkam');
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [backendError, setBackendError] = useState(null);

  const [authUser, setAuthUser] = useState(null);
  const [role, setRoleState] = useState(() => localStorage.getItem('civicnexus_role') || 'Public Viewer');
  const [lang, setLang] = useState('en');
  const [fontScale, setFontScale] = useState(100);
  const [highContrast, setHighContrast] = useState(false);

  const [toasts, setToasts] = useState([]);
  const [addPanchayatOpen, setAddPanchayatOpen] = useState(false);
  const [refreshTick, setRefreshTick] = useState(0);

  const addToast = useCallback((message, type = 'info') => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4200);
  }, []);

  const applySession = useCallback((token, user) => {
    setAuthToken(token);
    setAuthUser(user);
    if (user?.role_name) {
      localStorage.setItem('civicnexus_role', user.role_name);
      setRoleState(user.role_name);
    }
    if (user?.panchayat_id && user.role_name !== 'Super Admin') {
      setSelectedPanchayatId(user.panchayat_id);
    }
  }, []);

  const setRole = useCallback(
    async (nextRole) => {
      try {
        const res = await api.loginRole(nextRole, selectedPanchayatId);
        applySession(res.access_token, res.user);
        addToast(`Authenticated as ${res.user.display_name} (${res.user.role_name})`, 'info');
      } catch {
        localStorage.setItem('civicnexus_role', nextRole);
        setRoleState(nextRole);
      }
    },
    [selectedPanchayatId, applySession, addToast]
  );

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      // ignore
    }
    setAuthToken('');
    setAuthUser(null);
    localStorage.setItem('civicnexus_role', 'Public Viewer');
    setRoleState('Public Viewer');
    addToast('Logged out safely', 'info');
  }, [addToast]);

  // Restore session if token exists
  useEffect(() => {
    if (getAuthToken()) {
      api
        .getMe()
        .then((u) => {
          setAuthUser(u);
          setRoleState(u.role_name);
        })
        .catch(() => {
          setAuthToken('');
          setAuthUser(null);
        });
    }
  }, []);

  const loadCore = useCallback(async () => {
    setLoading(true);
    setBackendError(null);
    try {
      const [gpList, dash] = await Promise.all([
        api.getPanchayats(),
        api.getDashboard(selectedPanchayatId),
      ]);
      setPanchayats(gpList);
      setDashboard(dash);
    } catch (err) {
      setBackendError(err.message || 'Unable to connect to CIVICNEXUS FastAPI backend.');
    } finally {
      setLoading(false);
    }
  }, [selectedPanchayatId]);

  useEffect(() => {
    loadCore();
  }, [loadCore, refreshTick]);

  const triggerRefresh = useCallback(() => {
    setRefreshTick((t) => t + 1);
  }, []);

  const t = LOCALES[lang] || LOCALES.en;
  const currentPanchayat = panchayats.find((p) => p.id === selectedPanchayatId) || dashboard?.panchayat || null;

  return (
    <CivicContext.Provider
      value={{
        panchayats,
        selectedPanchayatId,
        setSelectedPanchayatId,
        currentPanchayat,
        dashboard,
        loading,
        backendError,
        authUser,
        applySession,
        logout,
        role,
        setRole,
        lang,
        setLang,
        fontScale,
        setFontScale,
        highContrast,
        setHighContrast,
        t,
        toasts,
        addToast,
        addPanchayatOpen,
        setAddPanchayatOpen,
        refreshTick,
        triggerRefresh,
      }}
    >
      <div
        style={{ fontSize: `${fontScale}%` }}
        className={highContrast ? 'contrast-125 saturate-150' : ''}
      >
        {children}
      </div>
    </CivicContext.Provider>
  );
}

export function useCivic() {
  const ctx = useContext(CivicContext);
  if (!ctx) throw new Error('useCivic must be used inside CivicProvider');
  return ctx;
}
