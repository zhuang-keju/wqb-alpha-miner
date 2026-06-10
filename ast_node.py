from enum import Enum
from dataclasses import dataclass
from typing import Union


class ValueType(Enum):
    MATRIX = "matrix"      # 普通 WQB 字段/表达式：date × instrument
    VECTOR = "vector"      # vector 字段，需要 vec_avg / vec_sum 等降维
    SCALAR = "scalar"      # 数字常量、window、threshold、weight
    BOOL = "bool"          # 条件表达式：rank(x) > 0.5
    GROUP = "group"        # subindustry / sector / bucket(...)
    STRING = "string"      # bucket 的 range 等字符串参数
    RANGE = "range"
    UNKNOWN = "unknown"    # parser 暂时无法判断时用

@dataclass
class ValueNode:
    value: object
    value_type: ValueType

    def __str__(self) -> str:
        if self.value_type in {ValueType.STRING, ValueType.RANGE}:
            return f'"{self.value}"'
        return str(self.value)

    def __repr__(self) -> str:
        return f"ValueNode(value={self.value!r}, value_type={self.value_type.name})"


@dataclass
class OperatorNode:
    op: str
    args: list["Node"]
    value_type: ValueType | None = None

    def __str__(self) -> str:
        args = [str(arg) for arg in self.args]

        if self.op == "neg":
            return f"(-{args[0]})"

        if self.op in {"+", "-", "*", "/", "^", ">", "<", ">=", "<=", "==", "||"}:
            return f"({args[0]} {self.op} {args[1]})"

        if self.op == "?:":
            return f"({args[0]} ? {args[1]} : {args[2]})"

        return f"{self.op}({', '.join(args)})"

    def __repr__(self) -> str:
        return (
            f"OperatorNode(op={self.op!r}, "
            f"args={self.args!r}, "
            f"value_type={self.value_type.name if self.value_type else None})"
        )


Node = Union[ValueNode, OperatorNode]