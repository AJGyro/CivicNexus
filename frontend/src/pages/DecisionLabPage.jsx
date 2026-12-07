import { useEffect, useState } from 'react';
import { Sliders, Info } from 'lucide-react';
import { api } from '../services/api';
import { useCivic } from '../context/CivicContext';
import { HonestyBadge } from '../components/HonestyBadge';

export default function DecisionLabPage() {
  const { selectedPanchayatId, addToast } = useCivic();
  const [scenarios, setScenarios] = useState([]);
  const [category, setCategory] = useState('Drainage');
  const [ward, setWard] = useState('Ward 3');
  const [budget, setBudget] = useState(350000);
  const [workforce, setWorkforce] = useState(12);
  const [days, setDays] = useState(14);
  const [result, setResult] = useState(null);

  useEffect(() => {
    api.getDecisionLabScenarios().then(setScenarios);
  }, []);

  const runSim = async (e) => {
    e?.preventDefault();
    try {
      const res = await api.simulateDecisionLab({
        panchayat_id: selectedPanchayatId,
        category,
        ward_label: ward,
        budget_inr: Number(budget),
        workforce_count: Number(workforce),
        implementation_days: Number(days),
      });
      setResult(res);
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-extrabold text-slate-900 flex items-center gap-2">
              <Sliders className="w-5 h-5 text-civic-600" /> DecisionLab — Intervention Simulator
            </h1>
            <HonestyBadge type="ai" text="MODELLED ESTIMATE" />
          </div>
          <p className="text-xs text-slate-600 mt-1">
            Compare Panchayat budget, workforce, and timeline interventions against a No-Action baseline.
          </p>
        </div>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-center gap-2">
        <Info className="w-4 h-4 text-amber-700 shrink-0" />
        <span>DecisionLab outputs are <strong>modelled estimates</strong> for strategic planning, not guaranteed real-world outcomes.</span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <form onSubmit={runSim} className="lg:col-span-5 card p-5 space-y-3 text-xs">
          <div className="font-bold text-slate-800">Preset Scenarios</div>
          <div className="flex flex-wrap gap-1.5">
            {scenarios.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => {
                  setCategory(s.category);
                  setWard(s.ward_label);
                  setBudget(s.budget_inr);
                  setWorkforce(s.workforce_count);
                  setDays(s.implementation_days);
                }}
                className="px-2.5 py-1 rounded bg-slate-100 hover:bg-civic-50 text-slate-700 font-semibold cursor-pointer"
              >
                {s.title}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Category</label>
              <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white">
                {['Drainage', 'Water', 'Roads', 'Sanitation', 'Street Lighting'].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Ward</label>
              <select value={ward} onChange={(e) => setWard(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white">
                {[1,2,3,4,5,6,7,8,9].map((n) => <option key={n} value={`Ward ${n}`}>Ward {n}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">Budget (INR ₹)</label>
            <input type="number" min={10000} step={10000} value={budget} onChange={(e) => setBudget(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Workforce (Crew)</label>
              <input type="number" min={1} max={200} value={workforce} onChange={(e) => setWorkforce(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Implementation Days</label>
              <input type="number" min={1} max={180} value={days} onChange={(e) => setDays(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg" />
            </div>
          </div>

          <button type="submit" className="btn-primary w-full text-xs py-2.5">Run Modelled Comparison</button>
        </form>

        <div className="lg:col-span-7 space-y-4">
          {result ? (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="card p-4 border-l-4 border-l-red-500 space-y-1">
                  <div className="text-xs font-bold text-red-700">{result.no_action_scenario.label}</div>
                  <div className="text-2xl font-extrabold text-slate-900">{result.no_action_scenario.projected_risk_pct}% Risk</div>
                  <div className="text-xs text-slate-600">{result.no_action_scenario.note}</div>
                </div>
                <div className="card p-4 border-l-4 border-l-emerald-600 space-y-1">
                  <div className="text-xs font-bold text-emerald-700">{result.intervention_scenario.label}</div>
                  <div className="text-2xl font-extrabold text-emerald-700">{result.intervention_scenario.projected_risk_pct}% Risk</div>
                  <div className="text-xs text-slate-700">
                    Risk Reduction: <strong>-{result.intervention_scenario.risk_reduction_pct}%</strong> • Recurrence Reduction: <strong>-{result.intervention_scenario.recurrence_reduction_pct}%</strong>
                  </div>
                </div>
              </div>

              <div className="card p-5 grid grid-cols-2 gap-4 text-xs">
                <div>
                  <div className="text-slate-500">Estimated Beneficiaries</div>
                  <div className="text-xl font-extrabold text-slate-900">{result.intervention_scenario.estimated_beneficiaries.toLocaleString('en-IN')}</div>
                </div>
                <div>
                  <div className="text-slate-500">Modelled Impact per ₹1,000</div>
                  <div className="text-xl font-extrabold text-civic-700">{result.intervention_scenario.impact_per_1000_inr} pts</div>
                </div>
              </div>

              <div className="card p-5 text-xs space-y-2">
                <div className="font-bold text-slate-900">Short-Term &amp; Long-Term Recommendations</div>
                <div><strong>Short-Term:</strong> {result.recommendations.short_term}</div>
                <div><strong>Long-Term:</strong> {result.recommendations.long_term}</div>
              </div>
            </>
          ) : (
            <div className="card p-8 text-center text-xs text-slate-500">
              Adjust budget, workforce, and timeline on the left and click <strong>Run Modelled Comparison</strong>.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
