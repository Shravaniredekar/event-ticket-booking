const AUTH_STORAGE_KEY = 'etb_auth';

export function loadStoredAuth() {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed && parsed.token && parsed.user) {
      return parsed;
    }
  } catch {
    return null;
  }
  return null;
}

export function saveStoredAuth(authData) {
  if (!authData) {
    localStorage.removeItem(AUTH_STORAGE_KEY);
    return;
  }
  localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(authData));
}

async function apiRequest(path, { method = 'GET', body, token, query } = {}) {
  let url = path;
  if (query) {
    const params = new URLSearchParams();
    Object.entries(query).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v).trim() !== '') {
        params.set(k, String(v).trim());
      }
    });
    const qs = params.toString();
    if (qs) url = `${path}?${qs}`;
  }

  const headers = {};
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(url, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.error || data.msg || data.message || `Request failed (${res.status})`;
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  register: (email, password) =>
    apiRequest('/api/auth/register', { method: 'POST', body: { email, password } }),
  login: (email, password) =>
    apiRequest('/api/auth/login', { method: 'POST', body: { email, password } }),
  listEvents: (token) => apiRequest('/api/events', { token }),
  searchEvents: (token, filters) => apiRequest('/api/events/search', { token, query: filters }),
  createEvent: (token, payload) =>
    apiRequest('/api/events', { method: 'POST', token, body: payload }),
  updateEvent: (token, eventId, payload) =>
    apiRequest(`/api/events/${eventId}`, { method: 'PUT', token, body: payload }),
  deleteEvent: (token, eventId) =>
    apiRequest(`/api/events/${eventId}`, { method: 'DELETE', token }),
  addSeats: (token, eventId, seats) =>
    apiRequest(`/api/events/${eventId}/add-seats`, { method: 'POST', token, body: { seats } }),
  bookEvent: (token, eventId, tickets) =>
    apiRequest(`/api/events/${eventId}/book`, { method: 'POST', token, body: { tickets } }),
  myBookings: (token) => apiRequest('/api/bookings/me', { token }),
  cancelBooking: (token, bookingId) =>
    apiRequest(`/api/bookings/${bookingId}/cancel`, { method: 'POST', token }),
};
