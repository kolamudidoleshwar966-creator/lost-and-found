const TOKEN_KEY = 'lfd_auth_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(path, { ...options, headers });
  if (res.status === 204) {
    return null;
  }

  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!res.ok) {
    if (res.status === 401) {
      setStoredToken(null);
    }
    const msg = data?.detail || `Request failed (${res.status})`;
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return data;
}

export const api = {
  // Auth
  register: (payload) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  getMe: () => request('/api/auth/me'),
  updateProfile: (payload) =>
    request('/api/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),

  // Dashboard & Locations
  getDashboard: () => request('/api/dashboard'),
  getLocations: () => request('/api/locations'),
  createLocation: (payload) =>
    request('/api/locations', { method: 'POST', body: JSON.stringify(payload) }),
  updateLocation: (id, payload) =>
    request(`/api/locations/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteLocation: (id) => request(`/api/locations/${id}`, { method: 'DELETE' }),

  // Items
  getLostItems: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/lost-items${qs ? `?${qs}` : ''}`);
  },
  createLostItem: (formData) =>
    request('/api/lost-items', { method: 'POST', body: formData }),
  deleteLostItem: (id) => request(`/api/lost-items/${id}`, { method: 'DELETE' }),

  getFoundItems: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/found-items${qs ? `?${qs}` : ''}`);
  },
  createFoundItem: (formData) =>
    request('/api/found-items', { method: 'POST', body: formData }),
  deleteFoundItem: (id) => request(`/api/found-items/${id}`, { method: 'DELETE' }),

  // AI Matches & Verification
  getMatches: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/matches${qs ? `?${qs}` : ''}`);
  },
  getMatch: (id) => request(`/api/matches/${id}`),
  submitVerification: (matchId, payload) =>
    request(`/api/matches/${matchId}/verify`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  rescanMatches: () => request('/api/matches/rescan', { method: 'POST' }),

  // Notifications
  getNotifications: () => request('/api/notifications'),
  getUnreadCount: () => request('/api/notifications/unread-count'),
  markNotificationRead: (id) =>
    request(`/api/notifications/${id}/read`, { method: 'PATCH' }),
  markAllNotificationsRead: () =>
    request('/api/notifications/read-all', { method: 'POST' }),

  // Admin
  getAdminOverview: () => request('/api/admin/overview'),
  getAdminUsers: () => request('/api/admin/users'),
  updateAdminUser: (id, payload) =>
    request(`/api/admin/users/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  getAdminVerifications: () => request('/api/admin/verifications'),
  decideMatchVerification: (matchId, payload) =>
    request(`/api/admin/matches/${matchId}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getAdminRecoveries: () => request('/api/admin/recoveries'),
  updateAdminRecovery: (id, payload) =>
    request(`/api/admin/recoveries/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  getAdminConfig: () => request('/api/admin/config'),
  updateAdminConfig: (payload) =>
    request('/api/admin/config', { method: 'PUT', body: JSON.stringify(payload) }),
};
