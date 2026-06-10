# parser.py
from __future__ import annotations

from lark import Lark, Transformer, v_args, Token
from ast_node import ValueNode, OperatorNode, ValueType, Node


GRAMMAR = r"""
?start: expr

?expr: ternary

?ternary: or_expr
        | or_expr "?" expr ":" expr   -> ternary

?or_expr: comparison
        | or_expr "||" comparison     -> or_op

?comparison: sum
           | sum ">" sum              -> gt
           | sum "<" sum              -> lt
           | sum ">=" sum             -> ge
           | sum "<=" sum             -> le
           | sum "==" sum             -> eq

?sum: product
    | sum "+" product                 -> add
    | sum "-" product                 -> sub

?product: power
        | product "*" power           -> mul
        | product "/" power           -> div

?power: unary
      | unary "^" power               -> pow

?unary: "-" unary                     -> neg
      | atom

?atom: NUMBER                         -> number
     | STRING                         -> string
     | NAME "(" [args] ")"            -> func_call
     | NAME                           -> name
     | "(" expr ")"

args: expr ("," expr)*

%import common.CNAME -> NAME
%import common.SIGNED_NUMBER -> NUMBER
%import common.ESCAPED_STRING -> STRING
%import common.WS
%ignore WS
"""


class WQBTransformer(Transformer):
    def number(self, items):
        raw = str(items[0])
        if "." in raw:
            return ValueNode(float(raw), ValueType.SCALAR)
        return ValueNode(int(raw), ValueType.SCALAR)

    def string(self, items):
        raw = str(items[0])
        return ValueNode(raw[1:-1], ValueType.STRING)

    def name(self, items):
        name = str(items[0])

        # group fields
        if name in {"sector", "industry", "subindustry", "market", "country"}:
            return ValueNode(name, ValueType.GROUP)

        # TODO 这里先 UNKNOWN，后面接 WQB API / field registry 回填
        return ValueNode(name, ValueType.UNKNOWN)

    def args(self, items):
        return list(items)

    def func_call(self, items):
        op = str(items[0])

        if len(items) == 1:
            args = []
        else:
            args = items[1]
            if not isinstance(args, list):
                args = [args]

        return OperatorNode(op=op, args=args, value_type=None)

    def add(self, items):
        return OperatorNode("+", list(items), None)

    def sub(self, items):
        return OperatorNode("-", list(items), None)

    def mul(self, items):
        return OperatorNode("*", list(items), None)

    def div(self, items):
        return OperatorNode("/", list(items), None)

    def pow(self, items):
        return OperatorNode("^", list(items), None)

    def neg(self, items):
        return OperatorNode("neg", list(items), None)

    def gt(self, items):
        return OperatorNode(">", list(items), ValueType.BOOL)

    def lt(self, items):
        return OperatorNode("<", list(items), ValueType.BOOL)

    def ge(self, items):
        return OperatorNode(">=", list(items), ValueType.BOOL)

    def le(self, items):
        return OperatorNode("<=", list(items), ValueType.BOOL)

    def eq(self, items):
        return OperatorNode("==", list(items), ValueType.BOOL)

    def or_op(self, items):
        return OperatorNode("||", list(items), ValueType.BOOL)

    def ternary(self, items):
        return OperatorNode("?:", list(items), None)


_parser = Lark(GRAMMAR, parser="lalr", transformer=WQBTransformer())


def parse_alpha(expr: str) -> Node:
    return _parser.parse(expr)