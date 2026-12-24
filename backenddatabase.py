import hashlib
import json
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "room_search.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, _ = stored_hash.split("$", 1)
    except ValueError:
        return False
    return hash_password(password, salt) == stored_hash


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS rooms (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            building TEXT NOT NULL,
            floor INTEGER NOT NULL,
            capacity INTEGER NOT NULL,
            room_type TEXT NOT NULL,
            panorama_360_url TEXT NOT NULL,
            facilities_json TEXT NOT NULL,
            is_available INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT NOT NULL,
            user_email TEXT NOT NULL,
            booking_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            purpose TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'confirmed',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
        );
        """
    )

    # Seed user demo
    cur.execute("SELECT COUNT(*) AS cnt FROM users")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ("Mahasiswa Demo", "demo@campus.edu", hash_password("123456"), "student"),
        )

    # Seed ruangan awal
    cur.execute("SELECT COUNT(*) AS cnt FROM rooms")
    if cur.fetchone()["cnt"] == 0:
        seed_rooms = [
            (
                "M101",
                "Ruang Seminar M101",
                "Gedung Manajemen",
                1,
                60,
                "seminar",
                "https://pannellum.org/images/alma.jpg",
                json.dumps(["Proyektor", "AC", "Mic Wireless", "Wi-Fi"]),
                1,
            ),
            (
                "M204",
                "Ruang Diskusi M204",
                "Gedung Manajemen",
                2,
                16,
                "discussion",
                "https://pannellum.org/images/cerro-toco-0.jpg",
                json.dumps(["Papan Tulis", "TV", "AC"]),
                1,
            ),
            (
                "L302",
                "Lab Komputer L302",
                "Gedung Kuliah",
                3,
                40,
                "lab",
                "https://pannellum.org/images/bma-0.jpg",
                json.dumps(["PC", "Proyektor", "AC", "LAN"]),
                0,
            ),
        ]
        cur.executemany(
            """
            INSERT INTO rooms (
                id, name, building, floor, capacity, room_type,
                panorama_360_url, facilities_json, is_available
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            seed_rooms,
        )

    conn.commit()
    conn.close()
