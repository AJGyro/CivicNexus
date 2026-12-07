import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { UserCheck, Check, XCircle, Shield } from 'lucide-react';
import { api } from '../services/api';
import { useCivic } from '../context/CivicContext';
import { HonestyBadge } from '../components/HonestyBadge';

export default function ResolverMatchingPage() {
  const { selectedPanchayatId, refreshTick, triggerRefresh, addToast } = useCivic();
  const [searchParams] = useSearchParams();
  const [issues, setIssues] = useState([]);
  const [selectedIssueId, setSelectedIssueId] = useState(searchParams.get('issue') || '');
  const [matchResult, setMatchResult] = useState(null);
  const [loadingMatch, setLoadingMatch] = useState(false);
  const [overrideReason, setOverrideReason] = useState('');

  useEffect(() => {
    api.getIssues(selectedPanchayatId).then((list) => {
      setIssues(list);
      const preferred = searchParams.get('issue');
      if (preferred && list.some((i) => i.issue_id === preferred)) {
        setSelectedIssueId(preferred);
      } else {
        const edu = list.find((i) => i.category === 'Education' && i.status !== 'Resolved');
        setSelectedIssueId(edu?.issue_id || list[0]?.issue_id || '');
      }
    });
  }, [selectedPanchayatId, refreshTick, searchParams]);

  useEffect(() => {
    if (!selectedIssueId) return;
    setLoadingMatch(true);
    api
      .matchResolver(selectedIssueId)
      .then(setMatchResult)
      .catch((e) => addToast(e.message, 'error'))
      .finally(() => setLoadingMatch(false));
  }, [selectedIssueId, addToast]);

  const handleDecision = async (orgId, decision) => {
    if ((decision === 'Reject' || decision === 'Reassign') && !overrideReason.trim()) {
      addToast('Please enter an override / reassignment reason for the audit log.', 'warning');
      return;
    }
    try {
      const res = await api.approveResolver({
        issue_id: selectedIssueId,
        organisation_id: orgId,
        decision,
        override_reason: overrideReason.trim() || null,
      });
      addToast(`${decision}: ${selectedIssueId} → ${res.assigned_resolver || res.status}`, 'success');
      setOverrideReason('');
      triggerRefresh();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const trackBadge = (t) => {
    if (t === 'EMERGENCY') return 'bg-red-100 text-red-800 border-red-200';
    if (t === 'STATUTORY') return 'bg-civic-100 text-civic-800 border-civic-200';
    return 'bg-gov-100 text-gov-800 border-gov-200';
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-extrabold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-5 h-5 text-civic-600" /> Intelligent Resolver Matching
            </h1>
            <HonestyBadge type="ai" />
          </div>
          <p className="text-xs text-slate-600 mt-1">
            Policy-driven three-track routing (EMERGENCY / STATUTORY / SUPPORT). AI recommends; Panchayat officials approve.
          </p>
        </div>

        <select
          value={selectedIssueId}
          onChange={(e) => setSelectedIssueId(e.target.value)}
          className="px-3 py-2 text-xs border border-slate-300 rounded-lg bg-white max-w-md w-full font-medium"
        >
          {issues.slice(0, 45).map((i) => (
            <option key={i.issue_id} value={i.issue_id}>
              {i.issue_id} — {i.category} ({i.ward_label}) — {i.description.slice(0, 52)}
            </option>
          ))}
        </select>
      </div>

      {/* Policy Tracks & Formula */}
      <div className="card p-4 bg-slate-50/70 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="font-bold text-slate-800 flex items-center gap-1.5">
            <Shield className="w-4 h-4 text-civic-600" />
            Human-in-the-Loop Governance: AI Recommendation → Awaiting Panchayat Approval
          </span>
          <span className="font-mono text-[11px] text-slate-600">
            0.30 CategoryFit + 0.20 Coverage + 0.20 PastSuccess + 0.15 Speed + 0.10 Capacity + 0.05 Consent
          </span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5 text-[11px]">
          <div className="p-2.5 rounded-lg bg-white border border-red-200">
            <strong className="text-red-700">EMERGENCY TRACK:</strong> Immediate emergency services (108/101/112); no NGO queue delay.
          </div>
          <div className="p-2.5 rounded-lg bg-white border border-civic-200">
            <strong className="text-civic-700">STATUTORY TRACK:</strong> Panchayat / Govt Department for roads, drainage, water & infrastructure.
          </div>
          <div className="p-2.5 rounded-lg bg-white border border-gov-200">
            <strong className="text-gov-700">SUPPORT TRACK:</strong> Verified NGO / CSR / Community partner for education, welfare & livelihood.
          </div>
        </div>
      </div>

      {loadingMatch ? (
        <div className="card p-6 text-xs text-slate-500">Computing policy-driven resolver scores...</div>
      ) : (
        matchResult && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Best Match Card */}
            {matchResult.best_match && (
              <div className="lg:col-span-5 card p-5 border-2 border-civic-600 space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold uppercase text-civic-700">BEST MATCH</span>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${trackBadge(matchResult.best_match.track)}`}>
                    {matchResult.best_match.track} TRACK
                  </span>
                </div>

                <div>
                  <h2 className="text-lg font-extrabold text-slate-900">{matchResult.best_match.organisation_name}</h2>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {matchResult.best_match.category_type} • <span className="font-semibold text-amber-800">{matchResult.best_match.label_tag}</span>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-civic-50 border border-civic-200 flex items-center justify-between">
                  <div>
                    <span className="text-xs font-bold text-civic-900 block">Match Score</span>
                    <span className="text-[11px] text-civic-700">{matchResult.best_match.estimated_response_category}</span>
                  </div>
                  <span className="text-2xl font-extrabold text-civic-700">{matchResult.best_match.match_score}%</span>
                </div>

                {matchResult.best_match.scoring_factors && (
                  <div className="space-y-1.5 text-[11px]">
                    {Object.entries(matchResult.best_match.scoring_factors).map(([k, v]) => (
                      <div key={k}>
                        <div className="flex justify-between capitalize">
                          <span className="text-slate-600">{k.replace(/_/g, ' ')}</span>
                          <span className="font-bold">{v}%</span>
                        </div>
                        <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
                          <div className="h-full bg-civic-600" style={{ width: `${v}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                <input
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="Override / reassignment reason (required for Reject/Reassign)"
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
                />

                <div className="space-y-1.5">
                  <div className="text-xs font-bold text-slate-700">Why?</div>
                  {matchResult.best_match.reasons.map((r, i) => (
                    <div key={i} className="flex items-center gap-2 text-xs text-slate-800">
                      <Check className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                      <span>{r}</span>
                    </div>
                  ))}
                </div>

                <div className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-[11px] font-semibold text-amber-900">
                  Status: {matchResult.best_match.approval_status}
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => handleDecision(matchResult.best_match.organisation_id, 'Approve')}
                    className="btn-success text-xs flex-1 inline-flex items-center justify-center gap-1"
                  >
                    <Check className="w-3.5 h-3.5" /> Approve Recommendation
                  </button>
                  <button
                    onClick={() => handleDecision(matchResult.best_match.organisation_id, 'Reject')}
                    className="btn-secondary text-xs text-red-700 border-red-200 inline-flex items-center gap-1"
                  >
                    <XCircle className="w-3.5 h-3.5" /> Reject
                  </button>
                </div>
              </div>
            )}

            {/* All Eligible Candidates */}
            <div className="lg:col-span-7 space-y-3">
              <div className="text-xs text-slate-600 bg-white p-3 rounded-lg border border-slate-200">
                {matchResult.policy_note}
              </div>

              {matchResult.recommendations.map((rec, idx) => (
                <div key={rec.organisation_id} className="card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-extrabold text-slate-400">#{idx + 1}</span>
                      <span className="text-sm font-bold text-slate-900">{rec.organisation_name}</span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${trackBadge(rec.track)}`}>
                        {rec.track}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold">
                        {rec.label_tag}
                      </span>
                    </div>
                    <div className="text-xs text-slate-500">{rec.reasons.join(' • ')}</div>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <span className="text-base font-extrabold text-civic-700">{rec.match_score}%</span>
                    <button
                      onClick={() => handleDecision(rec.organisation_id, 'Approve')}
                      className="btn-primary text-xs py-1.5 px-3"
                    >
                      Approve
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )
      )}
    </div>
  );
}

