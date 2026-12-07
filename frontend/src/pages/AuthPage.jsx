import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield, KeyRound, Smartphone, UserPlus, LogOut } from 'lucide-react';
import { api } from '../services/api';
import { useCivic } from '../context/CivicContext';

const ALL_ROLES = [
  'Citizen',
  'Panchayat Admin',
  'Panchayat Official',
  'Government Department / Resolver',
  'NGO / CSR Partner',
  'Charity / Welfare Organization',
  'Community Partner',
  'Public Viewer',
];

export default function AuthPage() {
  const { panchayats, authUser, applySession, logout, addToast } = useCivic();
  const navigate = useNavigate();

  const [tab, setTab] = useState('password'); // password | otp | register | recover
  const [identifier, setIdentifier] = useState('panchayat_admin_demo');
  const [password, setPassword] = useState('CivicDemo@2026');

  const [mobile, setMobile] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [devOtpHint, setDevOtpHint] = useState(null);

  const [regName, setRegName] = useState('');
  const [regRole, setRegRole] = useState('Citizen');
  const [regPanchayat, setRegPanchayat] = useState('gp-moulivakkam');
  const [regOrg, setRegOrg] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const handlePasswordLogin = async (e) => {
    e.preventDefault();
    try {
      const res = await api.passwordLogin(identifier, password);
      applySession(res.access_token, res.user);
      addToast(`Signed in as ${res.user.display_name} (${res.user.role_name})`, 'success');
      navigate('/');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleRequestOtp = async (purpose = 'login') => {
    try {
      const res = await api.requestOtp(mobile, purpose);
      setDevOtpHint(res.dev_simulated_otp ? res.dev_otp_code : null);
      addToast(res.message, 'info');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    try {
      const res = await api.verifyOtpLogin(mobile, otpCode);
      applySession(res.access_token, res.user);
      addToast(`OTP verified: ${res.user.display_name}`, 'success');
      navigate('/');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      const res = await api.registerUser({
        display_name: regName,
        mobile_number: mobile,
        password,
        role_name: regRole,
        panchayat_id: regPanchayat,
        department_or_org: regOrg || null,
      });
      addToast(res.message, 'success');
      setTab('password');
      setIdentifier(mobile);
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleRecover = async (e) => {
    e.preventDefault();
    try {
      await api.recoverPassword(mobile, otpCode, newPassword);
      addToast('Password updated. You can now log in.', 'success');
      setTab('password');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  return (
    <div className="max-w-xl mx-auto space-y-5">
      <div className="card p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-civic-600 text-white flex items-center justify-center">
              <Shield className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-extrabold text-slate-900">CIVICNEXUS Account &amp; RBAC</h1>
              <p className="text-xs text-slate-500">Meri Panchayat-inspired role-based authentication</p>
            </div>
          </div>
          {authUser && (
            <button onClick={logout} className="btn-secondary text-xs py-1.5 px-3 inline-flex items-center gap-1">
              <LogOut className="w-3.5 h-3.5" /> Logout
            </button>
          )}
        </div>

        {authUser && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-900">
            Signed in as <strong>{authUser.display_name}</strong> • Role: <strong>{authUser.role_name}</strong> • Panchayat: <strong>{authUser.panchayat_id || 'All'}</strong>
          </div>
        )}

        {/* Mode Tabs */}
        <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-3 text-xs font-semibold">
          {[
            ['password', 'Password Login', KeyRound],
            ['otp', 'Mobile OTP Login', Smartphone],
            ['register', 'Register Account', UserPlus],
            ['recover', 'Recover Password', KeyRound],
          ].map(([k, lbl, Icon]) => (
            <button
              key={k}
              onClick={() => { setTab(k); setDevOtpHint(null); }}
              className={`px-3 py-1.5 rounded-lg inline-flex items-center gap-1.5 cursor-pointer ${
                tab === k ? 'bg-civic-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              <Icon className="w-3.5 h-3.5" /> {lbl}
            </button>
          ))}
        </div>

        {tab === 'password' && (
          <form onSubmit={handlePasswordLogin} className="space-y-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Mobile Number or Username</label>
              <input required value={identifier} onChange={(e) => setIdentifier(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Password</label>
              <input required type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            </div>
            <button type="submit" className="btn-primary w-full text-xs py-2.5">Sign In</button>
            <div className="text-[11px] text-slate-500">
              Demo credentials: <code>panchayat_admin_demo</code> / <code>citizen_demo</code> / <code>ngo_demo</code> (Password: <code>CivicDemo@2026</code>)
            </div>
          </form>
        )}

        {tab === 'otp' && (
          <form onSubmit={handleVerifyOtp} className="space-y-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Mobile Number</label>
              <div className="flex gap-2">
                <input required value={mobile} onChange={(e) => setMobile(e.target.value)} placeholder="e.g. 9000000006" className="flex-1 px-3 py-2 border border-slate-300 rounded-lg" />
                <button type="button" onClick={() => handleRequestOtp('login')} className="btn-secondary text-xs">Request OTP</button>
              </div>
            </div>
            {devOtpHint && (
              <div className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 font-semibold">
                DEVELOPMENT ONLY (Simulated OTP): <span className="font-mono font-extrabold">{devOtpHint}</span>
              </div>
            )}
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Enter 6-Digit OTP</label>
              <input required value={otpCode} onChange={(e) => setOtpCode(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            </div>
            <button type="submit" className="btn-primary w-full text-xs py-2.5">Verify &amp; Sign In</button>
          </form>
        )}

        {tab === 'register' && (
          <form onSubmit={handleRegister} className="space-y-3 text-xs">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Full Name *</label>
                <input required value={regName} onChange={(e) => setRegName(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Mobile Number *</label>
                <input required value={mobile} onChange={(e) => setMobile(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Role</label>
                <select value={regRole} onChange={(e) => setRegRole(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white">
                  {ALL_ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Assigned Gram Panchayat</label>
                <select value={regPanchayat} onChange={(e) => setRegPanchayat(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white">
                  {panchayats.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </div>
            </div>
            {regRole !== 'Citizen' && regRole !== 'Public Viewer' && (
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Department / Organization Name</label>
                <input value={regOrg} onChange={(e) => setRegOrg(e.target.value)} placeholder="Requires Admin Approval before activation" className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
              </div>
            )}
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Password (min 6 chars) *</label>
              <input required type="password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            </div>
            <button type="submit" className="btn-success w-full text-xs py-2.5">Create Account</button>
          </form>
        )}

        {tab === 'recover' && (
          <form onSubmit={handleRecover} className="space-y-3 text-xs">
            <div className="flex gap-2">
              <input required value={mobile} onChange={(e) => setMobile(e.target.value)} placeholder="Registered mobile number" className="flex-1 px-3 py-2 border border-slate-300 rounded-lg" />
              <button type="button" onClick={() => handleRequestOtp('recover')} className="btn-secondary text-xs">Send Recovery OTP</button>
            </div>
            {devOtpHint && (
              <div className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 font-semibold">
                DEVELOPMENT ONLY (Simulated OTP): <span className="font-mono font-extrabold">{devOtpHint}</span>
              </div>
            )}
            <input required value={otpCode} onChange={(e) => setOtpCode(e.target.value)} placeholder="OTP Code" className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            <input required type="password" minLength={6} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="New Password" className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            <button type="submit" className="btn-primary w-full text-xs py-2.5">Reset Password</button>
          </form>
        )}
      </div>
    </div>
  );
}
