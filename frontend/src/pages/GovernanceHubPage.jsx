import { useEffect, useState } from 'react';
import { Calendar, MessageSquare, Megaphone, Landmark, Clock } from 'lucide-react';
import { api } from '../services/api';
import { useCivic } from '../context/CivicContext';
import { HonestyBadge } from '../components/HonestyBadge';

export default function GovernanceHubPage() {
  const { selectedPanchayatId, refreshTick, triggerRefresh, addToast } = useCivic();
  const [meetings, setMeetings] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [announcements, setAnnouncements] = useState([]);
  const [assets, setAssets] = useState([]);
  const [sla, setSla] = useState(null);

  const [sugTitle, setSugTitle] = useState('');
  const [sugWard, setSugWard] = useState('Ward 3');
  const [sugSector, setSugSector] = useState('Drainage');
  const [sugDesc, setSugDesc] = useState('');

  useEffect(() => {
    Promise.all([
      api.getGramSabha(selectedPanchayatId),
      api.getGpdpSuggestions(selectedPanchayatId),
      api.getAnnouncements(selectedPanchayatId),
      api.getAssets(selectedPanchayatId),
      api.getSlaSummary(selectedPanchayatId),
    ]).then(([m, s, a, as, sl]) => {
      setMeetings(m);
      setSuggestions(s);
      setAnnouncements(a);
      setAssets(as);
      setSla(sl);
    });
  }, [selectedPanchayatId, refreshTick]);

  const handleSuggest = async (e) => {
    e.preventDefault();
    try {
      await api.createGpdpSuggestion({
        panchayat_id: selectedPanchayatId,
        ward_label: sugWard,
        sector: sugSector,
        title: sugTitle,
        description: sugDesc,
      });
      setSugTitle('');
      setSugDesc('');
      addToast('GPDP suggestion submitted for Gram Sabha review', 'success');
      triggerRefresh();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">Meri Panchayat Governance Hub</h1>
          <p className="text-xs text-slate-600">Gram Sabha schedules &amp; minutes, GPDP citizen suggestions, announcements, assets, and SLA monitoring.</p>
        </div>
        <HonestyBadge type="synthetic" text="PROTOTYPE + USER SUBMISSIONS" />
      </div>

      {/* SLA Monitoring Strip */}
      {sla && (
        <div className="card p-4 bg-amber-50/70 border-amber-200 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2 font-bold text-amber-900">
            <Clock className="w-4 h-4 text-amber-700" />
            SLA &amp; Escalation Monitor: {sla.overdue_sla_count} of {sla.active_issues} active issues exceed 72h SLA
          </div>
          <span className="text-amber-800">Top overdue: {sla.overdue_issues.slice(0, 3).map((o) => `${o.issue_id} (${o.days_pending}d)`).join(', ')}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Gram Sabha */}
        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2"><Calendar className="w-4 h-4 text-civic-600" /> Gram Sabha Schedules &amp; Minutes</h2>
          {meetings.map((m) => (
            <div key={m.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
              <div className="flex justify-between font-bold text-slate-900">
                <span>{m.title}</span>
                <span className="text-civic-700">{m.meeting_date}</span>
              </div>
              <div className="text-slate-600">Venue: {m.venue} • Status: <strong>{m.status}</strong></div>
              <div className="text-slate-700 whitespace-pre-line">{m.agenda}</div>
              {m.minutes_summary && <div className="pt-1 border-t border-slate-200 text-emerald-800 font-medium">Minutes: {m.minutes_summary}</div>}
            </div>
          ))}
        </div>

        {/* Public Announcements */}
        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2"><Megaphone className="w-4 h-4 text-civic-600" /> Public Announcements &amp; Notices</h2>
          {announcements.map((a) => (
            <div key={a.id} className="p-3 rounded-lg bg-civic-50/50 border border-civic-200 text-xs space-y-1">
              <div className="flex justify-between font-bold text-slate-900">
                <span>{a.title}</span>
                <span className="text-slate-500">{a.published_date}</span>
              </div>
              <p className="text-slate-700">{a.body}</p>
            </div>
          ))}

          <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2 pt-2"><Landmark className="w-4 h-4 text-gov-600" /> Panchayat Assets</h3>
          <div className="space-y-1.5 text-xs">
            {assets.map((as) => (
              <div key={as.id} className="flex justify-between p-2 rounded bg-slate-50 border border-slate-200">
                <span><strong>{as.asset_name}</strong> ({as.ward_label})</span>
                <span className="font-semibold text-slate-700">{as.condition}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Citizen GPDP Suggestions */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <form onSubmit={handleSuggest} className="lg:col-span-5 card p-5 space-y-3 text-xs">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2"><MessageSquare className="w-4 h-4 text-civic-600" /> Suggest Work for GPDP</h2>
          <input required value={sugTitle} onChange={(e) => setSugTitle(e.target.value)} placeholder="Suggestion title" className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
          <div className="grid grid-cols-2 gap-2">
            <select value={sugWard} onChange={(e) => setSugWard(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg bg-white">
              {[1,2,3,4,5,6,7,8,9].map((n) => <option key={n} value={`Ward ${n}`}>Ward {n}</option>)}
            </select>
            <select value={sugSector} onChange={(e) => setSugSector(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg bg-white">
              {['Drainage', 'Water', 'Roads', 'Street Lighting', 'Education', 'Sanitation'].map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <textarea required rows={3} value={sugDesc} onChange={(e) => setSugDesc(e.target.value)} placeholder="Explain community benefit..." className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
          <button type="submit" className="btn-primary text-xs w-full py-2">Submit GPDP Suggestion</button>
        </form>

        <div className="lg:col-span-7 card p-5 space-y-3">
          <h2 className="text-sm font-bold text-slate-900">Submitted Citizen GPDP Suggestions ({suggestions.length})</h2>
          {suggestions.length === 0 ? (
            <p className="text-xs text-slate-500">No citizen suggestions submitted yet for this Panchayat.</p>
          ) : (
            <div className="divide-y divide-slate-100 text-xs">
              {suggestions.map((s) => (
                <div key={s.id} className="py-2.5 flex justify-between gap-2">
                  <div>
                    <div className="font-bold text-slate-900">{s.title} ({s.ward_label} • {s.sector})</div>
                    <div className="text-slate-600">{s.description}</div>
                  </div>
                  <span className="px-2 py-0.5 rounded bg-slate-100 font-semibold h-fit">{s.status}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
