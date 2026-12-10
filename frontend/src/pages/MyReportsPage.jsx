import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { FileText, Lock, MapPin, PackageCheck, PackageSearch, Sparkles, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../services/AuthContext';
import { StatusBadge } from '../components/Badges';

export default function MyReportsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [lost, setLost] = useState([]);
  const [found, setFound] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const [l, f] = await Promise.all([
        api.getLostItems({ mine_only: true }),
        api.getFoundItems({ mine_only: true }),
      ]);
      setLost(l);
      setFound(f);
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
        <FileText className="w-12 h-12 text-red-600 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Sign in to view your reports</h2>
        <button
          onClick={() => navigate('/login')}
          className="mt-4 px-6 py-2.5 rounded-xl gradient-primary text-white font-semibold text-sm"
        >
          Sign In
        </button>
      </div>
    );
  }

  const handleDeleteLost = async (id) => {
    await api.deleteLostItem(id);
    load();
  };

  const handleDeleteFound = async (id) => {
    await api.deleteFoundItem(id);
    load();
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Reports</h1>
          <p className="text-sm text-slate-500">
            Track your lost & found submissions, private verification details, and match statuses.
          </p>
        </div>
        <Link
          to="/matches"
          className="px-4 py-2 rounded-xl gradient-primary text-white text-sm font-semibold shadow-sm flex items-center gap-2 w-fit"
        >
          <Sparkles className="w-4 h-4" />
          Check AI Matches
        </Link>
      </div>

      {loading ? (
        <div className="h-48 rounded-2xl bg-slate-200 animate-pulse" />
      ) : (
        <div className="grid lg:grid-cols-2 gap-6">
          {/* My Lost Reports */}
          <div className="bg-white rounded-3xl border border-slate-200/80 p-6 shadow-sm space-y-4">
            <h2 className="font-bold text-slate-900 flex items-center gap-2">
              <PackageSearch className="w-5 h-5 text-red-600" />
              My Lost Items ({lost.length})
            </h2>
            {lost.length === 0 ? (
              <p className="text-sm text-slate-500 py-4">You have not reported any lost items.</p>
            ) : (
              <div className="space-y-3">
                {lost.map((item) => (
                  <div key={item.id} className="p-4 rounded-2xl border border-slate-200/80 bg-slate-50/50 space-y-2">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-3">
                        {item.image_path && (
                          <img src={item.image_path} alt={item.item_name} className="w-14 h-14 rounded-xl object-cover border border-slate-200" />
                        )}
                        <div>
                          <h3 className="font-bold text-slate-900 text-sm">{item.item_name}</h3>
                          <p className="text-xs text-slate-500 flex items-center gap-1">
                            <MapPin className="w-3 h-3" /> {item.location_name} • {item.date_lost}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <StatusBadge value={item.status} />
                        <button
                          onClick={() => handleDeleteLost(item.id)}
                          className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg"
                          title="Delete report"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                    <p className="text-xs text-slate-600">{item.description}</p>
                    {item.identifying_details && (
                      <div className="p-2.5 rounded-xl bg-red-50/80 border border-red-200 text-xs text-red-900 flex items-start gap-2">
                        <Lock className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span><strong>Private ID Details:</strong> {item.identifying_details}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* My Found Reports */}
          <div className="bg-white rounded-3xl border border-slate-200/80 p-6 shadow-sm space-y-4">
            <h2 className="font-bold text-slate-900 flex items-center gap-2">
              <PackageCheck className="w-5 h-5 text-red-600" />
              My Found Items ({found.length})
            </h2>
            {found.length === 0 ? (
              <p className="text-sm text-slate-500 py-4">You have not reported any found items.</p>
            ) : (
              <div className="space-y-3">
                {found.map((item) => (
                  <div key={item.id} className="p-4 rounded-2xl border border-slate-200/80 bg-slate-50/50 space-y-2">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-3">
                        {item.image_path && (
                          <img src={item.image_path} alt={item.item_name} className="w-14 h-14 rounded-xl object-cover border border-slate-200" />
                        )}
                        <div>
                          <h3 className="font-bold text-slate-900 text-sm">{item.item_name}</h3>
                          <p className="text-xs text-slate-500 flex items-center gap-1">
                            <MapPin className="w-3 h-3" /> {item.location_name} • {item.date_found}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <StatusBadge value={item.status} />
                        <button
                          onClick={() => handleDeleteFound(item.id)}
                          className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg"
                          title="Delete report"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                    <p className="text-xs text-slate-600">{item.description}</p>
                    {item.private_details && (
                      <div className="p-2.5 rounded-xl bg-rose-50/80 border border-rose-200 text-xs text-rose-900 flex items-start gap-2">
                        <Lock className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span><strong>Confidential Clues:</strong> {item.private_details}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
