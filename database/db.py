from __future__ import annotations

import json
import sqlite3
from typing import Any

from config import DB_PATH


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            height_cm REAL NOT NULL,
            weight_kg REAL NOT NULL,
            activity_level TEXT NOT NULL,
            goal TEXT NOT NULL,
            dietary_preference TEXT NOT NULL,
            allergies_json TEXT NOT NULL,
            health_conditions_json TEXT NOT NULL,
            disliked_foods_json TEXT NOT NULL,
            budget_inr_per_month REAL,
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            revision INTEGER NOT NULL,
            feedback_applied INTEGER NOT NULL DEFAULT 0,
            generated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            request_snapshot_json TEXT NOT NULL,
            rendered_plan TEXT NOT NULL,
            plan_signature TEXT NOT NULL,
            plan_json TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            plan_id INTEGER NOT NULL,
            feedback TEXT NOT NULL,
            energy_level INTEGER,
            satiety_level INTEGER,
            adherence_level INTEGER,
            weight_change_kg REAL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(plan_id) REFERENCES plans(id)
        )
        """
    )
    conn.commit()
    conn.close()


def upsert_user(payload: dict[str, Any]) -> sqlite3.Row:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE lower(name) = lower(?)", (payload["name"],))
    existing = cur.fetchone()

    values = (
        payload["name"],
        payload["age"],
        payload["gender"],
        payload["height_cm"],
        payload["weight_kg"],
        payload["activity_level"],
        payload["goal"],
        payload["dietary_preference"],
        json.dumps(payload["allergies"]),
        json.dumps(payload["health_conditions"]),
        json.dumps(payload["disliked_foods"]),
        payload.get("budget_inr_per_month"),
        payload.get("notes"),
    )

    if existing:
        cur.execute(
            """
            UPDATE users
            SET name = ?, age = ?, gender = ?, height_cm = ?, weight_kg = ?, activity_level = ?,
                goal = ?, dietary_preference = ?, allergies_json = ?, health_conditions_json = ?,
                disliked_foods_json = ?, budget_inr_per_month = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (*values, existing["id"]),
        )
        user_id = existing["id"]
    else:
        cur.execute(
            """
            INSERT INTO users (
                name, age, gender, height_cm, weight_kg, activity_level, goal,
                dietary_preference, allergies_json, health_conditions_json,
                disliked_foods_json, budget_inr_per_month, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values,
        )
        user_id = cur.lastrowid

    conn.commit()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row


def get_user_by_ref(user_id: int | None = None, name: str | None = None) -> sqlite3.Row | None:
    conn = get_conn()
    cur = conn.cursor()
    if user_id is not None:
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    elif name is not None:
        cur.execute("SELECT * FROM users WHERE lower(name) = lower(?)", (name,))
    else:
        conn.close()
        return None
    row = cur.fetchone()
    conn.close()
    return row


def get_latest_plan_for_user(user_id: int) -> sqlite3.Row | None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM plans WHERE user_id = ? ORDER BY revision DESC, id DESC LIMIT 1",
        (user_id,),
    )
    row = cur.fetchone()
    conn.close()
    return row


def get_plan(plan_id: int) -> sqlite3.Row | None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM plans WHERE id = ?", (plan_id,))
    row = cur.fetchone()
    conn.close()
    return row


def get_plan_history(user_id: int) -> list[sqlite3.Row]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM plans WHERE user_id = ? ORDER BY revision ASC, id ASC", (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_all_plan_signatures() -> set[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT plan_signature FROM plans")
    signatures = {row["plan_signature"] for row in cur.fetchall()}
    conn.close()
    return signatures


def save_plan(
    user_id: int,
    revision: int,
    request_snapshot: dict[str, Any],
    rendered_plan: str,
    plan_signature: str,
    plan_payload: dict[str, Any],
    feedback_applied: bool,
) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO plans (
            user_id, revision, feedback_applied, request_snapshot_json, rendered_plan,
            plan_signature, plan_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            revision,
            int(feedback_applied),
            json.dumps(request_snapshot),
            rendered_plan,
            plan_signature,
            json.dumps(plan_payload),
        ),
    )
    plan_id = cur.lastrowid
    conn.commit()
    conn.close()
    return plan_id


def update_plan_payload(plan_id: int, plan_payload: dict[str, Any]) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE plans SET plan_json = ? WHERE id = ?",
        (json.dumps(plan_payload), plan_id),
    )
    conn.commit()
    conn.close()


def save_feedback(
    user_id: int,
    plan_id: int,
    feedback: str,
    energy_level: int | None,
    satiety_level: int | None,
    adherence_level: int | None,
    weight_change_kg: float | None,
) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO feedback (
            user_id, plan_id, feedback, energy_level, satiety_level,
            adherence_level, weight_change_kg
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            plan_id,
            feedback,
            energy_level,
            satiety_level,
            adherence_level,
            weight_change_kg,
        ),
    )
    feedback_id = cur.lastrowid
    conn.commit()
    conn.close()
    return feedback_id


def get_feedback_for_user(user_id: int) -> list[sqlite3.Row]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM feedback WHERE user_id = ? ORDER BY id ASC", (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows
