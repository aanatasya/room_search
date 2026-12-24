const API_BASE = "http://127.0.0.1:8000";

const AuthStore = {
  getToken() {
    return localStorage.getItem("rs_token") || "";
  },
  getUser() {
    try {
      return JSON.parse(localStorage.getItem("rs_user") || "null");
    } catch {
      return null;
    }
  },
  save(token, user) {
    localStorage.setItem("rs_token", token);
    localStorage.setItem("rs_user", JSON.stringify(user));
  },
  clear() {
    localStorage.removeItem("rs_token");
    localStorage.removeItem("rs_user");
  },
};

async function apiFetch(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = AuthStore.getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

export const Api = {
  health: () => apiFetch("/api/health"),
  login: (email, password) =>
    apiFetch("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (name, email, password) =>
    apiFetch("/api/auth/register", { method: "POST", body: JSON.stringify({ name, email, password }) }),
  getRooms: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== "" && v !== null && v !== undefined && v !== false) qs.set(k, v);
    });
    return apiFetch(`/api/rooms?${qs.toString()}`);
  },
  getRoom: (id) => apiFetch(`/api/rooms/${encodeURIComponent(id)}`),
  getBookings: (roomId = "") =>
    apiFetch(`/api/bookings${roomId ? `?room_id=${encodeURIComponent(roomId)}` : ""}`),
  createBooking: (payload) =>
    apiFetch("/api/bookings", { method: "POST", body: JSON.stringify(payload) }),
  deleteBooking: (id) => apiFetch(`/api/bookings/${id}`, { method: "DELETE" }),
};

export { AuthStore };
