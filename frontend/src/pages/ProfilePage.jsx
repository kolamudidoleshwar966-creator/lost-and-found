import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BadgeCheck, CheckCircle2, Shield, UserCircle } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../services/AuthContext';

export default function ProfilePage() {
  const { user, updateUser } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    student_id: user?.student_id || '',
    department: user?.department || '',
    phone: user?.phone || '',
  });
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  if (!user) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center shadow-sm">
        <UserCircle className="w-12 h-12 text-red-600 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Sign in to manage your profile</h2>
        <button
          onClick={() => navigate('/login')}
          className="mt-4 px-6 py-2.5 rounded-xl gradient-primary text-white font-semibold text-sm"
        >
          Sign In
        </button>
      </div>
    );
  }

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg('');
    try {
      const updated = await api.updateProfile(form);
      updateUser(updated);
      setSavedMsg('Profile updated successfully.');
    } catch (err) {
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="bg-white rounded-3xl border border-slate-200/80 p-6 sm:p-8 shadow-sm">
        <div className="flex items-center gap-4 pb-6 border-b border-slate-100">
          <div className="w-16 h-16 rounded-2xl gradient-primary text-white text-2xl font-bold flex items-center justify-center shadow-lg">
            {user.full_name?.[0] || 'U'}
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{user.full_name}</h1>
            <p className="text-sm text-slate-500">{user.email}</p>
            <span className="inline-flex items-center gap-1 mt-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-red-50 text-red-700 capitalize">
              <Shield className="w-3 h-3" />
              {user.role} Account
            </span>
          </div>
        </div>

        {savedMsg && (
          <div className="mt-5 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" />
            {savedMsg}
          </div>
        )}

        <form onSubmit={handleSave} className="mt-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Student / Staff ID</label>
              <input
                type="text"
                value={form.student_id}
                onChange={(e) => setForm({ ...form, student_id: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Private Phone Number</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="px-6 py-2.5 rounded-xl gradient-primary text-white text-sm font-semibold shadow-md hover:opacity-95 transition"
          >
            {saving ? 'Saving...' : 'Save Profile Changes'}
          </button>
        </form>
      </div>

      <div className="bg-slate-900 text-white rounded-2xl p-5 text-xs space-y-1.5">
        <div className="font-bold flex items-center gap-1.5 text-red-200">
          <BadgeCheck className="w-4 h-4" /> Campus Privacy Policy
        </div>
        <p className="text-slate-300">
          Your email address, phone number, and private item-identifying details are never shared on public item feeds and are accessible only to you and verified campus administrators.
        </p>
      </div>
    </div>
  );
}
