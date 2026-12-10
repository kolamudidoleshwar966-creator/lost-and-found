import React, { useEffect, useState } from 'react';
import { Calendar, MapPin, PackageCheck, PackageSearch, Search, Shield } from 'lucide-react';
import { api } from '../services/api';
import { StatusBadge } from '../components/Badges';

export default function BrowseItemsPage() {
  const [tab, setTab] = useState('lost');
  const [lostItems, setLostItems] = useState([]);
  const [foundItems, setFoundItems] = useState([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [loading, setLoading] = useState(true);

  const loadItems = async () => {
    setLoading(true);
    try {
      const params = {};
      if (search.trim()) params.search = search.trim();
      if (category !== 'All') params.category = category;
      const [l, f] = await Promise.all([api.getLostItems(params), api.getFoundItems(params)]);
      setLostItems(l);
      setFoundItems(f);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadItems();
  }, [category]);

  const items = tab === 'lost' ? lostItems : foundItems;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Browse Campus Items</h1>
          <p className="text-sm text-slate-500">
            Sensitive personal contacts and confidential verification clues are automatically hidden.
          </p>
        </div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold">
          <Shield className="w-3.5 h-3.5" />
          Privacy Guard Active
        </div>
      </div>

      {/* Controls */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between shadow-sm">
        <div className="flex bg-slate-100 p-1 rounded-xl w-fit">
          <button
            onClick={() => setTab('lost')}
            className={`px-4 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 transition ${
              tab === 'lost' ? 'bg-white text-red-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            <PackageSearch className="w-4 h-4" />
            Lost Items ({lostItems.length})
          </button>
          <button
            onClick={() => setTab('found')}
            className={`px-4 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 transition ${
              tab === 'found' ? 'bg-white text-red-700 shadow-sm' : 'text-slate-600'
            }`}
          >
            <PackageCheck className="w-4 h-4" />
            Found Items ({foundItems.length})
          </button>
        </div>

        <div className="flex flex-wrap gap-2.5 flex-1 md:justify-end">
          <div className="relative flex-1 min-w-[200px] max-w-xs">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadItems()}
              placeholder="Search items or location..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm outline-none focus:ring-2 focus:ring-red-500"
            />
          </div>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white outline-none focus:ring-2 focus:ring-red-500"
          >
            <option value="All">All Categories</option>
            <option value="Electronics">Electronics</option>
            <option value="Bags & Backpacks">Bags & Backpacks</option>
            <option value="Wallets & ID Cards">Wallets & ID Cards</option>
            <option value="Keys & Access Cards">Keys & Access Cards</option>
            <option value="Water Bottles & Accessories">Water Bottles & Accessories</option>
            <option value="Books & Stationery">Books & Stationery</option>
            <option value="Clothing & Eyewear">Clothing & Eyewear</option>
            <option value="Other">Other</option>
          </select>
          <button
            onClick={loadItems}
            className="px-4 py-2 rounded-xl bg-navy-900 text-white text-sm font-semibold hover:bg-navy-800 transition"
          >
            Filter
          </button>
        </div>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-72 rounded-2xl bg-slate-200 animate-pulse" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500">
          No {tab} items match your current filter.
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {items.map((item) => (
            <div
              key={item.id}
              className="bg-white rounded-2xl border border-slate-200/80 shadow-sm hover:shadow-md transition overflow-hidden flex flex-col"
            >
              <div className="h-44 bg-slate-100 relative overflow-hidden">
                {item.image_path ? (
                  <img src={item.image_path} alt={item.item_name} className="w-full h-full object-cover" />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-slate-400">
                    {tab === 'lost' ? <PackageSearch className="w-10 h-10" /> : <PackageCheck className="w-10 h-10" />}
                  </div>
                )}
                <div className="absolute top-3 left-3">
                  <span className="px-2.5 py-1 rounded-full text-[11px] font-bold bg-white/90 text-slate-800 shadow-sm">
                    {item.category}
                  </span>
                </div>
                <div className="absolute top-3 right-3">
                  <StatusBadge value={item.status} />
                </div>
              </div>

              <div className="p-5 flex-1 flex flex-col">
                <h3 className="font-bold text-slate-900 text-base">{item.item_name}</h3>
                <p className="text-xs text-slate-600 mt-1.5 line-clamp-2 flex-1">{item.description}</p>

                <div className="mt-4 pt-3 border-t border-slate-100 space-y-1.5 text-xs text-slate-500">
                  <div className="flex items-center gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-red-600 shrink-0" />
                    <span className="truncate">{item.location_name}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-red-600 shrink-0" />
                    <span>
                      {tab === 'lost' ? `${item.date_lost} at ${item.time_lost}` : `${item.date_found} at ${item.time_found}`}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
