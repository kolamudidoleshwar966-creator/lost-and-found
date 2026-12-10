import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Lock,
  MapPin,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../services/AuthContext';
import { ScoreBar, StatusBadge } from '../components/Badges';

const FILTERS = [
  { id: 'all', label: 'All Matches' },
  { id: 'high', label: 'High Confidence' },
  { id: 'medium', label: 'Medium Confidence' },
  { id: 'pending_verification', label: 'Pending Verification' },
  { id: 'verified', label: 'Verified' },
  { id: 'recovered', label: 'Recovered' },
];

export default function AIMatchesPage() {
  const { user, refreshUnread } = useAuth();
  const [filterBy, setFilterBy] = useState('all');
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [rescanning, setRescanning] = useState(false);
  const [expandedId, setExpandedId] = useState(null);

  // Verification modal state
  const [activeMatch, setActiveMatch] = useState(null);
  const [answers, setAnswers] = useState({});
  const [extraDetails, setExtraDetails] = useState('');
  const [verifyBusy, setVerifyBusy] = useState(false);
  const [verifyMsg, setVerifyMsg] = useState('');
  const [verifyErr, setVerifyErr] = useState('');

  const loadMatches = async () => {
    setLoading(true);
    try {
      const data = await api.getMatches({ filter_by: filterBy });
      setMatches(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMatches();
  }, [filterBy]);

  const handleRescan = async () => {
    if (!user) return;
    setRescanning(true);
    try {
      await api.rescanMatches();
      await loadMatches();
    } catch (err) {
      console.error(err);
    } finally {
      setRescanning(false);
    }
  };

  const openVerifyModal = (m) => {
    setActiveMatch(m);
    const initial = {};
    (m.questions || []).forEach((q) => {
      initial[q.id] = '';
    });
    setAnswers(initial);
    setExtraDetails('');
    setVerifyMsg('');
    setVerifyErr('');
  };

  const handleVerifySubmit = async (e) => {
    e.preventDefault();
    if (!activeMatch) return;
    setVerifyBusy(true);
    setVerifyErr('');
    try {
      const payload = {
        answers: (activeMatch.questions || []).map((q) => ({
          question_id: q.id,
          answer_text: answers[q.id] || '',
          additional_details: extraDetails,
        })),
        additional_details: extraDetails,
      };
      await api.submitVerification(activeMatch.id, payload);
      await refreshUnread();
      await loadMatches();
      setVerifyMsg('Private verification answers submitted for administrator review.');
      setTimeout(() => {
        setActiveMatch(null);
      }, 1400);
    } catch (err) {
      setVerifyErr(err.message || 'Verification failed');
    } finally {
      setVerifyBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2.5">
            <Sparkles className="w-6 h-6 text-red-600" />
            AI-Detected Potential Matches
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Multi-agent cross-modal comparison combining CLIP vision, SentenceTransformer NLP, campus location, and time reasoning.
          </p>
        </div>
        {user && (
          <button
            onClick={handleRescan}
            disabled={rescanning}
            className="px-4 py-2.5 rounded-xl bg-navy-900 text-white text-sm font-semibold hover:bg-navy-800 transition flex items-center gap-2 w-fit disabled:opacity-60"
          >
            <RefreshCw className={`w-4 h-4 ${rescanning ? 'animate-spin' : ''}`} />
            {rescanning ? 'Running Agents...' : 'Re-Run AI Scan'}
          </button>
        )}
      </div>

      {/* Mandatory AI Estimate Disclaimer */}
      <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
        <div className="text-xs sm:text-sm text-amber-900">
          <span className="font-bold">AI Similarity Disclaimer:</span> All match percentages below are{' '}
          <span className="font-semibold">AI-generated similarity estimates</span>, never proof of ownership or identity.
          Private ownership verification and administrator approval are mandatory before any item handover.
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => (
          <button
            key={f.id}
            onClick={() => setFilterBy(f.id)}
            className={`px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold transition border ${
              filterBy === f.id
                ? 'gradient-primary text-white border-transparent shadow-sm'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Matches List */}
      {loading ? (
        <div className="space-y-4">
          {[1, 2].map((i) => (
            <div key={i} className="h-56 rounded-3xl bg-slate-200 animate-pulse" />
          ))}
        </div>
      ) : matches.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-12 text-center text-slate-500">
          No AI matches found for this filter.
        </div>
      ) : (
        <div className="space-y-5">
          {matches.map((m) => {
            const pct = Math.round((m.overall_score || 0) * 100);
            const isOwner = user && (user.id === m.lost_item.user_id || user.role === 'admin');
            const isExpanded = expandedId === m.id;

            return (
              <div
                key={m.id}
                className="bg-white rounded-3xl border border-slate-200/90 shadow-sm hover:shadow-md transition overflow-hidden"
              >
                <div className="p-5 sm:p-6">
                  {/* Top Bar */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="px-3 py-1 rounded-full gradient-primary text-white text-xs font-extrabold shadow-sm">
                        {pct}% AI Similarity Estimate
                      </span>
                      <StatusBadge value={m.confidence_level} label={`${m.confidence_level} confidence`} />
                      <StatusBadge value={m.status} label={`Match: ${m.status}`} />
                      <StatusBadge
                        value={m.verification_status}
                        label={`Verification: ${m.verification_status.replace(/_/g, ' ')}`}
                      />
                    </div>

                    {isOwner && m.verification_status !== 'verified' && m.status !== 'recovered' && (
                      <button
                        onClick={() => openVerifyModal(m)}
                        className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-bold shadow-sm transition flex items-center gap-1.5"
                      >
                        <ShieldCheck className="w-4 h-4" />
                        {m.verification_status === 'pending_admin'
                          ? 'Verification Submitted (Add Info)'
                          : 'Verify Ownership'}
                      </button>
                    )}
                  </div>

                  {/* Comparison Grid */}
                  <div className="grid lg:grid-cols-12 gap-6 pt-5 items-center">
                    {/* Lost Item */}
                    <div className="lg:col-span-4 flex items-start gap-3.5 p-3.5 rounded-2xl bg-red-50/50 border border-red-200/70">
                      <div className="w-20 h-20 rounded-xl bg-white border border-slate-200 overflow-hidden shrink-0">
                        {m.lost_item.image_path ? (
                          <img src={m.lost_item.image_path} alt={m.lost_item.item_name} className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-[10px] text-slate-400">No Photo</div>
                        )}
                      </div>
                      <div className="min-w-0">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-red-700">Lost Report</span>
                        <h3 className="font-bold text-slate-900 text-sm truncate">{m.lost_item.item_name}</h3>
                        <p className="text-xs text-slate-600 line-clamp-2 mt-0.5">{m.lost_item.description}</p>
                        <p className="text-[11px] text-slate-500 mt-1.5 flex items-center gap-1">
                          <MapPin className="w-3 h-3" /> {m.lost_item.location_name} • {m.lost_item.date_lost}
                        </p>
                      </div>
                    </div>

                    {/* Found Item */}
                    <div className="lg:col-span-4 flex items-start gap-3.5 p-3.5 rounded-2xl bg-rose-50/50 border border-rose-200/70">
                      <div className="w-20 h-20 rounded-xl bg-white border border-slate-200 overflow-hidden shrink-0">
                        {m.found_item.image_path ? (
                          <img src={m.found_item.image_path} alt={m.found_item.item_name} className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-[10px] text-slate-400">No Photo</div>
                        )}
                      </div>
                      <div className="min-w-0">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-red-700">Found Report</span>
                        <h3 className="font-bold text-slate-900 text-sm truncate">{m.found_item.item_name}</h3>
                        <p className="text-xs text-slate-600 line-clamp-2 mt-0.5">{m.found_item.description}</p>
                        <p className="text-[11px] text-slate-500 mt-1.5 flex items-center gap-1">
                          <MapPin className="w-3 h-3" /> {m.found_item.location_name} • {m.found_item.date_found}
                        </p>
                      </div>
                    </div>

                    {/* 4-Agent Score Bars */}
                    <div className="lg:col-span-4 space-y-2.5">
                      <ScoreBar
                        label="Visual Similarity"
                        score={m.image_similarity}
                        weight={m.weights_used?.image}
                        colorClass="bg-red-600"
                      />
                      <ScoreBar
                        label="Description NLP"
                        score={m.description_similarity}
                        weight={m.weights_used?.description}
                        colorClass="bg-red-600"
                      />
                      <ScoreBar
                        label="Location Compatibility"
                        score={m.location_similarity}
                        weight={m.weights_used?.location}
                        colorClass="bg-rose-600"
                      />
                      <ScoreBar
                        label="Time Compatibility"
                        score={m.time_similarity}
                        weight={m.weights_used?.time}
                        colorClass="bg-teal-600"
                      />
                    </div>
                  </div>

                  {/* Expandable Multi-Agent Reasoning */}
                  <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                    <div className="flex flex-wrap gap-1.5 text-[11px]">
                      {(m.explanation?.shared_brands || []).map((b) => (
                        <span key={b} className="px-2 py-0.5 rounded-md bg-red-50 text-red-700 font-semibold">
                          Brand: {b}
                        </span>
                      ))}
                      {(m.explanation?.shared_colors || []).map((c) => (
                        <span key={c} className="px-2 py-0.5 rounded-md bg-rose-50 text-red-700 font-semibold">
                          Color: {c}
                        </span>
                      ))}
                    </div>
                    <button
                      onClick={() => setExpandedId(isExpanded ? null : m.id)}
                      className="text-xs font-semibold text-slate-600 hover:text-slate-900 flex items-center gap-1"
                    >
                      <Cpu className="w-3.5 h-3.5" />
                      Agent Reasoning
                      {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>
                  </div>

                  {isExpanded && (
                    <div className="mt-3 p-4 rounded-2xl bg-slate-50 border border-slate-200/80 text-xs text-slate-700 space-y-2">
                      <div><strong>Orchestrator:</strong> {m.explanation?.orchestrator_engine}</div>
                      <div><strong>Image Agent:</strong> {m.explanation?.image_reason}</div>
                      <div><strong>NLP Agent:</strong> {m.explanation?.nlp_reason}</div>
                      <div><strong>Location Agent:</strong> {m.explanation?.location_reason}</div>
                      <div><strong>Time Agent:</strong> {m.explanation?.time_reason}</div>
                      {m.explanation?.agent_trace?.length > 0 && (
                        <div className="pt-2 border-t border-slate-200">
                          <strong>Execution Trace:</strong>
                          <div className="flex flex-wrap gap-1.5 mt-1">
                            {m.explanation.agent_trace.map((step, idx) => (
                              <span key={idx} className="px-2 py-1 rounded-lg bg-white border border-slate-200 font-mono text-[11px]">
                                {idx + 1}. {step}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Private Ownership Verification Modal */}
      {activeMatch && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 sm:p-7 shadow-2xl border border-slate-200 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-4 mb-4">
              <div>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-red-50 text-red-700">
                  <Lock className="w-3 h-3" /> Private Ownership Verification
                </span>
                <h3 className="text-lg font-bold text-slate-900 mt-1.5">
                  Verify "{activeMatch.lost_item.item_name}"
                </h3>
              </div>
              <button onClick={() => setActiveMatch(null)} className="p-1 text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <p className="text-xs text-slate-500 mb-4">
              Answer the private questions below. Our Ownership Verification Agent compares your answers with confidential details stored by the finder, and an administrator will review your claim.
            </p>

            {verifyMsg && (
              <div className="mb-4 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                {verifyMsg}
              </div>
            )}
            {verifyErr && (
              <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
                {verifyErr}
              </div>
            )}

            <form onSubmit={handleVerifySubmit} className="space-y-4">
              {(activeMatch.questions || []).map((q, idx) => (
                <div key={q.id}>
                  <label className="block text-xs font-semibold text-slate-800 mb-1.5">
                    Question {idx + 1}: {q.question_text}
                  </label>
                  <textarea
                    rows={2}
                    required
                    value={answers[q.id] || ''}
                    onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                    placeholder="Enter specific private identifying details..."
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
                  />
                </div>
              ))}

              <div>
                <label className="block text-xs font-semibold text-slate-800 mb-1.5">
                  Additional Proof / Identifying Notes (Optional)
                </label>
                <textarea
                  rows={2}
                  value={extraDetails}
                  onChange={(e) => setExtraDetails(e.target.value)}
                  placeholder="Receipt info, unique serial digits, or exact circumstance..."
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
                />
              </div>

              <div className="flex justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={() => setActiveMatch(null)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-semibold text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={verifyBusy}
                  className="px-5 py-2 rounded-xl gradient-primary text-white text-sm font-semibold shadow-md disabled:opacity-60"
                >
                  {verifyBusy ? 'Evaluating...' : 'Submit Private Verification'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
