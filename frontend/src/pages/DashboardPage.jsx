import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Cpu,
  MapPin,
  PackageCheck,
  PackageSearch,
  Sparkles,
} from 'lucide-react';
import { api } from '../services/api';
import { StatusBadge } from '../components/Badges';

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getDashboard()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-40 rounded-3xl bg-slate-200" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-2xl bg-slate-200" />
          ))}
        </div>
      </div>
    );
  }

  const stats = data?.stats || {};
  const agentStatus = data?.agent_status || {};

  const kpis = [
    {
      label: 'Total Lost Items',
      value: stats.total_lost_items ?? 0,
      icon: PackageSearch,
      accent: 'from-red-600 to-red-700',
      sub: 'Reported by campus community',
    },
    {
      label: 'Total Found Items',
      value: stats.total_found_items ?? 0,
      icon: PackageCheck,
      accent: 'from-red-500 to-rose-600',
      sub: 'Logged & awaiting claims',
    },
    {
      label: 'Potential AI Matches',
      value: stats.potential_matches ?? 0,
      icon: Sparkles,
      accent: 'from-rose-600 to-red-700',
      sub: 'Cross-modal agent candidates',
    },
    {
      label: 'Successfully Recovered',
      value: stats.recovered_items ?? 0,
      icon: CheckCircle2,
      accent: 'from-emerald-600 to-teal-600',
      sub: 'Verified & returned to owners',
    },
  ];

  return (
    <div className="space-y-7">
      {/* Hero Banner */}
      <div className="relative overflow-hidden rounded-3xl gradient-navy text-white p-6 sm:p-8 shadow-xl">
        <div className="absolute -right-12 -top-12 w-64 h-64 rounded-full bg-red-400/20 blur-3xl pointer-events-none" />
        <div className="absolute right-24 -bottom-16 w-56 h-56 rounded-full bg-white/10 blur-3xl pointer-events-none" />
        <div className="relative flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 text-red-100 text-xs font-semibold border border-white/15 mb-3">
              <Cpu className="w-3.5 h-3.5" />
              {agentStatus.orchestrator || 'Multi-Agent AI Orchestrator'}
            </span>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
              The Lost & Found Detective
            </h1>
            <p className="text-red-100/90 mt-2 text-sm sm:text-base">
              Lost something? Let AI find it. Vision embeddings, semantic NLP, campus proximity, and temporal reasoning collaborate automatically on every report.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 shrink-0">
            <Link
              to="/report-lost"
              className="px-5 py-2.5 rounded-xl bg-white text-navy-900 font-semibold text-sm shadow-lg hover:bg-red-50 transition flex items-center gap-2"
            >
              <PackageSearch className="w-4 h-4 text-red-600" />
              Report Lost Item
            </Link>
            <Link
              to="/report-found"
              className="px-5 py-2.5 rounded-xl gradient-primary text-white font-semibold text-sm shadow-lg shadow-red-500/30 hover:opacity-95 transition flex items-center gap-2"
            >
              <PackageCheck className="w-4 h-4" />
              Report Found Item
            </Link>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div
              key={kpi.label}
              className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md transition"
            >
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    {kpi.label}
                  </p>
                  <p className="text-3xl font-extrabold text-slate-900 mt-1.5">{kpi.value}</p>
                  <p className="text-xs text-slate-400 mt-1">{kpi.sub}</p>
                </div>
                <div className={`w-11 h-11 rounded-2xl bg-gradient-to-br ${kpi.accent} flex items-center justify-center text-white shadow-md`}>
                  <Icon className="w-5 h-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Active AI Pipeline Strip */}
      <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-red-50 text-red-600 flex items-center justify-center">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">Active Collaborating AI Engines</h2>
              <p className="text-xs text-slate-500">
                Vision: <span className="font-medium text-slate-700">{agentStatus.image_model}</span> • NLP:{' '}
                <span className="font-medium text-slate-700">{agentStatus.nlp_model}</span>
              </p>
            </div>
          </div>
          {agentStatus.weights && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-lg bg-red-50 text-red-700 font-semibold">
                Image {Math.round(agentStatus.weights.image * 100)}%
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-red-50 text-red-700 font-semibold">
                Description {Math.round(agentStatus.weights.description * 100)}%
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-rose-50 text-red-700 font-semibold">
                Location {Math.round(agentStatus.weights.location * 100)}%
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-teal-50 text-teal-700 font-semibold">
                Time {Math.round(agentStatus.weights.time * 100)}%
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Main 3-Column Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Lost Reports */}
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-slate-900 flex items-center gap-2">
              <PackageSearch className="w-4 h-4 text-red-600" />
              Recent Lost Reports
            </h3>
            <Link to="/browse" className="text-xs font-semibold text-red-600 hover:underline flex items-center gap-1">
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="space-y-3">
            {(data?.recent_lost_reports || []).map((item) => (
              <div key={item.id} className="flex items-center gap-3 p-2.5 rounded-xl hover:bg-slate-50 border border-slate-100 transition">
                {item.image_path ? (
                  <img
                    src={item.image_path}
                    alt={item.item_name}
                    className="w-12 h-12 rounded-xl object-cover border border-slate-200 shrink-0"
                  />
                ) : (
                  <div className="w-12 h-12 rounded-xl bg-slate-100 flex items-center justify-center text-slate-400 shrink-0">
                    <PackageSearch className="w-5 h-5" />
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-slate-900 truncate">{item.item_name}</p>
                  <p className="text-xs text-slate-500 flex items-center gap-1 truncate">
                    <MapPin className="w-3 h-3 shrink-0" /> {item.location_name} • {item.date_lost}
                  </p>
                </div>
                <StatusBadge value={item.status} />
              </div>
            ))}
          </div>
        </div>

        {/* Recent Found Reports */}
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-slate-900 flex items-center gap-2">
              <PackageCheck className="w-4 h-4 text-red-600" />
              Recent Found Reports
            </h3>
            <Link to="/browse" className="text-xs font-semibold text-red-600 hover:underline flex items-center gap-1">
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="space-y-3">
            {(data?.recent_found_reports || []).map((item) => (
              <div key={item.id} className="flex items-center gap-3 p-2.5 rounded-xl hover:bg-slate-50 border border-slate-100 transition">
                {item.image_path ? (
                  <img
                    src={item.image_path}
                    alt={item.item_name}
                    className="w-12 h-12 rounded-xl object-cover border border-slate-200 shrink-0"
                  />
                ) : (
                  <div className="w-12 h-12 rounded-xl bg-slate-100 flex items-center justify-center text-slate-400 shrink-0">
                    <PackageCheck className="w-5 h-5" />
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-slate-900 truncate">{item.item_name}</p>
                  <p className="text-xs text-slate-500 flex items-center gap-1 truncate">
                    <MapPin className="w-3 h-3 shrink-0" /> {item.location_name} • {item.date_found}
                  </p>
                </div>
                <StatusBadge value={item.status} />
              </div>
            ))}
          </div>
        </div>

        {/* AI Matching Activity */}
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-slate-900 flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-red-600" />
              AI Matching Activity
            </h3>
            <Link to="/matches" className="text-xs font-semibold text-red-600 hover:underline flex items-center gap-1">
              Open Matches <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="space-y-3">
            {(data?.ai_matching_activity || []).map((act) => (
              <Link
                key={act.match_id}
                to="/matches"
                className="block p-3 rounded-xl bg-slate-50/70 hover:bg-red-50/60 border border-slate-100 transition"
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold text-slate-900 truncate">
                    {act.lost_item_name} ↔ {act.found_item_name}
                  </p>
                  <span className="text-xs font-extrabold text-red-700 shrink-0">
                    {Math.round(act.overall_score * 100)}% est.
                  </span>
                </div>
                <div className="flex items-center justify-between mt-1.5">
                  <span className="text-[11px] text-slate-500 truncate">{act.location}</span>
                  <StatusBadge value={act.confidence_level} />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
