# src/models/formula.py
from dataclasses import dataclass
import re

_FORMULA_PATTERN = re.compile(
    r"^\s*(?P<a>\d{1,3})\s*(?P<op>[+\-])\s*(?P<b>\d{1,3})\s*$"
)


@dataclass(frozen=True)
class Formula:
    """Immutable value object representing an arithmetic problem."""

    operand_a: int
    operand_b: int
    operator: str       # "+" or "-"

    def __post_init__(self):
        assert 0 <= self.operand_a <= 100, \
            f"Require: operand_a={self.operand_a} not in [0, 100]"
        assert 0 <= self.operand_b <= 100, \
            f"Require: operand_b={self.operand_b} not in [0, 100]"
        assert self.operator in ("+", "-"), \
            f"Require: operator='{self.operator}' not in ['+', '-']"

        answer = self.get_answer()
        if self.operator == "+":
            assert answer <= 100, \
                f"Ensure: {self.operand_a}+{self.operand_b}={answer} > 100"
        else:
            assert answer >= 0, \
                f"Ensure: {self.operand_a}-{self.operand_b}={answer} < 0"

    def __str__(self) -> str:
        return f"{self.operand_a} {self.operator} {self.operand_b} = "

    def get_answer(self) -> int:
        if self.operator == "+":
            return self.operand_a + self.operand_b
        return self.operand_a - self.operand_b

    @classmethod
    def from_string(cls, text: str) -> "Formula":
        match = _FORMULA_PATTERN.match(text.strip())
        if not match:
            raise ValueError(
                f"无法解析算式: '{text}'，"
                f"期望格式: '<数字> <+或-> <数字>'，如 '45 + 23'"
            )
        return cls(
            operand_a=int(match.group("a")),
            operand_b=int(match.group("b")),
            operator=match.group("op"),
        )

    @classmethod
    def from_csv_row(cls, a_str: str, b_str: str, op: str) -> "Formula":
        try:
            a = int(a_str.strip())
            b = int(b_str.strip())
        except ValueError as e:
            raise ValueError(
                f"CSV 行包含非数字操作数: a='{a_str}', b='{b_str}'"
            ) from e
        op = op.strip()
        return cls(operand_a=a, operand_b=b, operator=op)

    def to_csv_row(self) -> str:
        return f"{self.operand_a},{self.operator},{self.operand_b}"

    def is_valid(self) -> bool:
        try:
            self.__post_init__()
            return True
        except AssertionError:
            return False
