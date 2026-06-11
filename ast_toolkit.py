# ast_toolkit.py
from __future__ import annotations

from copy import deepcopy
from typing import Iterator

from ast_node import Node, ValueNode, OperatorNode


Path = tuple[int, ...]


class ASTPathError(Exception):
    pass


def clone(node: Node) -> Node:
    """
    Deep clone an AST node.

    Important for GA:
    mutation / crossover should not modify parent ASTs in place.
    """
    if isinstance(node, ValueNode):
        return ValueNode(
            value=deepcopy(node.value),
            value_type=node.value_type,
        )

    if isinstance(node, OperatorNode):
        return OperatorNode(
            op=node.op,
            args=[clone(arg) for arg in node.args],
            value_type=node.value_type,
        )

    raise TypeError(f"Unknown node type: {type(node)}")


def dfs(node: Node) -> Iterator[Node]:
    """
    Depth-first traversal over all nodes.
    Yields the node itself first, then its children.
    """
    yield node

    if isinstance(node, OperatorNode):
        for arg in node.args:
            yield from dfs(arg)


def iter_paths(node: Node, path: Path = ()) -> Iterator[tuple[Path, Node]]:
    """
    Depth-first traversal with path.

    Example:
        rank(volume / ts_mean(volume, 80))

        ()        -> rank(...)
        (0,)      -> volume / ts_mean(...)
        (0, 0)    -> volume
        (0, 1)    -> ts_mean(...)
        (0, 1, 0) -> volume
        (0, 1, 1) -> 80
    """
    yield path, node

    if isinstance(node, OperatorNode):
        for i, arg in enumerate(node.args):
            yield from iter_paths(arg, path + (i,))


def size(node: Node) -> int:
    """
    Number of nodes in the AST.
    Useful for controlling alpha complexity.
    """
    if isinstance(node, ValueNode):
        return 1

    if isinstance(node, OperatorNode):
        return 1 + sum(size(arg) for arg in node.args)

    raise TypeError(f"Unknown node type: {type(node)}")


def depth(node: Node) -> int:
    """
    Max tree depth.

    ValueNode has depth 1.
    OperatorNode has depth 1 + max(child depths).
    """
    if isinstance(node, ValueNode):
        return 1

    if isinstance(node, OperatorNode):
        if not node.args:
            return 1
        return 1 + max(depth(arg) for arg in node.args)

    raise TypeError(f"Unknown node type: {type(node)}")


def get_subtree(node: Node, path: Path) -> Node:
    """
    Return the subtree at path.

    This returns the actual subtree object, not a clone.
    Use clone(get_subtree(...)) before mutating it.
    """
    cur = node

    for idx in path:
        if not isinstance(cur, OperatorNode):
            raise ASTPathError(f"Cannot descend into ValueNode at path {path}")

        if idx < 0 or idx >= len(cur.args):
            raise ASTPathError(
                f"Child index {idx} out of range for operator {cur.op}"
            )

        cur = cur.args[idx]

    return cur


def replace_subtree(node: Node, path: Path, new_subtree: Node) -> Node:
    """
    Return a new AST where the subtree at `path` is replaced by `new_subtree`.

    Original `node` is not modified.
    `new_subtree` is cloned before insertion.
    """
    if path == ():
        return clone(new_subtree)

    if not isinstance(node, OperatorNode):
        raise ASTPathError(f"Cannot replace child inside ValueNode at path {path}")

    idx = path[0]

    if idx < 0 or idx >= len(node.args):
        raise ASTPathError(
            f"Child index {idx} out of range for operator {node.op}"
        )

    new_args = [clone(arg) for arg in node.args]
    new_args[idx] = replace_subtree(node.args[idx], path[1:], new_subtree)

    return OperatorNode(
        op=node.op,
        args=new_args,
        value_type=node.value_type,
    )


def is_leaf(node: Node) -> bool:
    return isinstance(node, ValueNode) or (
        isinstance(node, OperatorNode) and len(node.args) == 0
    )


def operator_count(node: Node) -> int:
    return sum(1 for n in dfs(node) if isinstance(n, OperatorNode))


def value_count(node: Node) -> int:
    return sum(1 for n in dfs(node) if isinstance(n, ValueNode))

def compatible(a: Node, b: Node) -> bool:
    return a.value_type == b.value_type


if __name__ == "__main__":
    from parser import parse_alpha

    ast = parse_alpha("rank(volume / ts_mean(volume, 80))")

    print("AST:", ast)
    print("SIZE:", size(ast))
    print("DEPTH:", depth(ast))
    print("OPERATORS:", operator_count(ast))
    print("VALUES:", value_count(ast))

    print("\nPATHS:")
    for path, sub in iter_paths(ast):
        print(path, "->", sub)

    replacement = parse_alpha("ts_delta(close, 5)")
    child = replace_subtree(ast, (0, 1), replacement)

    print("\nORIGINAL:", ast)
    print("CHILD:   ", child)

    print("\nGET SUBTREE (0, 1):", get_subtree(ast, (0, 1)))