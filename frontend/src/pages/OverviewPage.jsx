import { Link } from 'react-router-dom';
import {
  Users,
  Grid3X3,
  Building2,
  IndianRupee,
  AlertCircle,
  Flame,
  Repeat,
  MapPin,
  Brain,
  ArrowRight,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ComposedChart,
  Line,
  Legend,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { useCivic } from '../context/CivicContext';
import { HonestyBadge } from '../components/HonestyBadge';

const COLORS = ['#006fc7', '#36a8f8', '#2f7a44', '#f59e0b', '#dc2626', '#7c3aed', '#64748b'];

const formatINR = (val) => {
  if (val === null || val === undefined) return 'Data unavailable';
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(val);
};

export default function OverviewPage() {
  const { dashboard, loading } = useCivic();

  if (loading || !dashboard) {
    return <div className="card p-8 text-sm text-slate-500">Loading Panchayat baseline & AI analytics...</div>;
  }

  const { panchayat, kpis, category_distribution, development_activity, monthly_trends, ward_distribution, ai_insights } = dashboard;

  const kpiList = [
    { label: 'Population (2011 Census)', value: kpis.population_2011 ? kpis.population_2011.toLocaleString('en-IN') : 'Data unavailable', icon: Users, badge: panchayat.verification_status === 'verified_official' ? 'official' : 'synthetic', badgeText: panchayat.verification_status === 'verified_official' ? 'OFFICIAL DATA' : 'UNVERIFIED SECONDARY' },
    { label: 'Wards (GIS Modelled)', value: kpis.wards ?? 'Data unavailable', icon: Grid3X3, badge: 'synthetic', badgeText: 'MODELLED ZONES' },
    { label: 'Works (Template / CSV)', value: kpis.government_works, icon: Building2, badge: 'synthetic', badgeText: 'SYNTHETIC TEMPLATE' },
    { label: 'Sample Work Value', value: formatINR(kpis.total_work_value_inr), icon: IndianRupee, badge: 'synthetic', badgeText: 'SYNTHETIC TEMPLATE' },
    { label: 'Open Issues', value: kpis.open_issues, icon: AlertCircle, badge: 'synthetic' },
    { label: 'High Priority', value: kpis.high_priority, icon: Flame, badge: 'ai' },
    { label: 'Recurring Problems', value: kpis.recurring_problems, icon: Repeat, badge: 'ai' },
    { label: 'Risk Hotspots', value: kpis.risk_hotspots, icon: MapPin, badge: 'ai' },
  ];

  return (
    <div className="space-y-6">
      {/* Official Panchayat Baseline Header */}
      <div className="card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-extrabold text-slate-900">{panchayat.name} Gram Panchayat</h1>
            <HonestyBadge
              type={panchayat.verification_status === 'verified_official' ? 'official' : 'synthetic'}
              text={panchayat.verification_status === 'verified_official' ? 'OFFICIAL LGD / CENSUS' : 'SECONDARY BASELINE (VERIFY ON LGD)'}
            />
          </div>
          <p className="text-xs text-slate-600">
            LGD Code: <strong>{panchayat.lgd_code || 'Pending'}</strong> • Census 2011 Code: <strong>{panchayat.census_2011_code || 'Data unavailable'}</strong> • {panchayat.block} Block, {panchayat.district} District, {panchayat.state}
          </p>
          {panchayat.population_note && (
            <p className="text-[11px] text-slate-500">{panchayat.population_note}</p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Link to="/decisionlab" className="btn-primary text-xs">
            DecisionLab Simulator
          </Link>
          <Link to="/governance" className="btn-secondary text-xs">
            Governance Hub
          </Link>
          <Link to="/citizen" className="btn-secondary text-xs">
            Citizen Portal
          </Link>
        </div>
      </div>

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiList.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="kpi-card flex flex-col justify-between gap-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">{k.label}</div>
                  <div className="text-2xl font-extrabold text-slate-900 mt-1">{k.value}</div>
                </div>
                <div className="p-2 rounded-lg bg-slate-100 text-slate-700">
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div>
                <HonestyBadge type={k.badge} text={k.badgeText} />
              </div>
            </div>
          );
        })}
      </div>

      {/* Transition Value Proposition Strip */}
      <div className="card p-4 bg-civic-50/50 border-civic-200 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <Brain className="w-5 h-5 text-civic-700 shrink-0 mt-0.5" />
          <div className="text-xs text-slate-700 leading-relaxed">
            <strong className="text-slate-900">CIVICNEXUS Intelligence Layer:</strong> Moves Panchayat governance from <em>reactive complaint tracking</em> toward <strong>data-driven, preventive, and multi-stakeholder decision support</strong>. Authorised officials retain final decision-making authority.
          </div>
        </div>
        <Link to="/reports" className="text-xs font-bold text-civic-700 hover:underline inline-flex items-center gap-1 shrink-0">
          Village Priority Report <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* AI Insights */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {ai_insights.map((ins, i) => (
          <div key={i} className="card p-4 border-l-4 border-l-civic-600 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-900">{ins.title}</span>
              <HonestyBadge type="ai" text={ins.badge} />
            </div>
            <p className="text-xs text-slate-700 leading-relaxed">{ins.text}</p>
          </div>
        ))}
      </div>

      {/* Charts 2x2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Problem Categories</h2>
              <p className="text-xs text-slate-500">Classified by TF-IDF + Multilingual Rules</p>
            </div>
            <HonestyBadge type="synthetic" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={category_distribution.slice(0, 7)} dataKey="value" nameKey="name" innerRadius={50} outerRadius={84}>
                  {category_distribution.slice(0, 7).map((entry, idx) => (
                    <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Monthly Issues vs Official IMD Rainfall (mm)</h2>
              <p className="text-xs text-slate-500">IMD 1991–2020 Normals overlaid with synthetic issue trends</p>
            </div>
            <HonestyBadge type="official" text="IMD + SYNTHETIC" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={monthly_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar yAxisId="left" dataKey="Drainage" fill="#006fc7" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="left" dataKey="Water" fill="#36a8f8" radius={[4, 4, 0, 0]} />
                <Line yAxisId="right" type="monotone" dataKey="IMD_Rainfall_mm" name="IMD Rainfall (mm)" stroke="#dc2626" strokeWidth={2.5} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Ward-Wise Issue Concentration (Wards 1–9)</h2>
              <p className="text-xs text-slate-500">Geospatial density across modelled Panchayat wards</p>
            </div>
            <HonestyBadge type="ai" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={ward_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="ward" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#006fc7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Development Activity Breakdown</h2>
              <p className="text-xs text-slate-500">Share of public Panchayat works by category</p>
            </div>
            <HonestyBadge type="official" text="WORK BASELINE" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={development_activity} layout="vertical" margin={{ left: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="category" type="category" tick={{ fontSize: 11 }} width={85} />
                <Tooltip formatter={(v) => [`${v}%`, 'Share']} />
                <Bar dataKey="percentage" fill="#2f7a44" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

