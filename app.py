#!/usr/bin/env python3
"""Gestion d'une base utilisateur liée aux données Valorant."""

from __future__ import annotations

import argparse
import json
import sqlite3
import urllib.request
from urllib.error import URLError
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("valorant_users.db")
AGENTS_ENDPOINT = "https://valorant-api.com/v1/agents?isPlayableCharacter=true"
MAPS_ENDPOINT = "https://valorant-api.com/v1/maps"
SAMPLE_AGENTS = Path("data/agents.sample.json")
SAMPLE_MAPS = Path("data/maps.sample.json")


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    riot_tag TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS valorant_agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    role TEXT,
    icon_url TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS valorant_maps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    splash_url TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_favorite_agents (
    user_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    added_at TEXT NOT NULL,
    PRIMARY KEY(user_id, agent_id),
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(agent_id) REFERENCES valorant_agents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_favorite_maps (
    user_id INTEGER NOT NULL,
    map_id INTEGER NOT NULL,
    added_at TEXT NOT NULL,
    PRIMARY KEY(user_id, map_id),
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(map_id) REFERENCES valorant_maps(id) ON DELETE CASCADE
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
    print(f"Base initialisée: {DB_PATH}")


def fetch_json(url: str, fallback_file: Path) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except URLError:
        return json.loads(fallback_file.read_text(encoding="utf-8"))


def sync_agents(conn: sqlite3.Connection) -> int:
    payload = fetch_json(AGENTS_ENDPOINT, SAMPLE_AGENTS)
    agents = payload.get("data", [])
    now = utc_now()

    for agent in agents:
        role_data = agent.get("role") or {}
        conn.execute(
            """
            INSERT INTO valorant_agents (uuid, name, role, icon_url, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(uuid)
            DO UPDATE SET
                name = excluded.name,
                role = excluded.role,
                icon_url = excluded.icon_url,
                updated_at = excluded.updated_at
            """,
            (
                agent["uuid"],
                agent["displayName"],
                role_data.get("displayName"),
                agent.get("displayIcon"),
                now,
            ),
        )
    return len(agents)


def sync_maps(conn: sqlite3.Connection) -> int:
    payload = fetch_json(MAPS_ENDPOINT, SAMPLE_MAPS)
    maps = payload.get("data", [])
    now = utc_now()

    for game_map in maps:
        conn.execute(
            """
            INSERT INTO valorant_maps (uuid, name, splash_url, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(uuid)
            DO UPDATE SET
                name = excluded.name,
                splash_url = excluded.splash_url,
                updated_at = excluded.updated_at
            """,
            (
                game_map["uuid"],
                game_map["displayName"],
                game_map.get("splash"),
                now,
            ),
        )
    return len(maps)


def sync_valorant_data() -> None:
    with get_connection() as conn:
        agents_count = sync_agents(conn)
        maps_count = sync_maps(conn)
    print(f"Synchronisation terminée: {agents_count} agents, {maps_count} maps")


def seed_demo() -> None:
    with get_connection() as conn:
        now = utc_now()
        conn.execute(
            """
            INSERT INTO users (username, email, riot_tag, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(email)
            DO UPDATE SET
                username = excluded.username,
                riot_tag = excluded.riot_tag
            """,
            ("joueur_demo", "joueur@example.com", "Demo#EUW", now),
        )

        user_id = conn.execute(
            "SELECT id FROM users WHERE email = ?", ("joueur@example.com",)
        ).fetchone()[0]

        first_agents = conn.execute(
            "SELECT id FROM valorant_agents ORDER BY name LIMIT 3"
        ).fetchall()
        first_maps = conn.execute(
            "SELECT id FROM valorant_maps ORDER BY name LIMIT 2"
        ).fetchall()

        for (agent_id,) in first_agents:
            conn.execute(
                """
                INSERT OR IGNORE INTO user_favorite_agents (user_id, agent_id, added_at)
                VALUES (?, ?, ?)
                """,
                (user_id, agent_id, now),
            )

        for (map_id,) in first_maps:
            conn.execute(
                """
                INSERT OR IGNORE INTO user_favorite_maps (user_id, map_id, added_at)
                VALUES (?, ?, ?)
                """,
                (user_id, map_id, now),
            )

    print("Utilisateur de démonstration créé/mis à jour.")


def show_user(email: str) -> None:
    with get_connection() as conn:
        user = conn.execute(
            "SELECT id, username, email, riot_tag, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()

        if not user:
            print("Aucun utilisateur trouvé.")
            return

        print(
            f"Utilisateur: {user[1]} | Email: {user[2]} | Riot: {user[3]} | Créé: {user[4]}"
        )

        agents = conn.execute(
            """
            SELECT a.name
            FROM user_favorite_agents ufa
            JOIN valorant_agents a ON a.id = ufa.agent_id
            WHERE ufa.user_id = ?
            ORDER BY a.name
            """,
            (user[0],),
        ).fetchall()

        maps = conn.execute(
            """
            SELECT m.name
            FROM user_favorite_maps ufm
            JOIN valorant_maps m ON m.id = ufm.map_id
            WHERE ufm.user_id = ?
            ORDER BY m.name
            """,
            (user[0],),
        ).fetchall()

        print("Agents favoris:", ", ".join([name for (name,) in agents]) or "-")
        print("Maps favorites:", ", ".join([name for (name,) in maps]) or "-")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db", help="Créer les tables SQLite")
    subparsers.add_parser("sync-valorant-data", help="Récupérer agents/maps via l'API")
    subparsers.add_parser("seed-demo", help="Créer un utilisateur de démonstration")

    show_parser = subparsers.add_parser("show-user", help="Afficher un utilisateur")
    show_parser.add_argument("--email", required=True)

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.command == "init-db":
        init_db()
    elif args.command == "sync-valorant-data":
        sync_valorant_data()
    elif args.command == "seed-demo":
        seed_demo()
    elif args.command == "show-user":
        show_user(args.email)


if __name__ == "__main__":
    main()
