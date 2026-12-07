import { useEffect, useState } from 'react';
import { ShieldAlert, Check, XCircle, FileText } from 'lucide-react';
import { api } from '../services/api';
import { useCivic } from '../context/CivicContext';

export default function AdminUsersPage() {
  const { authUser, addToast } = useCivic();
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [err, setErr] = useState(null);

  const load = () => {
    setErr(null);
    Promise.all([api.getAdminUsers(), api.getAuditLogs()])
      .then(([u, l]) => {
        setUsers(u);
        setLogs(l);
      })
      .catch((e) => setErr(e.message));
  };

  useEffect(() => {
    load();
  }, [authUser]);

  const handleApprove = async (userId, decision) => {
    try {
      await api.approveUser(userId, decision, `${decision} via Admin Portal`);
      addToast(`User #${userId} marked ${decision}`, 'success');
      load();
    } catch (e) {
      addToast(e.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900 flex items-center gap-2">
          <ShieldAlert className="w-5 h-5 text-civic-600" /> Admin Account Approvals &amp; Audit Logs
        </h1>
        <p className="text-xs text-slate-600">
          Server-enforced for Panchayat Admin &amp; Super Admin roles. Panchayat Admins only see accounts in their assigned Panchayat.
        </p>
      </div>

      {err ? (
        <div className="card p-5 bg-red-50 border-red-200 text-xs text-red-800">{err}</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 card p-5 space-y-3 overflow-x-auto">
            <h2 className="text-sm font-bold text-slate-900">Registered Accounts ({users.length})</h2>
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 font-bold text-slate-600">
                <tr>
                  <th className="px-3 py-2 text-left">User</th>
                  <th className="px-3 py-2 text-left">Role</th>
                  <th className="px-3 py-2 text-left">Panchayat</th>
                  <th className="px-3 py-2 text-left">Status</th>
                  <th className="px-3 py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-3 py-2">
                      <div className="font-bold text-slate-900">{u.display_name}</div>
                      <div className="text-[11px] text-slate-500">{u.mobile_number || u.username}</div>
                    </td>
                    <td className="px-3 py-2">{u.role_name}</td>
                    <td className="px-3 py-2">{u.panchayat_id || 'All'}</td>
                    <td className="px-3 py-2 font-bold">{u.approval_status}</td>
                    <td className="px-3 py-2 text-right space-x-1">
                      <button onClick={() => handleApprove(u.id, 'Approved')} className="px-2 py-1 rounded bg-emerald-100 text-emerald-800 font-bold cursor-pointer">
                        <Check className="w-3 h-3 inline" />
                      </button>
                      <button onClick={() => handleApprove(u.id, 'Rejected')} className="px-2 py-1 rounded bg-red-100 text-red-800 font-bold cursor-pointer">
                        <XCircle className="w-3 h-3 inline" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="lg:col-span-5 card p-5 space-y-3 max-h-[500px] overflow-y-auto">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2"><FileText className="w-4 h-4 text-civic-600" /> Audit Trail</h2>
            <div className="divide-y divide-slate-100 text-xs">
              {logs.map((l) => (
                <div key={l.id} className="py-2">
                  <div className="font-bold text-slate-900">{l.action} <span className="text-slate-500 font-normal">by {l.actor_role}</span></div>
                  <div className="text-slate-600">{l.details}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
