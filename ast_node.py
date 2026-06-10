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
    UNKNOWN = "unknown"    # parser 暂时无法判断时用

@dataclass
class ValueNode:
    value: object
    value_type: ValueType


@dataclass
class OperatorNode:
    op: str
    args: list["Node"]
    value_type: ValueType | None = None

Node = Union[ValueNode, OperatorNode]