# create_schema.py
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path



SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS values_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    value TEXT NOT NULL UNIQUE,
    value_type TEXT NOT NULL,
    family TEXT,
    source TEXT,
    dataset_id TEXT,
    description TEXT,
    last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS operators_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    return_type TEXT,
    return_rule TEXT,
    syntax TEXT,
    source TEXT,
    description TEXT,
    graftable INTEGER DEFAULT 1,
    last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS operator_params (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    name TEXT,
    accepted_types TEXT NOT NULL,
    role TEXT DEFAULT 'arg',
    protected INTEGER DEFAULT 0,

    FOREIGN KEY (operator_id) REFERENCES operators_registry(id),
    UNIQUE(operator_id, position)
);

CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    arity INTEGER,
    expression TEXT,
    source_alpha_id TEXT,
    seen_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_values_registry_value
ON values_registry(value);

CREATE INDEX IF NOT EXISTS idx_operators_registry_name
ON operators_registry(name);

CREATE INDEX IF NOT EXISTS idx_operator_params_operator_id
ON operator_params(operator_id);

CREATE INDEX IF NOT EXISTS idx_observations_kind_name
ON observations(kind, name);

CREATE INDEX IF NOT EXISTS idx_observations_source_alpha_id
ON observations(source_alpha_id);
"""



def create_schema(db_path: str | Path) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--db",
        default="wqb_ast_registry.db",
        help="Path to SQLite database file",
    )
    args = parser.parse_args()

    create_schema(args.db)
    print(f"Created schema at: {args.db}")


if __name__ == "__main__":
    main()