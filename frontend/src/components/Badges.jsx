import React from 'react';

const STATUS_STYLES = {
  open: 'bg-amber-50 text-amber-700 border-amber-200',
  available: 'bg-sky-50 text-sky-700 border-sky-200',
  matched: 'bg-red-50 text-red-700 border-red-200',
  verification_pending: 'bg-rose-50 text-red-700 border-red-200',
  pending_admin: 'bg-rose-50 text-red-700 border-red-200',
  pending_user: 'bg-amber-50 text-amber-700 border-amber-200',
  not_started: 'bg-slate-100 text-slate-600 border-slate-200',
  verified: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  recovered: 'bg-teal-50 text-teal-800 border-teal-200',
  rejected: 'bg-rose-50 text-rose-700 border-rose-200',
  high: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  medium: 'bg-amber-50 text-amber-700 border-amber-200',
  low: 'bg-slate-100 text-slate-600 border-slate-200',
};

export function StatusBadge({ value, label }) {
  const key = (value || '').toLowerCase();
  const style = STATUS_STYLES[key] || 'bg-slate-100 text-slate-700 border-slate-200';
  const text = label || (value || '').replace(/_/g, ' ');
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${style}`}>
      {text}
    </span>
  );
}

export function ScoreBar({ label, score, colorClass = 'bg-red-600', weight }) {
  const pct = Math.round((score || 0) * 100);
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-slate-700">
          {label} {weight !== undefined && <span className="text-slate-400">({Math.round(weight * 100)}%)</span>}
        </span>
        <span className="font-bold text-slate-900">{pct}%</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${colorClass}`}
          style={{ width: `${Math.max(4, pct)}%` }}
        />
      </div>
    </div>
  );
}
