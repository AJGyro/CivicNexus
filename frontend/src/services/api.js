export function getApiBaseUrl() {
  const custom = localStorage.getItem('civicnexus_api_url');
  if (custom && custom.trim()) return custom.trim().replace(/\/+$/, '');
  return import.meta.env.VITE_API_URL || '';
}

export function setApiBaseUrl(url) {
  if (!url || !url.trim()) {
    localStorage.removeItem('civicnexus_api_url');
  } else {
    localStorage.setItem('civicnexus_api_url', url.trim().replace(/\/+$/, ''));
  }
}

export function getAuthToken() {
  return localStorage.getItem('civicnexus_token') || '';
}

export function setAuthToken(token) {
  if (!token) {
    localStorage.removeItem('civicnexus_token');
  } else {
    localStorage.setItem('civicnexus_token', token);
  }
}

async function request(path, options = {}) {
  const base = getApiBaseUrl();
  const token = getAuthToken();
  const headers = {
    ...(token ? { Authorization: `Bearer ${token}` } : undefined),
    ...(options.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' }),
    ...options.headers,
  };

  const res = await fetch(`${base}${path}`, { ...options, headers });
  if (!res.ok) {
    let errText = `HTTP ${res.status}`;
    try {
      const json = await res.json();
      errText = json.detail || errText;
    } catch {
      // ignore json parse error
    }
    throw new Error(errText);
  }
  return res.json();
}

export const api = {
  getHealth: () => request('/api/health'),
  registerUser: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  requestOtp: (mobile_number, purpose = 'login') =>
    request('/api/auth/request-otp', { method: 'POST', body: JSON.stringify({ mobile_number, purpose }) }),
  verifyOtpLogin: (mobile_number, otp_code) =>
    request('/api/auth/verify-otp', { method: 'POST', body: JSON.stringify({ mobile_number, otp_code }) }),
  passwordLogin: (identifier, password) =>
    request('/api/auth/login-password', { method: 'POST', body: JSON.stringify({ identifier, password }) }),
  recoverPassword: (mobile_number, otp_code, new_password) =>
    request('/api/auth/recover-password', { method: 'POST', body: JSON.stringify({ mobile_number, otp_code, new_password }) }),
  logout: () => request('/api/auth/logout', { method: 'POST' }),
  getMe: () => request('/api/auth/me'),
  loginRole: (role, panchayatId) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify({ role, panchayat_id: panchayatId }) }),
  getAdminUsers: () => request('/api/admin/users'),
  approveUser: (userId, decision, notes) =>
    request(`/api/admin/users/${userId}/approve`, { method: 'POST', body: JSON.stringify({ decision, notes }) }),
  getAuditLogs: () => request('/api/admin/audit-logs'),
  getPanchayats: () => request('/api/panchayats'),
  createPanchayat: (payload) =>
    request('/api/panchayats', { method: 'POST', body: JSON.stringify(payload) }),
  getDashboard: (panchayatId) => request(`/api/dashboard?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getIssues: (panchayatId, params = {}) => {
    const q = new URLSearchParams({ panchayat_id: panchayatId, ...params });
    return request(`/api/issues?${q.toString()}`);
  },
  createIssue: (payload) => request('/api/issues', { method: 'POST', body: JSON.stringify(payload) }),
  getPriorityQueue: (panchayatId, includeResolved = false) =>
    request(`/api/priority?panchayat_id=${encodeURIComponent(panchayatId)}&include_resolved=${includeResolved}`),
  getRecurringProblems: (panchayatId) =>
    request(`/api/recurring-problems?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getHotspots: (panchayatId) => request(`/api/hotspots?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getPredictions: (panchayatId) => request(`/api/predictions?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getResolvers: () => request('/api/resolvers'),
  matchResolver: (issueId) =>
    request('/api/resolver-match', { method: 'POST', body: JSON.stringify({ issue_id: issueId }) }),
  approveResolver: (payload) =>
    request('/api/resolver-approve', { method: 'POST', body: JSON.stringify(payload) }),
  getWorks: (panchayatId, params = {}) => {
    const q = new URLSearchParams({ panchayat_id: panchayatId, ...params });
    return request(`/api/works?${q.toString()}`);
  },
  importWorksCsv: (panchayatId, file) => {
    const fd = new FormData();
    fd.append('file', file);
    return request(`/api/works/import-csv?panchayat_id=${encodeURIComponent(panchayatId)}`, {
      method: 'POST',
      body: fd,
    });
  },
  submitEvidence: (payload) =>
    request('/api/evidence', { method: 'POST', body: JSON.stringify(payload) }),
  analyseEvidence: (payload) =>
    request('/api/evidence/analyse', { method: 'POST', body: JSON.stringify(payload) }),
  verifyResolution: (payload) =>
    request('/api/verification', { method: 'POST', body: JSON.stringify(payload) }),
  getVillageReport: (panchayatId) =>
    request(`/api/reports/village-priority?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getDataSources: () => request('/api/data-sources'),
  getEmergencyContacts: () => request('/api/emergency-contacts'),
  getInitiatives: (panchayatId) =>
    request(`/api/initiatives${panchayatId ? `?panchayat_id=${encodeURIComponent(panchayatId)}` : ''}`),
  expressInitiativeInterest: (payload) =>
    request('/api/initiatives/interest', { method: 'POST', body: JSON.stringify(payload) }),
  getBounties: (panchayatId) =>
    request(`/api/bounties${panchayatId ? `?panchayat_id=${encodeURIComponent(panchayatId)}` : ''}`),
  createBounty: (payload) => request('/api/bounties', { method: 'POST', body: JSON.stringify(payload) }),
  applyBounty: (payload) => request('/api/bounties/apply', { method: 'POST', body: JSON.stringify(payload) }),
  verifyBounty: (bountyId) => request(`/api/bounties/${encodeURIComponent(bountyId)}/verify`, { method: 'POST' }),
  getGramSabha: (panchayatId) => request(`/api/gram-sabha?panchayat_id=${encodeURIComponent(panchayatId)}`),
  createGramSabha: (payload) => request('/api/gram-sabha', { method: 'POST', body: JSON.stringify(payload) }),
  getGpdpSuggestions: (panchayatId) => request(`/api/gpdp-suggestions?panchayat_id=${encodeURIComponent(panchayatId)}`),
  createGpdpSuggestion: (payload) => request('/api/gpdp-suggestions', { method: 'POST', body: JSON.stringify(payload) }),
  getAnnouncements: (panchayatId) => request(`/api/announcements?panchayat_id=${encodeURIComponent(panchayatId)}`),
  createAnnouncement: (payload) => request('/api/announcements', { method: 'POST', body: JSON.stringify(payload) }),
  getAssets: (panchayatId) => request(`/api/assets?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getWorkFeedback: (workId) => request(`/api/works/${encodeURIComponent(workId)}/feedback`),
  submitWorkFeedback: (workId, payload) =>
    request(`/api/works/${encodeURIComponent(workId)}/feedback`, { method: 'POST', body: JSON.stringify(payload) }),
  getSlaSummary: (panchayatId) => request(`/api/sla-summary?panchayat_id=${encodeURIComponent(panchayatId)}`),
  getDecisionLabScenarios: () => request('/api/decisionlab/scenarios'),
  simulateDecisionLab: (payload) =>
    request('/api/decisionlab/simulate', { method: 'POST', body: JSON.stringify(payload) }),
};
