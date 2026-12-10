import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, CheckCircle2, Lock, MapPin, PackageSearch, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../services/AuthContext';

const CATEGORIES = [
  'Electronics',
  'Bags & Backpacks',
  'Wallets & ID Cards',
  'Keys & Access Cards',
  'Water Bottles & Accessories',
  'Books & Stationery',
  'Clothing & Eyewear',
  'Other',
];

export default function ReportLostPage() {
  const { user, refreshUnread } = useAuth();
  const navigate = useNavigate();
  const [locations, setLocations] = useState([]);
  const [imageFile, setImageFile] = useState(null);
  const [preview, setPreview] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const today = new Date().toISOString().slice(0, 10);
  const [form, setForm] = useState({
    item_name: '',
    category: 'Electronics',
    description: '',
    date_lost: today,
    time_lost: '10:30',
    location_name: '',
    identifying_details: '',
    contact_info: user?.phone || user?.email || '',
  });

  useEffect(() => {
    api.getLocations().then((locs) => {
      setLocations(locs);
      if (locs.length > 0) {
        setForm((f) => ({ ...f, location_name: f.location_name || locs[0].name }));
      }
    }).catch(console.error);
  }, []);

  if (!user) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center shadow-sm">
        <PackageSearch className="w-12 h-12 text-red-600 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Sign in to report a lost item</h2>
        <p className="text-sm text-slate-500 mt-2 mb-5">
          We link reports to your campus account so our AI agents can notify you privately when potential matches appear.
        </p>
        <button
          onClick={() => navigate('/login')}
          className="px-6 py-2.5 rounded-xl gradient-primary text-white font-semibold text-sm shadow-md"
        >
          Go to Sign In
        </button>
      </div>
    );
  }

  const handleImageChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError('Image must be 5 MB or smaller.');
      return;
    }
    setError('');
    setImageFile(file);
    setPreview(URL.createObjectURL(file));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => {
        if (v !== undefined && v !== null) fd.append(k, v);
      });
      if (imageFile) fd.append('image', imageFile);

      const res = await api.createLostItem(fd);
      await refreshUnread();
      setResult(res);
    } catch (err) {
      setError(err.message || 'Failed to submit report');
    } finally {
      setSubmitting(false);
    }
  };

  if (result) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center shadow-sm">
        <div className="w-14 h-14 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto mb-4">
          <CheckCircle2 className="w-8 h-8" />
        </div>
        <h2 className="text-2xl font-bold text-slate-900">Lost Report Logged & Scanned</h2>
        <p className="text-sm text-slate-600 mt-2">
          Our Multi-Agent Orchestrator analyzed your report and found{' '}
          <span className="font-bold text-red-700">{result.matches_found} potential match(es)</span>.
        </p>
        <div className="flex flex-wrap justify-center gap-3 mt-6">
          <button
            onClick={() => navigate('/matches')}
            className="px-5 py-2.5 rounded-xl gradient-primary text-white font-semibold text-sm shadow-md flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            View AI Matches
          </button>
          <button
            onClick={() => {
              setResult(null);
              setImageFile(null);
              setPreview('');
              setForm((f) => ({ ...f, item_name: '', description: '', identifying_details: '' }));
            }}
            className="px-5 py-2.5 rounded-xl border border-slate-200 text-slate-700 font-semibold text-sm hover:bg-slate-50"
          >
            Report Another Item
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2.5">
          <PackageSearch className="w-6 h-6 text-red-600" />
          Report a Lost Item
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Provide details and an optional photo. Our CLIP vision, NLP, location, and time agents will scan found reports immediately.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-3xl border border-slate-200/80 shadow-sm p-6 sm:p-8 space-y-6">
        {error && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
            {error}
          </div>
        )}

        <div className="grid sm:grid-cols-2 gap-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Item Name *</label>
            <input
              type="text"
              required
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              placeholder="e.g., Space Gray MacBook Air 13-inch"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Category *</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm bg-white focus:ring-2 focus:ring-red-500 outline-none"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5">Public Description *</label>
          <textarea
            rows={3}
            required
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Describe color, brand, size, stickers, case, or visible features..."
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Date Lost *</label>
            <input
              type="date"
              required
              value={form.date_lost}
              onChange={(e) => setForm({ ...form, date_lost: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Approx. Time Lost *</label>
            <input
              type="time"
              required
              value={form.time_lost}
              onChange={(e) => setForm({ ...form, time_lost: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Campus Location *</label>
            <div className="relative">
              <MapPin className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <select
                value={form.location_name}
                onChange={(e) => setForm({ ...form, location_name: e.target.value })}
                className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm bg-white focus:ring-2 focus:ring-red-500 outline-none"
              >
                {locations.map((l) => (
                  <option key={l.id} value={l.name}>{l.name}</option>
                ))}
                <option value="Other Campus Area">Other Campus Area</option>
              </select>
            </div>
          </div>
        </div>

        {/* Image Upload */}
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5">
            Upload Reference Photograph (JPG, PNG, WEBP — max 5 MB)
          </label>
          <label className="flex flex-col sm:flex-row items-center gap-4 p-4 rounded-2xl border-2 border-dashed border-slate-200 hover:border-red-400 bg-slate-50/70 cursor-pointer transition">
            {preview ? (
              <img src={preview} alt="Preview" className="w-24 h-24 rounded-xl object-cover border border-slate-200" />
            ) : (
              <div className="w-14 h-14 rounded-2xl bg-red-50 text-red-600 flex items-center justify-center shrink-0">
                <Camera className="w-7 h-7" />
              </div>
            )}
            <div className="text-center sm:text-left">
              <p className="text-sm font-semibold text-slate-800">
                {imageFile ? imageFile.name : 'Click to upload a photograph of your item'}
              </p>
              <p className="text-xs text-slate-500 mt-0.5">
                Used by the Image Intelligence Agent for visual similarity scoring.
              </p>
            </div>
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageChange} className="hidden" />
          </label>
        </div>

        {/* Private Fields */}
        <div className="p-4 rounded-2xl bg-red-50/70 border border-red-200 space-y-4">
          <div className="flex items-center gap-2 text-red-900 text-xs font-bold uppercase tracking-wider">
            <Lock className="w-3.5 h-3.5" />
            Private Ownership Verification & Contact (Never Shown Publicly)
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Confidential Identifying Details
            </label>
            <textarea
              rows={2}
              value={form.identifying_details}
              onChange={(e) => setForm({ ...form, identifying_details: e.target.value })}
              placeholder="Serial number, engraved initials, lock-screen wallpaper, or items inside..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Private Contact Information
            </label>
            <input
              type="text"
              value={form.contact_info}
              onChange={(e) => setForm({ ...form, contact_info: e.target.value })}
              placeholder="Phone number or preferred campus contact (hidden from public)"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full py-3.5 rounded-xl gradient-primary text-white font-bold text-sm shadow-lg shadow-red-500/25 hover:opacity-95 transition disabled:opacity-60"
        >
          {submitting ? 'Running AI Agents & Saving Report...' : 'Submit Lost Item Report'}
        </button>
      </form>
    </div>
  );
}
