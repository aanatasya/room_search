import json
import secrets
from typing import Optional
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import get_connection, hash_password, init_db, verify_password

app = FastAPI(title="Room Search 360 API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Token sesi sederhana di memori (cukup untuk demo/tugas kuliah)
SESSIONS: dict[str, dict] = {}


@app.on_event("startup")
def on_startup():
    init_db()


# ---------- Schemas ----------
class RegisterRequest(BaseModel):
    name: str = Field(min_length=2)
    email: str
    password: str = Field(min_length=6)


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    token: str
    user: dict


class RoomCreate(BaseModel):
    id: str
    name: str
    building: str
    floor: int
    capacity: int = Field(ge=1)
    room_type: str
    panorama_360_url: str
    facilities: list[str] = []
    is_available: bool = True


class RoomOut(RoomCreate):
    pass


class BookingCreate(BaseModel):
    room_id: str
    booking_date: str
    start_time: str
    end_time: str
    purpose: str


# ---------- Helpers ----------
def row_to_room(row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "building": row["building"],
        "floor": row["floor"],
        "capacity": row["capacity"],
        "room_type": row["room_type"],
        "panorama_360_url": row["panorama_360_url"],
        "facilities": json.loads(row["facilities_json"] or "[]"),
        "is_available": bool(row["is_available"]),
    }


def get_current_user(authorization: Optional[str] = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Login diperlukan (Bearer token tidak ada)")
    token = authorization.removeprefix("Bearer ").strip()
    user = SESSIONS.get(token)
    if not user:
        raise HTTPException(status_code=401, detail="Token tidak valid atau sudah kedaluwarsa")
    return user


# ---------- Endpoints ----------
@app.get("/api/health")
def health():
    return {"status": "ok", "db": "sqlite"}


@app.post("/api/auth/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cur.fetchone():
        conn.close()
        raise HTTPException(status_code=409, detail="Email sudah terdaftar")

    pw_hash = hash_password(payload.password)
    cur.execute(
        "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'student')",
        (payload.name.strip(), email, pw_hash),
    )
    user_id = cur.lastrowid
    conn.commit()
    conn.close()

    user = {"id": user_id, "name": payload.name.strip(), "email": email, "role": "student"}
    token = secrets.token_hex(24)
    SESSIONS[token] = user
    return {"token": token, "user": user}


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    conn.close()

    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Email atau password salah")

    user = {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}
    token = secrets.token_hex(24)
    SESSIONS[token] = user
    return {"token": token, "user": user}


@app.get("/api/rooms", response_model=list[RoomOut])
def list_rooms(
    q: Optional[str] = Query(default=None),
    building: Optional[str] = Query(default=None),
    floor: Optional[int] = Query(default=None),
    room_type: Optional[str] = Query(default=None),
    min_capacity: Optional[int] = Query(default=None, ge=1),
    available_only: bool = Query(default=False),
):
    clauses = []
    params = []

    if q:
        clauses.append("(LOWER(id) LIKE ? OR LOWER(name) LIKE ?)")
        like = f"%{q.strip().lower()}%"
        params.extend([like, like])
    if building:
        clauses.append("LOWER(building) = ?")
        params.append(building.strip().lower())
    if floor is not None:
        clauses.append("floor = ?")
        params.append(floor)
    if room_type:
        clauses.append("LOWER(room_type) = ?")
        params.append(room_type.strip().lower())
    if min_capacity is not None:
        clauses.append("capacity >= ?")
        params.append(min_capacity)
    if available_only:
        clauses.append("is_available = 1")

    sql = "SELECT * FROM rooms"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id ASC"

    conn = get_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [row_to_room(r) for r in rows]


@app.get("/api/rooms/{room_id}", response_model=RoomOut)
def get_room(room_id: str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM rooms WHERE LOWER(id) = LOWER(?)", (room_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Ruangan tidak ditemukan")
    return row_to_room(row)


@app.post("/api/rooms", response_model=RoomOut, status_code=201)
def create_room(payload: RoomCreate, _user: dict = Header(default=None)):
    conn = get_connection()
    cur = conn.cursor()
    if cur.execute("SELECT id FROM rooms WHERE LOWER(id) = LOWER(?)", (payload.id,)).fetchone():
        conn.close()
        raise HTTPException(status_code=409, detail="ID ruangan sudah ada")

    cur.execute(
        """
        INSERT INTO rooms (
            id, name, building, floor, capacity, room_type,
            panorama_360_url, facilities_json, is_available
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.id.upper(),
            payload.name,
            payload.building,
            payload.floor,
            payload.capacity,
            payload.room_type,
            payload.panorama_360_url,
            json.dumps(payload.facilities),
            1 if payload.is_available else 0,
        ),
    )
    conn.commit()
    conn.close()
    return payload


@app.get("/api/bookings")
def list_bookings(room_id: Optional[str] = None):
    conn = get_connection()
    if room_id:
        rows = conn.execute(
            "SELECT * FROM bookings WHERE LOWER(room_id) = LOWER(?) ORDER BY id DESC",
            (room_id,),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM bookings ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/bookings", status_code=201)
def create_booking(payload: BookingCreate, authorization: Optional[str] = Header(default=None)):
    user = get_current_user(authorization)

    conn = get_connection()
    cur = conn.cursor()

    room = cur.execute("SELECT * FROM rooms WHERE LOWER(id) = LOWER(?)", (payload.room_id,)).fetchone()
    if not room:
        conn.close()
        raise HTTPException(status_code=404, detail="Ruangan tidak ditemukan")

    # Cek bentrok jadwal sederhana
    conflict = cur.execute(
        """
        SELECT id FROM bookings
        WHERE LOWER(room_id) = LOWER(?)
          AND booking_date = ?
          AND status = 'confirmed'
          AND NOT (end_time <= ? OR start_time >= ?)
        """,
        (payload.room_id, payload.booking_date, payload.start_time, payload.end_time),
    ).fetchone()
    if conflict:
        conn.close()
        raise HTTPException(status_code=409, detail="Jadwal bentrok dengan booking lain")

    cur.execute(
        """
        INSERT INTO bookings (room_id, user_email, booking_date, start_time, end_time, purpose, status)
        VALUES (?, ?, ?, ?, ?, ?, 'confirmed')
        """,
        (
            room["id"],
            user["email"],
            payload.booking_date,
            payload.start_time,
            payload.end_time,
            payload.purpose,
        ),
    )
    booking_id = cur.lastrowid
    conn.commit()
    row = cur.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    conn.close()
    return dict(row)


@app.delete("/api/bookings/{booking_id}")
def cancel_booking(booking_id: int, authorization: Optional[str] = Header(default=None)):
    user = get_current_user(authorization)
    conn = get_connection()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Booking tidak ditemukan")
    if row["user_email"] != user["email"] and user.get("role") != "admin":
        conn.close()
        raise HTTPException(status_code=403, detail="Tidak berhak membatalkan booking ini")

    cur.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()
    return {"deleted": True, "id": booking_id}
