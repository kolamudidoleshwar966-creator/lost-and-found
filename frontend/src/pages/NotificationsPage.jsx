import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, CheckCheck, Clock, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../services/AuthContext';

export default function NotificationsPage() {
  const { user, refreshUnread } = useAuth();
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const data = await api.getNotifications();
      setItems(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [user]);

  if (!user) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center shadow-sm">
        <Bell className="w-12 h-12 text-red-600 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Sign in to view notifications</h2>
        <button
          onClick={() => navigate('/login')}
          className="mt-4 px-6 py-2.5 rounded-xl gradient-primary text-white font-semibold text-sm"
        >
          Sign In
        </button>
      </div>
    );
  }

  const handleMarkRead = async (id) => {
    await api.markNotificationRead(id);
    await refreshUnread();
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const handleMarkAll = async () => {
    await api.markAllNotificationsRead();
    await refreshUnread();
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2.5">
            <Bell className="w-6 h-6 text-red-600" />
            Notifications
          </h1>
          <p className="text-sm text-slate-500">
            Real-time alerts from the Notification Agent for matches, verification, and handovers.
          </p>
        </div>
        {items.some((n) => !n.is_read) && (
          <button
            onClick={handleMarkAll}
            className="px-4 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 flex items-center gap-1.5"
          >
            <CheckCheck className="w-4 h-4 text-emerald-600" />
            Mark All Read
          </button>
        )}
      </div>

      {loading ? (
        <div className="h-40 rounded-2xl bg-slate-200 animate-pulse" />
      ) : items.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-12 text-center text-slate-500">
          No notifications yet.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              onClick={() => !n.is_read && handleMarkRead(n.id)}
              className={`p-5 rounded-2xl border transition cursor-pointer ${
                n.is_read
                  ? 'bg-white border-slate-200/80'
                  : 'bg-red-50/70 border-red-200 shadow-sm'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${
                    n.is_read ? 'bg-slate-100 text-slate-500' : 'gradient-primary text-white'
                  }`}>
                    <Sparkles className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="font-bold text-sm text-slate-900">{n.title}</h3>
                      {!n.is_read && (
                        <span className="w-2 h-2 rounded-full bg-red-600" />
                      )}
                    </div>
                    <p className="text-xs sm:text-sm text-slate-600 mt-1">{n.message}</p>
                    <p className="text-[11px] text-slate-400 mt-2 flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {new Date(n.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>
                {n.related_match_id && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      if (!n.is_read) handleMarkRead(n.id);
                      navigate('/matches');
                    }}
                    className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-red-700 hover:bg-red-50 shrink-0"
                  >
                    Open Match
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
