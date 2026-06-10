# add_default_operators.py
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


def p(name, types, role="arg", protected=False):
    return {
        "name": name,
        "types": types,
        "role": role,
        "protected": int(protected),
    }


OPERATORS = {
    "+": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "-": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "*": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "/": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "^": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["SCALAR"])],
    },
    "neg": {
        "return_type": None,
        "return_rule": "same_as_arg0",
        "syntax": "prefix",
        "params": [p("x", ["MATRIX", "SCALAR"])],
    },

    "abs": {
        "return_type": None,
        "return_rule": "same_as_arg0",
        "syntax": "func",
        "params": [p("x", ["MATRIX", "SCALAR"])],
    },
    "sign": {
        "return_type": None,
        "return_rule": "same_as_arg0",
        "syntax": "func",
        "params": [p("x", ["MATRIX", "SCALAR"])],
    },
    "log": {
        "return_type": None,
        "return_rule": "same_as_arg0",
        "syntax": "func",
        "params": [p("x", ["MATRIX", "SCALAR"])],
    },
    "sqrt": {
        "return_type": None,
        "return_rule": "same_as_arg0",
        "syntax": "func",
        "params": [p("x", ["MATRIX", "SCALAR"])],
    },
    "power": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "func",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["SCALAR"])],
    },
    "signed_power": {
        "return_type": None,
        "return_rule": "broadcast",
        "syntax": "func",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["SCALAR"])],
    },

    "rank": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"])],
    },
    "scale": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"])],
    },

    "ts_mean": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_sum": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_std_dev": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_delta": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_delay": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_rank": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_corr": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [
            p("x", ["MATRIX"]),
            p("y", ["MATRIX"]),
            p("d", ["SCALAR"], "window", True),
        ],
    },
    "ts_covariance": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [
            p("x", ["MATRIX"]),
            p("y", ["MATRIX"]),
            p("d", ["SCALAR"], "window", True),
        ],
    },
    "ts_backfill": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_arg_max": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },
    "ts_arg_min": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("d", ["SCALAR"], "window", True)],
    },

    "vec_avg": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["VECTOR"])],
    },
    "vec_sum": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["VECTOR"])],
    },

    "group_rank": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("group", ["GROUP"], "group", True)],
    },
    "group_neutralize": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("group", ["GROUP"], "group", True)],
    },
    "bucket": {
        "return_type": "GROUP",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [p("x", ["MATRIX"]), p("range", ["STRING"], "range", True)],
    },

    "trade_when": {
        "return_type": "MATRIX",
        "return_rule": "fixed",
        "syntax": "func",
        "params": [
            p("condition", ["BOOL"], "condition"),
            p("alpha", ["MATRIX"], "alpha"),
            p("exit", ["MATRIX", "SCALAR"], "exit"),
        ],
    },
    "?:": {
        "return_type": None,
        "return_rule": "ternary",
        "syntax": "ternary",
        "params": [
            p("condition", ["BOOL"], "condition"),
            p("true_value", ["MATRIX", "SCALAR"]),
            p("false_value", ["MATRIX", "SCALAR"]),
        ],
    },

    ">": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "<": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    ">=": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "<=": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "==": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "!=": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["MATRIX", "SCALAR"]), p("y", ["MATRIX", "SCALAR"])],
    },
    "||": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["BOOL"]), p("y", ["BOOL"])],
    },
    "&&": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "infix",
        "params": [p("x", ["BOOL"]), p("y", ["BOOL"])],
    },
    "!": {
        "return_type": "BOOL",
        "return_rule": "fixed",
        "syntax": "prefix",
        "params": [p("x", ["BOOL"])],
    },
}


def upsert_operator(conn: sqlite3.Connection, name: str, info: dict) -> None:
    conn.execute(
        """
        INSERT INTO operators_registry
            (name, return_type, return_rule, syntax, source, description, graftable, last_seen_at)
        VALUES
            (?, ?, ?, ?, 'manual', ?, 1, CURRENT_TIMESTAMP)
        ON CONFLICT(name) DO UPDATE SET
            return_type=excluded.return_type,
            return_rule=excluded.return_rule,
            syntax=excluded.syntax,
            source=excluded.source,
            description=excluded.description,
            graftable=excluded.graftable,
            last_seen_at=CURRENT_TIMESTAMP
        """,
        (
            name,
            info["return_type"],
            info["return_rule"],
            info["syntax"],
            info.get("description"),
        ),
    )

    operator_id = conn.execute(
        "SELECT id FROM operators_registry WHERE name = ?",
        (name,),
    ).fetchone()[0]

    conn.execute(
        "DELETE FROM operator_params WHERE operator_id = ?",
        (operator_id,),
    )

    for i, param in enumerate(info["params"]):
        conn.execute(
            """
            INSERT INTO operator_params
                (operator_id, position, name, accepted_types, role, protected)
            VALUES
                (?, ?, ?, ?, ?, ?)
            """,
            (
                operator_id,
                i,
                param["name"],
                json.dumps(param["types"]),
                param["role"],
                param["protected"],
            ),
        )


def seed_default_operators(db_path: str | Path) -> None:
    db_path = Path(db_path)

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        for name, info in OPERATORS.items():
            upsert_operator(conn, name, info)
        conn.commit()

    print(f"Seeded {len(OPERATORS)} operators into: {db_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--db",
        default="wqb_ast_registry.db",
        help="Path to SQLite database file",
    )
    args = parser.parse_args()
    seed_default_operators(args.db)


if __name__ == "__main__":
    main()