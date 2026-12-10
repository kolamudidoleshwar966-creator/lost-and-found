import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Lock, Mail, Sparkles, User, UserPlus, Building2, Phone, BadgeCheck } from 'lucide-react';
import { useAuth } from '../services/AuthContext';

export default function AuthPage({ initialMode = 'login' }) {
  const [mode, setMode] = useState(initialMode);
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'student',
    student_id: '',
    department: '',
    phone: '',
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      if (mode === 'login') {
        await login(form.email, form.password);
      } else {
        await register({
          full_name: form.full_name,
          email: form.email,
          password: form.password,
          role: form.role,
          student_id: form.student_id || null,
          department: form.department || null,
          phone: form.phone || null,
        });
      }
      navigate('/');
    } catch (err) {
      setError(err.message || 'Authentication failed');
    } finally {
      setBusy(false);
    }
  };

  const quickFillDemo = async (email, password) => {
    setMode('login');
    setForm((prev) => ({ ...prev, email, password }));
    setError('');
    setBusy(true);
    try {
      await login(email, password);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[82vh] flex items-center justify-center py-6">
      <div className="w-full max-w-4xl grid md:grid-cols-5 bg-white rounded-3xl shadow-xl border border-slate-200/80 overflow-hidden">
        {/* Left Navy Promo Panel */}
        <div className="md:col-span-2 gradient-navy text-white p-8 flex flex-col justify-between">
          <div>
            <div className="w-12 h-12 rounded-2xl gradient-primary flex items-center justify-center shadow-lg mb-6">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <h2 className="text-2xl font-bold leading-snug">
              The Lost & Found Detective
            </h2>
            <p className="text-red-100/95 text-sm mt-2">
              Lost something? Let AI find it.
            </p>
            <p className="text-xs text-red-100/80 mt-5 leading-relaxed">
              Collaborating vision, NLP, campus location, and time agents match missing belongings while keeping private ownership details protected.
            </p>
          </div>

          <div className="mt-8 space-y-2.5">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-red-200">
              Quick Demo Sign-In
            </p>
            <button
              type="button"
              onClick={() => quickFillDemo('student@campus.edu', 'Student@123')}
              className="w-full text-left px-3.5 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 transition text-xs"
            >
              <div className="font-semibold text-white">Student Demo (Alex Rivera)</div>
              <div className="text-red-200/85">student@campus.edu / Student@123</div>
            </button>
            <button
              type="button"
              onClick={() => quickFillDemo('staff@campus.edu', 'Staff@123')}
              className="w-full text-left px-3.5 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 transition text-xs"
            >
              <div className="font-semibold text-white">Staff Demo (Marcus Brooks)</div>
              <div className="text-red-200/85">staff@campus.edu / Staff@123</div>
            </button>
            <button
              type="button"
              onClick={() => quickFillDemo('admin@campus.edu', 'Admin@123')}
              className="w-full text-left px-3.5 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 transition text-xs"
            >
              <div className="font-semibold text-white">Admin Demo (Dr. Elena Vance)</div>
              <div className="text-red-200/85">admin@campus.edu / Admin@123</div>
            </button>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="md:col-span-3 p-8">
          <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-xl w-fit mb-6">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition ${
                mode === 'login' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); }}
              className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition ${
                mode === 'register' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Create Account
            </button>
          </div>

          <h3 className="text-xl font-bold text-slate-900">
            {mode === 'login' ? 'Welcome back to campus portal' : 'Register campus account'}
          </h3>
          <p className="text-sm text-slate-500 mt-1 mb-6">
            {mode === 'login'
              ? 'Sign in to report belongings, review AI matches, or verify ownership.'
              : 'Students and staff can register with their campus email.'}
          </p>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <>
                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
                    <div className="relative">
                      <User className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                      <input
                        type="text"
                        required
                        value={form.full_name}
                        onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                        placeholder="Jordan Taylor"
                        className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 focus:border-red-500 outline-none"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Campus Role</label>
                    <select
                      value={form.role}
                      onChange={(e) => setForm({ ...form, role: e.target.value })}
                      className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm bg-white focus:ring-2 focus:ring-red-500 outline-none"
                    >
                      <option value="student">Student</option>
                      <option value="staff">Staff / Faculty</option>
                    </select>
                  </div>
                </div>

                <div className="grid sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Student / Staff ID</label>
                    <div className="relative">
                      <BadgeCheck className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                      <input
                        type="text"
                        value={form.student_id}
                        onChange={(e) => setForm({ ...form, student_id: e.target.value })}
                        placeholder="CS2026-101"
                        className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
                    <div className="relative">
                      <Building2 className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                      <input
                        type="text"
                        value={form.department}
                        onChange={(e) => setForm({ ...form, department: e.target.value })}
                        placeholder="Computer Science"
                        className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Phone (Private)</label>
                    <div className="relative">
                      <Phone className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                      <input
                        type="text"
                        value={form.phone}
                        onChange={(e) => setForm({ ...form, phone: e.target.value })}
                        placeholder="+1-555-0199"
                        className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
                      />
                    </div>
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Campus Email</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  placeholder="you@campus.edu"
                  className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  placeholder="••••••••"
                  className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-red-500 outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={busy}
              className="w-full py-3 rounded-xl gradient-primary text-white font-semibold text-sm shadow-lg shadow-red-500/25 hover:opacity-95 transition flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {mode === 'register' && <UserPlus className="w-4 h-4" />}
              {busy ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Campus Account'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
