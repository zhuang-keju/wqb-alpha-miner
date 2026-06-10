# resolver.py
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ast_node import ValueNode, OperatorNode, ValueType, Node
from datasets import fetch_field_detail, field_detail_to_value_info


def vt(x: str | None) -> ValueType:
    if x is None:
        return ValueType.UNKNOWN
    return ValueType[x.upper()]


def get_value_info(conn: sqlite3.Connection, value: str):
    return conn.execute(
        """
        SELECT value, value_type, family, source, dataset_id, description
        FROM values_registry
        WHERE value = ?
        """,
        (value,),
    ).fetchone()


def upsert_value_info(conn: sqlite3.Connection, info: dict) -> None:
    conn.execute(
        """
        INSERT INTO values_registry
            (value, value_type, family, source, dataset_id, description, last_seen_at)
        VALUES
            (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(value) DO UPDATE SET
            value_type=excluded.value_type,
            family=excluded.family,
            source=excluded.source,
            dataset_id=excluded.dataset_id,
            description=excluded.description,
            last_seen_at=CURRENT_TIMESTAMP
        """,
        (
            info["value"],
            info.get("value_type", "UNKNOWN"),
            info.get("family"),
            info.get("source", "wqb_api"),
            info.get("dataset_id"),
            info.get("description"),
        ),
    )


def get_operator_info(conn: sqlite3.Connection, op: str):
    row = conn.execute(
        """
        SELECT id, name, return_type, return_rule, syntax, graftable
        FROM operators_registry
        WHERE name = ?
        """,
        (op,),
    ).fetchone()

    if row is None:
        return None

    op_id = row[0]
    params = conn.execute(
        """
        SELECT position, name, accepted_types, role, protected
        FROM operator_params
        WHERE operator_id = ?
        ORDER BY position
        """,
        (op_id,),
    ).fetchall()

    return {
        "id": row[0],
        "name": row[1],
        "return_type": row[2],
        "return_rule": row[3],
        "syntax": row[4],
        "graftable": bool(row[5]),
        "params": [
            {
                "position": p[0],
                "name": p[1],
                "accepted_types": [vt(x) for x in json.loads(p[2])],
                "role": p[3],
                "protected": bool(p[4]),
            }
            for p in params
        ],
    }


def infer_return_type(op_info: dict, arg_types: list[ValueType]) -> ValueType:
    rule = op_info["return_rule"]

    if rule == "fixed":
        return vt(op_info["return_type"])

    if rule == "same_as_arg0":
        return arg_types[0]

    if rule == "broadcast":
        if ValueType.VECTOR in arg_types:
            raise TypeError(f"{op_info['name']} cannot use VECTOR directly")
        if ValueType.MATRIX in arg_types:
            return ValueType.MATRIX
        return ValueType.SCALAR

    if rule == "ternary":
        true_type = arg_types[1]
        false_type = arg_types[2]
        if ValueType.MATRIX in (true_type, false_type):
            return ValueType.MATRIX
        return ValueType.SCALAR

    raise ValueError(f"Unknown return_rule for {op_info['name']}: {rule}")


def resolve_value(
    conn: sqlite3.Connection,
    node: ValueNode,
    s=None,
) -> ValueNode:
    if isinstance(node.value, (int, float)):
        node.value_type = ValueType.SCALAR
        return node

    if node.value_type in {ValueType.STRING, ValueType.GROUP}:
        return node

    if not isinstance(node.value, str):
        node.value_type = ValueType.UNKNOWN
        return node

    row = get_value_info(conn, node.value)
    if row is not None:
        node.value_type = vt(row[1])
        return node

    if s is None:
        node.value_type = ValueType.UNKNOWN
        return node

    detail = fetch_field_detail(s, node.value)
    info = field_detail_to_value_info(detail)

    if info is None:
        node.value_type = ValueType.UNKNOWN
        return node

    upsert_value_info(conn, info)
    node.value_type = vt(info.get("value_type"))
    return node


def resolve_operator(
    conn: sqlite3.Connection,
    node: OperatorNode,
    s=None,
) -> OperatorNode:
    for arg in node.args:
        resolve_node(conn, arg, s=s)

    op_info = get_operator_info(conn, node.op)
    if op_info is None:
        raise ValueError(f"Unknown operator: {node.op}")

    params = op_info["params"]

    if len(params) != len(node.args):
        raise TypeError(
            f"{node.op} expects {len(params)} args, got {len(node.args)}"
        )

    arg_types = []
    for i, (arg, param) in enumerate(zip(node.args, params)):
        actual = arg.value_type
        accepted = param["accepted_types"]

        # bucket(..., "0,1,0.1") 里第二个参数从 STRING 升级成 RANGE
        if (
            node.op == "bucket"
            and param["role"] == "range"
            and actual == ValueType.STRING
        ):
            arg.value_type = ValueType.RANGE
            actual = ValueType.RANGE


        if actual not in accepted:
            raise TypeError(
                f"{node.op} arg {i} `{param['name']}` expects "
                f"{[x.name for x in accepted]}, got {actual.name}"
            )

        arg_types.append(actual)

    node.value_type = infer_return_type(op_info, arg_types)
    return node


def resolve_node(
    conn: sqlite3.Connection,
    node: Node,
    s=None,
) -> Node:
    if isinstance(node, ValueNode):
        return resolve_value(conn, node, s=s)

    if isinstance(node, OperatorNode):
        return resolve_operator(conn, node, s=s)

    raise TypeError(type(node))


def resolve_types(
    node: Node,
    db_path: str | Path = "wqb_ast_registry.db",
    s=None,
) -> Node:
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        return resolve_node(conn, node, s=s)


if __name__ == "__main__":
    from parser import parse_alpha
    from datasets import load_session

    db_path = "wqb_ast_registry.db"
    s = load_session()

    tests = [
        "rank(close)",
        "rank(volume / ts_mean(volume, 80))",
        "rank(close) > 0.5 ? rank(volume) : -1",
        'bucket(rank(cap), "0,1,0.1")',
    ]

    for expr in tests:
        print("=" * 80)
        print("INPUT:", expr)

        ast = parse_alpha(expr)
        print("RAW:", repr(ast))

        try:
            resolve_types(ast, db_path=db_path, s=s)
            print("RESOLVED:", str(ast))
            print("DEBUG:", repr(ast))
        except Exception as e:
            print("ERROR:", type(e).__name__, e)