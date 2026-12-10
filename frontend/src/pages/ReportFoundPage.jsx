import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, CheckCircle2, Lock, MapPin, PackageCheck, Sparkles } from 'lucide-react';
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

export default function ReportFoundPage() {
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
    date_found: today,
    time_found: '11:00',
    location_name: '',
    private_details: '',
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
        <PackageCheck className="w-12 h-12 text-red-600 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Sign in to report a found item</h2>
        <p className="text-sm text-slate-500 mt-2 mb-5">
          Found belongings are matched automatically with lost reports while keeping verification clues confidential.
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

      const res = await api.createFoundItem(fd);
      await refreshUnread();
      setResult(res);
    } catch (err) {
      setError(err.message || 'Failed to submit found report');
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
        <h2 className="text-2xl font-bold text-slate-900">Found Item Logged</h2>
        <p className="text-sm text-slate-600 mt-2">
          Thank you for helping campus! Our Multi-Agent Orchestrator found{' '}
          <span className="font-bold text-red-700">{result.matches_found} potential lost-item match(es)</span> and notified owners privately.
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
              setForm((f) => ({ ...f, item_name: '', description: '', private_details: '' }));
            }}
            className="px-5 py-2.5 rounded-xl border border-slate-200 text-slate-700 font-semibold text-sm hover:bg-slate-50"
          >
            Report Another Found Item
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2.5">
          <PackageCheck className="w-6 h-6 text-red-600" />
          Report a Found Item
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Log the item's general appearance publicly, and keep unique identifying clues confidential for owner verification.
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
              placeholder="e.g., Blue Insulated Water Bottle"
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
            placeholder="General color, brand, and where on campus it was discovered..."
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Date Found *</label>
            <input
              type="date"
              required
              value={form.date_found}
              onChange={(e) => setForm({ ...form, date_found: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Time Found *</label>
            <input
              type="time"
              required
              value={form.time_found}
              onChange={(e) => setForm({ ...form, time_found: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Location Found *</label>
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

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5">
            Upload Found Item Photograph (JPG, PNG, WEBP — max 5 MB)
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
                {imageFile ? imageFile.name : 'Click to upload a photograph of the found item'}
              </p>
              <p className="text-xs text-slate-500 mt-0.5">
                Avoid showing sensitive ID numbers or private screens in public photos.
              </p>
            </div>
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageChange} className="hidden" />
          </label>
        </div>

        <div className="p-4 rounded-2xl bg-rose-50/70 border border-rose-200 space-y-2">
          <div className="flex items-center gap-2 text-red-900 text-xs font-bold uppercase tracking-wider">
            <Lock className="w-3.5 h-3.5" />
            Confidential Verification Details (Hidden from Public & Claimants)
          </div>
          <p className="text-xs text-red-800/80">
            The Ownership Verification Agent uses these secret details to test claimant answers privately.
          </p>
          <textarea
            rows={2}
            value={form.private_details}
            onChange={(e) => setForm({ ...form, private_details: e.target.value })}
            placeholder="e.g., Inside pocket has a red library card, engraved initials M.L., scratch on bottom..."
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:ring-2 focus:ring-red-500 outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full py-3.5 rounded-xl gradient-primary text-white font-bold text-sm shadow-lg shadow-red-500/25 hover:opacity-95 transition disabled:opacity-60"
        >
          {submitting ? 'Analyzing & Matching with Lost Reports...' : 'Submit Found Item Report'}
        </button>
      </form>
    </div>
  );
}
