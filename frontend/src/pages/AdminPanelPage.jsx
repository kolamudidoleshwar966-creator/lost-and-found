import React, { useEffect, useState } from 'react';
import {
  BarChart3,
  CheckCircle2,
  MapPin,
  Plus,
  ShieldCheck,
  Sliders,
  Trash2,
  Users,
  XCircle,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../services/AuthContext';
import { StatusBadge } from '../components/Badges';

const TABS = [
  { id: 'overview', label: 'Analytics', icon: BarChart3 },
  { id: 'verifications', label: 'Verifications & Matches', icon: ShieldCheck },
  { id: 'recoveries', label: 'Recoveries', icon: CheckCircle2 },
  { id: 'reports', label: 'All Reports', icon: MapPin },
  { id: 'users', label: 'Users', icon: Users },
  { id: 'locations', label: 'Campus Locations', icon: MapPin },
  { id: 'config', label: 'AI Weights', icon: Sliders },
];

export default function AdminPanelPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [verifications, setVerifications] = useState([]);
  const [recoveries, setRecoveries] = useState([]);
  const [lostItems, setLostItems] = useState([]);
  const [foundItems, setFoundItems] = useState([]);
  const [users, setUsers] = useState([]);
  const [locations, setLocations] = useState([]);
  const [config, setConfig] = useState(null);
  const [msg, setMsg] = useState('');

  const [newLoc, setNewLoc] = useState({
    name: '',
    building_code: '',
    zone: 'Central Campus',
    latitude: '37.4270',
    longitude: '-122.1700',
    nearby_locations: '',
    description: '',
  });

  const loadAll = async () => {
    try {
      const [ov, ver, rec, l, f, u, locs, cfg] = await Promise.all([
        api.getAdminOverview(),
        api.getAdminVerifications(),
        api.getAdminRecoveries(),
        api.getLostItems(),
        api.getFoundItems(),
        api.getAdminUsers(),
        api.getLocations(),
        api.getAdminConfig(),
      ]);
      setOverview(ov);
      setVerifications(ver);
      setRecoveries(rec);
      setLostItems(l);
      setFoundItems(f);
      setUsers(u);
      setLocations(locs);
      setConfig(cfg);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    if (user?.role === 'admin') loadAll();
  }, [user]);

  if (!user || user.role !== 'admin') {
    return (
      <div className="max-w-lg mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center shadow-sm">
        <ShieldCheck className="w-12 h-12 text-rose-500 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Administrator Access Required</h2>
        <p className="text-sm text-slate-500 mt-2">
          Sign in with an administrator account (e.g. admin@campus.edu / Admin@123) to review verifications and manage campus settings.
        </p>
      </div>
    );
  }

  const handleDecision = async (matchId, decision) => {
    const notes = window.prompt(
      decision === 'approved'
        ? 'Optional approval / handover note:'
        : 'Reason for rejection:',
      decision === 'approved' ? 'Ownership details confirmed.' : 'Details did not match confidential record.'
    );
    if (notes === null) return;
    await api.decideMatchVerification(matchId, {
      decision,
      admin_notes: notes,
      handover_location: 'Campus Security & Lost Property Desk',
      handover_time: 'Mon–Fri 9:00 AM – 5:00 PM',
    });
    setMsg(`Match #${matchId} marked as ${decision}.`);
    loadAll();
  };

  const handleMarkRecovered = async (recId) => {
    await api.updateAdminRecovery(recId, {
      status: 'recovered',
      notes: 'Handover completed and signed off by campus security.',
    });
    setMsg(`Recovery #${recId} marked as Recovered.`);
    loadAll();
  };

  const handleToggleUser = async (u) => {
    await api.updateAdminUser(u.id, { is_active: !u.is_active });
    loadAll();
  };

  const handleRoleChange = async (u, role) => {
    await api.updateAdminUser(u.id, { role });
    loadAll();
  };

  const handleCreateLocation = async (e) => {
    e.preventDefault();
    await api.createLocation({
      name: newLoc.name,
      building_code: newLoc.building_code || null,
      zone: newLoc.zone,
      latitude: parseFloat(newLoc.latitude),
      longitude: parseFloat(newLoc.longitude),
      nearby_locations: newLoc.nearby_locations
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      description: newLoc.description || null,
    });
    setNewLoc({
      name: '',
      building_code: '',
      zone: 'Central Campus',
      latitude: '37.4270',
      longitude: '-122.1700',
      nearby_locations: '',
      description: '',
    });
    setMsg('Campus location added.');
    loadAll();
  };

  const handleSaveConfig = async (e) => {
    e.preventDefault();
    const updated = await api.updateAdminConfig({
      image_weight: parseFloat(config.image_weight),
      description_weight: parseFloat(config.description_weight),
      location_weight: parseFloat(config.location_weight),
      time_weight: parseFloat(config.time_weight),
      min_match_threshold: parseFloat(config.min_match_threshold),
      high_confidence_threshold: parseFloat(config.high_confidence_threshold),
      medium_confidence_threshold: parseFloat(config.medium_confidence_threshold),
    });
    setConfig(updated);
    setMsg('Orchestrator weights updated and all active items rescanned.');
    loadAll();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2.5">
            <ShieldCheck className="w-6 h-6 text-red-600" />
            Administrator Control Center
          </h1>
          <p className="text-sm text-slate-500">
            Verify ownership claims, manage campus locations, tune AI agent weights, and oversee recoveries.
          </p>
        </div>
      </div>

      {msg && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm flex items-center justify-between">
          <span>{msg}</span>
          <button onClick={() => setMsg('')} className="text-xs font-bold underline">Dismiss</button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 bg-white p-2 rounded-2xl border border-slate-200/80 shadow-sm">
        {TABS.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 transition ${
                tab === t.id
                  ? 'gradient-primary text-white shadow-sm'
                  : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              <Icon className="w-4 h-4" />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Overview Analytics */}
      {tab === 'overview' && overview && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {Object.entries(overview.totals).map(([k, v]) => (
              <div key={k} className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                  {k.replace(/_/g, ' ')}
                </p>
                <p className="text-2xl font-extrabold text-slate-900 mt-1">{v}</p>
              </div>
            ))}
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
              <h3 className="font-bold text-slate-900 text-sm">Top Campus Loss Hotspots</h3>
              {(overview.top_locations || []).map((loc) => (
                <div key={loc.location} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-100 last:border-0">
                  <span className="font-medium text-slate-700">{loc.location}</span>
                  <span className="px-2.5 py-0.5 rounded-full bg-red-50 text-red-700 font-bold">{loc.count} reports</span>
                </div>
              ))}
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
              <h3 className="font-bold text-slate-900 text-sm">AI Match Confidence Distribution</h3>
              {Object.entries(overview.match_confidence || {}).map(([level, cnt]) => (
                <div key={level} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-100 last:border-0">
                  <StatusBadge value={level} />
                  <span className="font-bold text-slate-800">{cnt} match(es)</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Verifications & Confidential Side-by-Side Review */}
      {tab === 'verifications' && (
        <div className="space-y-4">
          {verifications.length === 0 ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500">
              No verification cases in queue.
            </div>
          ) : (
            verifications.map((entry) => {
              const m = entry.match;
              return (
                <div key={m.id} className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="font-bold text-slate-900">
                        Match #{m.id}: {m.lost_item.item_name} ↔ {m.found_item.item_name}
                      </span>
                      <span className="px-2.5 py-0.5 rounded-full bg-red-50 text-red-700 text-xs font-bold">
                        {Math.round(m.overall_score * 100)}% AI Score
                      </span>
                      <StatusBadge value={m.verification_status} />
                    </div>
                    {m.verification_status !== 'verified' && (
                      <div className="flex gap-2">
                        <button
                          onClick={() => handleDecision(m.id, 'approved')}
                          className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold flex items-center gap-1"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" /> Approve & Schedule Handover
                        </button>
                        <button
                          onClick={() => handleDecision(m.id, 'rejected')}
                          className="px-3.5 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold flex items-center gap-1"
                        >
                          <XCircle className="w-3.5 h-3.5" /> Reject
                        </button>
                      </div>
                    )}
                  </div>

                  <div className="grid md:grid-cols-2 gap-4 text-xs">
                    <div className="p-3.5 rounded-2xl bg-red-50 border border-red-200 space-y-1.5">
                      <div className="font-bold text-red-900">Confidential Found Item Details (Admin Only)</div>
                      <p className="text-red-950">{entry.confidential_found_details || 'None recorded'}</p>
                      <div className="pt-1 text-red-800">
                        <strong>Lost Item Private Notes:</strong> {entry.confidential_lost_details || 'None'}
                      </div>
                      <div className="text-red-800">
                        <strong>Claimant Contact:</strong> {entry.claimant_contact}
                      </div>
                    </div>

                    <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
                      <div className="font-bold text-slate-900">Claimant Verification Responses</div>
                      {m.responses.length === 0 ? (
                        <p className="text-slate-500">Claimant has not submitted verification answers yet.</p>
                      ) : (
                        m.responses.map((r) => (
                          <div key={r.id} className="p-2.5 rounded-xl bg-white border border-slate-200 space-y-1">
                            <p className="font-semibold text-slate-800">{r.question_text}</p>
                            <p className="text-slate-700">Answer: "{r.answer_text}"</p>
                            <p className="text-red-700 font-semibold">
                              AI Alignment: {Math.round(r.ai_confidence_score * 100)}% — {r.ai_assessment}
                            </p>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Recoveries */}
      {tab === 'recoveries' && (
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase">
                <th className="py-3 pr-4">ID</th>
                <th className="py-3 pr-4">Claimant</th>
                <th className="py-3 pr-4">Match</th>
                <th className="py-3 pr-4">Handover Location / Time</th>
                <th className="py-3 pr-4">Status</th>
                <th className="py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {recoveries.map((r) => (
                <tr key={r.id}>
                  <td className="py-3 pr-4 font-bold">#{r.id}</td>
                  <td className="py-3 pr-4">{r.claimant_name}</td>
                  <td className="py-3 pr-4">Match #{r.match_id}</td>
                  <td className="py-3 pr-4 text-xs text-slate-600">
                    {r.handover_location || 'Pending'} • {r.handover_time || 'TBD'}
                  </td>
                  <td className="py-3 pr-4"><StatusBadge value={r.status} /></td>
                  <td className="py-3">
                    {r.status !== 'recovered' && r.status !== 'rejected' && (
                      <button
                        onClick={() => handleMarkRecovered(r.id)}
                        className="px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-bold"
                      >
                        Mark Recovered
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* All Lost & Found Reports */}
      {tab === 'reports' && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
            <h3 className="font-bold text-slate-900">All Lost Reports ({lostItems.length})</h3>
            {lostItems.map((i) => (
              <div key={i.id} className="p-3 rounded-xl border border-slate-100 flex items-center justify-between text-xs">
                <div>
                  <p className="font-bold text-slate-900">{i.item_name}</p>
                  <p className="text-slate-500">{i.location_name} • {i.date_lost} • By {i.reporter_name}</p>
                </div>
                <StatusBadge value={i.status} />
              </div>
            ))}
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
            <h3 className="font-bold text-slate-900">All Found Reports ({foundItems.length})</h3>
            {foundItems.map((i) => (
              <div key={i.id} className="p-3 rounded-xl border border-slate-100 flex items-center justify-between text-xs">
                <div>
                  <p className="font-bold text-slate-900">{i.item_name}</p>
                  <p className="text-slate-500">{i.location_name} • {i.date_found} • By {i.reporter_name}</p>
                </div>
                <StatusBadge value={i.status} />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Users */}
      {tab === 'users' && (
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase">
                <th className="py-3 pr-4">Name</th>
                <th className="py-3 pr-4">Email</th>
                <th className="py-3 pr-4">Department</th>
                <th className="py-3 pr-4">Role</th>
                <th className="py-3 pr-4">Status</th>
                <th className="py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-3 pr-4 font-semibold">{u.full_name}</td>
                  <td className="py-3 pr-4 text-slate-600">{u.email}</td>
                  <td className="py-3 pr-4 text-slate-500">{u.department || '-'}</td>
                  <td className="py-3 pr-4">
                    <select
                      value={u.role}
                      onChange={(e) => handleRoleChange(u, e.target.value)}
                      className="px-2 py-1 rounded-lg border border-slate-200 text-xs bg-white"
                    >
                      <option value="student">student</option>
                      <option value="staff">staff</option>
                      <option value="admin">admin</option>
                    </select>
                  </td>
                  <td className="py-3 pr-4">
                    <span className={`text-xs font-bold ${u.is_active ? 'text-emerald-600' : 'text-rose-600'}`}>
                      {u.is_active ? 'Active' : 'Disabled'}
                    </span>
                  </td>
                  <td className="py-3">
                    {u.id !== user.id && (
                      <button
                        onClick={() => handleToggleUser(u)}
                        className="px-3 py-1 rounded-lg border border-slate-200 text-xs font-semibold hover:bg-slate-50"
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Campus Locations */}
      {tab === 'locations' && (
        <div className="grid lg:grid-cols-5 gap-6">
          <form onSubmit={handleCreateLocation} className="lg:col-span-2 bg-white rounded-3xl border border-slate-200 p-5 shadow-sm space-y-3 h-fit">
            <h3 className="font-bold text-slate-900 flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-red-600" /> Add Campus Location
            </h3>
            <input
              type="text"
              required
              placeholder="Location Name (e.g. Innovation Center)"
              value={newLoc.name}
              onChange={(e) => setNewLoc({ ...newLoc, name: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                placeholder="Building Code"
                value={newLoc.building_code}
                onChange={(e) => setNewLoc({ ...newLoc, building_code: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
              <input
                type="text"
                required
                placeholder="Campus Zone"
                value={newLoc.zone}
                onChange={(e) => setNewLoc({ ...newLoc, zone: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                step="0.0001"
                required
                placeholder="Latitude"
                value={newLoc.latitude}
                onChange={(e) => setNewLoc({ ...newLoc, latitude: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
              <input
                type="number"
                step="0.0001"
                required
                placeholder="Longitude"
                value={newLoc.longitude}
                onChange={(e) => setNewLoc({ ...newLoc, longitude: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <input
              type="text"
              placeholder="Nearby buildings (comma separated)"
              value={newLoc.nearby_locations}
              onChange={(e) => setNewLoc({ ...newLoc, nearby_locations: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
            <button type="submit" className="w-full py-2.5 rounded-xl gradient-primary text-white text-sm font-bold">
              Add Campus Location
            </button>
          </form>

          <div className="lg:col-span-3 bg-white rounded-3xl border border-slate-200 p-5 shadow-sm space-y-3">
            <h3 className="font-bold text-slate-900">Configured Campus Locations ({locations.length})</h3>
            {locations.map((loc) => (
              <div key={loc.id} className="p-3.5 rounded-2xl border border-slate-100 flex items-center justify-between gap-3">
                <div>
                  <p className="font-bold text-sm text-slate-900">
                    {loc.name} {loc.building_code && <span className="text-xs text-slate-400">({loc.building_code})</span>}
                  </p>
                  <p className="text-xs text-slate-500">
                    Zone: {loc.zone} • Nearby: {(loc.nearby_locations || []).join(', ') || 'None'}
                  </p>
                </div>
                <button
                  onClick={() => api.deleteLocation(loc.id).then(loadAll)}
                  className="p-1.5 text-slate-400 hover:text-rose-600"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* AI Orchestrator Config */}
      {tab === 'config' && config && (
        <form onSubmit={handleSaveConfig} className="max-w-xl bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h3 className="font-bold text-slate-900">Multi-Agent Orchestrator Scoring Weights</h3>
          <p className="text-xs text-slate-500">
            Adjust how much each specialized agent contributes to the overall score. Values are automatically normalized to 100%, and active items are rescanned on save.
          </p>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Image Similarity Weight</label>
              <input
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={config.image_weight}
                onChange={(e) => setConfig({ ...config, image_weight: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Description NLP Weight</label>
              <input
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={config.description_weight}
                onChange={(e) => setConfig({ ...config, description_weight: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Location Weight</label>
              <input
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={config.location_weight}
                onChange={(e) => setConfig({ ...config, location_weight: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Time Proximity Weight</label>
              <input
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={config.time_weight}
                onChange={(e) => setConfig({ ...config, time_weight: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
              />
            </div>
          </div>
          <button type="submit" className="px-6 py-2.5 rounded-xl gradient-primary text-white text-sm font-bold shadow-md">
            Save Weights & Re-Scan Matches
          </button>
        </form>
      )}
    </div>
  );
}
