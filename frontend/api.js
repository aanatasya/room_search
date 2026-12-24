const API_BASE = "http://127.0.0.1:8000";

export async function checkApiHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}

export async function fetchRoomsFromApi() {
  const res = await fetch(`${API_BASE}/api/rooms`, { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();
  const rows = Array.isArray(data) ? data : (data.rooms || []);
  return rows.map((r, i) => ({
    code: String(r.code ?? r.room_code ?? `R${i + 1}`),
    name: r.name ?? r.room_name ?? "Room",
    floor: r.floor ?? 2,
    cap: Number(r.cap ?? r.capacity ?? 0),
    unit: r.unit ?? "CM",
    type: r.type ?? r.room_type ?? "classroom",
    fac: Array.isArray(r.fac) ? r.fac : (Array.isArray(r.facilities) ? r.facilities : []),
    photo: r.photo ?? r.photo_url ?? "",
    x: Number(r.x ?? 50),
    y: Number(r.y ?? 50),
    pano: r.pano ?? r.panorama_360_url ?? ""
  }));
}

export async function upsertRoomToApi(room, isEdit = false) {
  const url = isEdit
    ? `${API_BASE}/api/rooms/${encodeURIComponent(room.code)}`
    : `${API_BASE}/api/rooms`;
  const res = await fetch(url, {
    method: isEdit ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(room)
  });
  return res.ok;
}

export async function deleteRoomFromApi(code) {
  const res = await fetch(`${API_BASE}/api/rooms/${encodeURIComponent(code)}`, {
    method: "DELETE"
  });
  return res.ok;
}
