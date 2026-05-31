# 交互式口算练习系统 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个CLI交互式口算练习系统，集成6个功能菜单（批量生成题集、选择打印、录入操练结果、单选批改、批量批改、在机器上完成练习），严格遵循OOP设计和CSV存储。

**Architecture:** 分层架构 — Models层(Formula/ExerciseBook/PracticeRecord) → Interfaces层(抽象) → Strategies/Services层(业务逻辑) → Storage层(CSV持久化) → CLI层(MenuController) → main.py(组合根)。依赖方向：上层依赖下层抽象，不依赖具体实现(DIP)。

**Tech Stack:** Python 3.9+, 标准库(csv/dataclasses/abc/re), pytest

---

## 文件结构

```
交互程序/
├── src/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── formula.py              # Formula 不可变值对象(ADT)
│   │   ├── exercise_book.py        # ExerciseBook 习题集集合
│   │   └── practice_record.py      # PracticeRecord + AnswerEntry + GradedResult
│   ├── interfaces/
│   │   ├── __init__.py
│   │   ├── problem_generator.py    # IProblemGenerator 抽象接口
│   │   └── storage.py              # IStorage 抽象接口
│   ├── strategies/
│   │   ├── __init__.py
│   │   ├── addition_strategy.py    # AdditionStrategy
│   │   └── subtraction_strategy.py # SubtractionStrategy
│   ├── services/
│   │   ├── __init__.py
│   │   ├── problem_generator.py    # ProblemGenerator (表驱动+策略模式)
│   │   ├── grader.py               # Grader (判题+正则解析)
│   │   ├── statistics_analyzer.py  # StatisticsAnalyzer
│   │   └── error_review.py         # ErrorReviewGenerator
│   ├── storage/
│   │   ├── __init__.py
│   │   └── csv_storage.py          # CsvStorage (IStorage实现)
│   ├── cli/
│   │   ├── __init__.py
│   │   └── menu_controller.py      # MenuController (6功能CLI)
│   └── main.py                     # 组合根 (唯一入口)
├── tests/
│   ├── __init__.py
│   ├── test_formula.py
│   ├── test_exercise_book.py
│   ├── test_practice_record.py
│   ├── test_strategies.py
│   ├── test_problem_generator.py
│   ├── test_grader.py
│   ├── test_statistics_analyzer.py
│   ├── test_error_review.py
│   ├── test_csv_storage.py
│   └── test_menu_controller.py
├── data/
│   ├── exercise_books/             # 练习题集 CSV
│   └── practice_records/           # 操练记录 CSV (status: pending/graded)
├── .gitignore
└── README.md
```

---

### Task 1: 项目脚手架

**Files:**
- Create: `.gitignore`
- Create: `src/__init__.py`, `src/models/__init__.py`, `src/interfaces/__init__.py`, `src/strategies/__init__.py`, `src/services/__init__.py`, `src/storage/__init__.py`, `src/cli/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: 创建 .gitignore**

```bash
cat > /Users/mac/Desktop/软件构造/交互程序/.gitignore << 'GITIGNORE'
__pycache__/
.pytest_cache/
data/
*.pyc
*.pyo
GITIGNORE
```

- [ ] **Step 2: 创建所有 __init__.py**

```bash
for dir in src src/models src/interfaces src/strategies src/services src/storage src/cli tests; do
    touch "/Users/mac/Desktop/软件构造/交互程序/$dir/__init__.py"
done
```

- [ ] **Step 3: 创建数据目录**

```bash
mkdir -p /Users/mac/Desktop/软件构造/交互程序/data/exercise_books
mkdir -p /Users/mac/Desktop/软件构造/交互程序/data/practice_records
```

- [ ] **Step 4: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git init
git add .gitignore src/__init__.py src/models/__init__.py src/interfaces/__init__.py src/strategies/__init__.py src/services/__init__.py src/storage/__init__.py src/cli/__init__.py tests/__init__.py
git commit -m "chore: init project structure with empty packages"
```

---

### Task 2: Formula 不可变值对象 (ADT)

**Files:**
- Create: `src/models/formula.py`
- Create: `tests/test_formula.py`

- [ ] **Step 1: 编写 Formula 测试**

```python
# tests/test_formula.py
import pytest
from src.models.formula import Formula


class TestFormulaConstruction:
    def test_create_addition_formula(self):
        f = Formula(45, 23, "+")
        assert f.operand_a == 45
        assert f.operand_b == 23
        assert f.operator == "+"
        assert f.get_answer() == 68

    def test_create_subtraction_formula(self):
        f = Formula(67, 15, "-")
        assert f.operand_a == 67
        assert f.operand_b == 15
        assert f.operator == "-"
        assert f.get_answer() == 52

    def test_formula_is_immutable(self):
        f = Formula(10, 5, "+")
        with pytest.raises(Exception):
            f.operand_a = 20

    def test_addition_result_exceeds_100_raises(self):
        with pytest.raises(AssertionError, match="Ensure"):
            Formula(80, 30, "+")

    def test_subtraction_result_negative_raises(self):
        with pytest.raises(AssertionError, match="Ensure"):
            Formula(30, 50, "-")

    def test_operand_out_of_range_raises(self):
        with pytest.raises(AssertionError, match="Require"):
            Formula(150, 10, "+")

    def test_invalid_operator_raises(self):
        with pytest.raises(AssertionError, match="Require"):
            Formula(10, 5, "*")

    def test_str_representation(self):
        f = Formula(45, 23, "+")
        assert str(f) == "45 + 23 = "

    def test_is_valid(self):
        assert Formula(10, 5, "+").is_valid()
        # Use object.__setattr__ to bypass frozen for testing invalid state
        import dataclasses
        # Can't really test is_valid==False without bypassing frozen
        # But we test that construction of invalid raises


class TestFormulaParsing:
    def test_from_string_addition(self):
        f = Formula.from_string("45 + 23")
        assert f.operand_a == 45
        assert f.operand_b == 23
        assert f.operator == "+"

    def test_from_string_subtraction(self):
        f = Formula.from_string("67 - 15")
        assert f.operand_a == 67
        assert f.operand_b == 15
        assert f.operator == "-"

    def test_from_string_with_extra_spaces(self):
        f = Formula.from_string("  45  +  23  ")
        assert f.operand_a == 45
        assert f.operand_b == 23

    def test_from_string_invalid_format(self):
        with pytest.raises(ValueError, match="无法解析算式"):
            Formula.from_string("not a formula")

    def test_from_string_empty(self):
        with pytest.raises(ValueError, match="无法解析算式"):
            Formula.from_string("")

    def test_from_string_multiplication_not_supported(self):
        with pytest.raises(ValueError, match="无法解析算式"):
            Formula.from_string("3 × 4")


class TestFormulaCSV:
    def test_to_csv_row(self):
        f = Formula(45, 23, "+")
        assert f.to_csv_row() == "45,+,23"

    def test_from_csv_row(self):
        f = Formula.from_csv_row("45", "23", "+")
        assert f.operand_a == 45
        assert f.operand_b == 23
        assert f.operator == "+"

    def test_from_csv_row_non_numeric_raises(self):
        with pytest.raises(ValueError, match="非数字操作数"):
            Formula.from_csv_row("abc", "23", "+")
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_formula.py -v
```
Expected: 全部 FAIL (Formula 未定义)

- [ ] **Step 3: 实现 Formula**

```python
# src/models/formula.py
from dataclasses import dataclass
import re

_FORMULA_PATTERN = re.compile(
    r"^\s*(?P<a>\d{1,3})\s*(?P<op>[+\-])\s*(?P<b>\d{1,3})\s*$"
)


@dataclass(frozen=True)
class Formula:
    """不可变值对象 ─ 代表一道算术题。"""

    operand_a: int
    operand_b: int
    operator: str       # "+" 或 "-"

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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_formula.py -v
```
Expected: 全部 PASS (15 tests)

- [ ] **Step 5: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/models/formula.py tests/test_formula.py
git commit -m "feat: add Formula immutable value object with contract validation"
```

---

### Task 3: ExerciseBook + PracticeRecord 模型

**Files:**
- Create: `src/models/exercise_book.py`
- Create: `src/models/practice_record.py`
- Create: `tests/test_exercise_book.py`
- Create: `tests/test_practice_record.py`

- [ ] **Step 1: 编写 ExerciseBook 测试**

```python
# tests/test_exercise_book.py
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula


class TestExerciseBook:
    def test_create_empty_book(self):
        book = ExerciseBook("测试题集", "addition")
        assert book.name == "测试题集"
        assert book.problem_type == "addition"
        assert len(book) == 0
        assert book.is_empty()

    def test_add_formula(self):
        book = ExerciseBook("测试", "addition")
        f = Formula(10, 20, "+")
        book.add(f)
        assert len(book) == 1
        assert not book.is_empty()

    def test_add_batch(self):
        book = ExerciseBook("测试", "mixed")
        formulas = [Formula(i, i + 1, "+") for i in range(5)]
        book.add_batch(formulas)
        assert len(book) == 5

    def test_iteration(self):
        book = ExerciseBook("测试", "addition")
        f1 = Formula(10, 20, "+")
        f2 = Formula(30, 40, "+")
        book.add(f1)
        book.add(f2)
        items = list(book)
        assert len(items) == 2
        assert items[0] is f1
        assert items[1] is f2

    def test_indexing(self):
        book = ExerciseBook("测试", "addition")
        f1 = Formula(10, 20, "+")
        f2 = Formula(30, 40, "+")
        book.add(f1)
        book.add(f2)
        assert book[0] is f1
        assert book[1] is f2

    def test_get_formulas_returns_copy(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 20, "+"))
        formulas = book.get_formulas()
        formulas.append(Formula(5, 5, "+"))
        assert len(book) == 1  # 原集合不受影响

    def test_count_by_operator(self):
        book = ExerciseBook("测试", "mixed")
        book.add(Formula(10, 20, "+"))
        book.add(Formula(30, 15, "-"))
        book.add(Formula(5, 5, "+"))
        counts = book.count_by_operator()
        assert counts["+"] == 2
        assert counts["-"] == 1

    def test_created_at_is_set(self):
        book = ExerciseBook("测试", "addition")
        assert book.created_at is not None
```

- [ ] **Step 2: 编写 PracticeRecord 测试**

```python
# tests/test_practice_record.py
from src.models.practice_record import PracticeRecord, AnswerEntry, GradedResult
from src.models.formula import Formula


class TestAnswerEntry:
    def test_create_entry_pending(self):
        f = Formula(10, 5, "+")
        entry = AnswerEntry(
            index=1, formula=f, student_answer=15,
            correct_answer=0, is_correct=False,
        )
        assert entry.index == 1
        assert entry.student_answer == 15
        assert entry.correct_answer == 0  # 待批改
        assert entry.is_correct is False

    def test_create_entry_graded(self):
        f = Formula(10, 5, "+")
        entry = AnswerEntry(
            index=1, formula=f, student_answer=15,
            correct_answer=15, is_correct=True,
        )
        assert entry.is_correct is True
        assert entry.correct_answer == 15

    def test_to_csv_row_pending(self):
        f = Formula(10, 5, "+")
        entry = AnswerEntry(index=1, formula=f, student_answer=15,
                            correct_answer=0, is_correct=False)
        row = entry.to_csv_row()
        assert "10" in row and "5" in row and "15" in row

    def test_from_csv_row(self):
        row = {
            "index": "1", "operand_a": "10", "operator": "+",
            "operand_b": "5", "student_answer": "15",
            "correct_answer": "15", "is_correct": "✓",
        }
        entry = AnswerEntry.from_csv_row(row)
        assert entry.index == 1
        assert entry.student_answer == 15
        assert entry.correct_answer == 15
        assert entry.is_correct is True


class TestPracticeRecord:
    def test_create_record(self):
        record = PracticeRecord("小明", "加法练习题")
        assert record.student_name == "小明"
        assert record.exercise_name == "加法练习题"
        assert record.status == "pending"
        assert len(record) == 0

    def test_add_entry(self):
        record = PracticeRecord("小明", "加法练习")
        f = Formula(10, 5, "+")
        record.add_entry(AnswerEntry(1, f, 15, 0, False))
        assert len(record) == 1
        assert record.total_count == 1

    def test_mark_graded(self):
        record = PracticeRecord("小明", "加法练习")
        f1 = Formula(10, 5, "+")
        f2 = Formula(20, 10, "-")
        record.add_entry(AnswerEntry(1, f1, 15, 15, True))
        record.add_entry(AnswerEntry(2, f2, 5, 10, False))
        record.status = "graded"
        assert record.status == "graded"

    def test_iteration(self):
        record = PracticeRecord("小明", "加法练习")
        f = Formula(10, 5, "+")
        e = AnswerEntry(1, f, 15, 0, False)
        record.add_entry(e)
        entries = list(record)
        assert len(entries) == 1
        assert entries[0] is e

    def test_answers_property(self):
        record = PracticeRecord("小明", "加法练习")
        record.add_entry(AnswerEntry(1, Formula(10, 5, "+"), 15, 0, False))
        record.add_entry(AnswerEntry(2, Formula(20, 10, "-"), 10, 0, False))
        assert record.answers == [15, 10]

    def test_timestamp_is_set(self):
        record = PracticeRecord("小明", "加法练习")
        assert record.timestamp is not None


class TestGradedResult:
    def test_all_correct(self):
        result = GradedResult(total=10, correct=10)
        assert result.wrong == 0
        assert result.score_percent == 100.0

    def test_half_correct(self):
        result = GradedResult(total=10, correct=5)
        assert result.wrong == 5
        assert result.score_percent == 50.0

    def test_zero_total(self):
        result = GradedResult(total=0, correct=0)
        assert result.score_percent == 0.0
```

- [ ] **Step 3: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_exercise_book.py tests/test_practice_record.py -v
```
Expected: 全部 FAIL

- [ ] **Step 4: 实现 ExerciseBook**

```python
# src/models/exercise_book.py
from collections.abc import Iterator
from datetime import datetime
from typing import List

from src.models.formula import Formula


class ExerciseBook:
    """习题集 ─ 管理一组 Formula，支持迭代和索引访问。"""

    def __init__(self, name: str = "", problem_type: str = "mixed") -> None:
        self.name: str = name
        self.problem_type: str = problem_type
        self.created_at: datetime = datetime.now()
        self._formulas: List[Formula] = []

    def add(self, formula: Formula) -> None:
        self._formulas.append(formula)

    def add_batch(self, formulas: List[Formula]) -> None:
        self._formulas.extend(formulas)

    def __iter__(self) -> Iterator[Formula]:
        return iter(self._formulas)

    def __len__(self) -> int:
        return len(self._formulas)

    def __getitem__(self, index: int) -> Formula:
        return self._formulas[index]

    def get_formulas(self) -> List[Formula]:
        return list(self._formulas)

    def is_empty(self) -> bool:
        return len(self._formulas) == 0

    def count_by_operator(self) -> dict:
        counts = {}
        for f in self._formulas:
            counts[f.operator] = counts.get(f.operator, 0) + 1
        return counts
```

- [ ] **Step 5: 实现 PracticeRecord**

```python
# src/models/practice_record.py
from dataclasses import dataclass, field
from datetime import datetime
from typing import List

from src.models.formula import Formula


@dataclass
class AnswerEntry:
    """单道题的答题记录。"""

    index: int
    formula: Formula
    student_answer: int
    correct_answer: int = 0
    is_correct: bool = False

    def to_csv_row(self) -> str:
        return (
            f"{self.index},{self.formula.operand_a},"
            f"{self.formula.operator},{self.formula.operand_b},"
            f"{self.student_answer},"
            f"{self.correct_answer if self.correct_answer else ''},"
            f"{'✓' if self.is_correct else '✗' if self.correct_answer else ''}"
        )

    @classmethod
    def from_csv_row(cls, row: dict) -> "AnswerEntry":
        formula = Formula(
            operand_a=int(row.get("operand_a", "0").strip()),
            operand_b=int(row.get("operand_b", "0").strip()),
            operator=row.get("operator", "+").strip(),
        )
        student_answer = int(row.get("student_answer", "0").strip())
        correct_str = row.get("correct_answer", "").strip()
        correct_answer = int(correct_str) if correct_str else 0
        is_correct = row.get("is_correct", "").strip() == "✓"
        return cls(
            index=int(row.get("index", "0").strip()),
            formula=formula,
            student_answer=student_answer,
            correct_answer=correct_answer,
            is_correct=is_correct,
        )


class PracticeRecord:
    """一次操练的完整记录 ─ 可处于 pending(待批改) 或 graded(已批改) 状态。"""

    def __init__(self, student_name: str = "", exercise_name: str = "") -> None:
        self.student_name: str = student_name
        self.exercise_name: str = exercise_name
        self.timestamp: datetime = datetime.now()
        self.status: str = "pending"     # "pending" | "graded"
        self._entries: List[AnswerEntry] = []

    def add_entry(self, entry: AnswerEntry) -> None:
        self._entries.append(entry)

    def add_entries(self, entries: List[AnswerEntry]) -> None:
        self._entries.extend(entries)

    def __iter__(self):
        return iter(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def total_count(self) -> int:
        return len(self._entries)

    @property
    def answers(self) -> List[int]:
        return [e.student_answer for e in self._entries]

    def get_entries(self) -> List[AnswerEntry]:
        return list(self._entries)


@dataclass
class GradedResult:
    """批改结果 ─ 汇总统计。"""

    total: int = 0
    correct: int = 0
    wrong_entries: List[AnswerEntry] = field(default_factory=list)

    @property
    def wrong(self) -> int:
        return self.total - self.correct

    @property
    def score_percent(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.correct / self.total) * 100
```

- [ ] **Step 6: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_exercise_book.py tests/test_practice_record.py -v
```
Expected: 全部 PASS

- [ ] **Step 7: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/models/exercise_book.py src/models/practice_record.py tests/test_exercise_book.py tests/test_practice_record.py
git commit -m "feat: add ExerciseBook, PracticeRecord, AnswerEntry, and GradedResult models"
```

---

### Task 4: 接口 + 策略实现

**Files:**
- Create: `src/interfaces/problem_generator.py`
- Create: `src/interfaces/storage.py`
- Create: `src/strategies/addition_strategy.py`
- Create: `src/strategies/subtraction_strategy.py`
- Create: `tests/test_strategies.py`

- [ ] **Step 1: 编写策略测试**

```python
# tests/test_strategies.py
from src.interfaces.problem_generator import IProblemGenerator
from src.strategies.addition_strategy import AdditionStrategy
from src.strategies.subtraction_strategy import SubtractionStrategy


class TestAdditionStrategy:
    def test_generates_valid_formula(self):
        s = AdditionStrategy()
        f = s.generate()
        assert f.operator == "+"
        assert f.get_answer() <= 100
        assert f.get_answer() >= 0

    def test_get_operator_symbol(self):
        s = AdditionStrategy()
        assert s.get_operator_symbol() == "+"

    def test_generate_always_within_range(self):
        s = AdditionStrategy()
        for _ in range(100):
            f = s.generate()
            assert 0 <= f.operand_a <= 100
            assert 0 <= f.operand_b <= 100
            assert f.operand_a + f.operand_b <= 100


class TestSubtractionStrategy:
    def test_generates_valid_formula(self):
        s = SubtractionStrategy()
        f = s.generate()
        assert f.operator == "-"
        assert f.get_answer() >= 0

    def test_get_operator_symbol(self):
        s = SubtractionStrategy()
        assert s.get_operator_symbol() == "-"

    def test_generate_always_non_negative(self):
        s = SubtractionStrategy()
        for _ in range(100):
            f = s.generate()
            assert f.operand_a >= f.operand_b
            assert f.get_answer() >= 0


class TestLSP:
    """里氏代换原则验证 ─ 子类必须能替换基类。"""

    def test_addition_lsp(self):
        strategy: IProblemGenerator = AdditionStrategy()
        f = strategy.generate()
        assert strategy.get_operator_symbol() == "+"
        assert f.get_answer() >= 0

    def test_subtraction_lsp(self):
        strategy: IProblemGenerator = SubtractionStrategy()
        f = strategy.generate()
        assert strategy.get_operator_symbol() == "-"
        assert f.get_answer() >= 0

    def test_both_strategies_return_valid_formulas(self):
        for strategy in [AdditionStrategy(), SubtractionStrategy()]:
            for _ in range(20):
                f = strategy.generate()
                assert f.is_valid()
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_strategies.py -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现接口和策略**

```python
# src/interfaces/problem_generator.py
from abc import ABC, abstractmethod
from src.models.formula import Formula


class IProblemGenerator(ABC):
    """题目生成策略抽象接口。"""

    @abstractmethod
    def generate(self) -> Formula:
        """生成一道算术题。"""

    @abstractmethod
    def get_operator_symbol(self) -> str:
        """返回运算符符号。"""
```

```python
# src/interfaces/storage.py
from abc import ABC, abstractmethod
from typing import List
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord


class IStorage(ABC):
    """数据存储抽象接口。"""

    @abstractmethod
    def save_exercise_book(self, book: ExerciseBook, filename: str = "") -> str:
        """保存习题集，返回文件路径。"""

    @abstractmethod
    def load_exercise_book(self, filename: str) -> ExerciseBook:
        """加载习题集。"""

    @abstractmethod
    def list_exercise_books(self) -> List[str]:
        """列出所有习题集文件名。"""

    @abstractmethod
    def save_practice_record(self, record: PracticeRecord, filename: str = "") -> str:
        """保存操练记录，返回文件路径。"""

    @abstractmethod
    def load_practice_record(self, filename: str) -> PracticeRecord:
        """加载单个操练记录。"""

    @abstractmethod
    def list_practice_records(self, status: str = "") -> List[str]:
        """列出操练记录文件名，可按状态筛选。"""

    @abstractmethod
    def update_practice_record(self, record: PracticeRecord, filename: str) -> str:
        """更新已有的操练记录（重新写入）。"""
```

```python
# src/strategies/addition_strategy.py
import random
from src.interfaces.problem_generator import IProblemGenerator
from src.models.formula import Formula


class AdditionStrategy(IProblemGenerator):
    """加法题目生成策略 ─ 保证 a + b ≤ 100。"""

    def generate(self) -> Formula:
        a = random.randint(0, 100)
        b = random.randint(0, 100 - a)
        return Formula(operand_a=a, operand_b=b, operator="+")

    def get_operator_symbol(self) -> str:
        return "+"
```

```python
# src/strategies/subtraction_strategy.py
import random
from src.interfaces.problem_generator import IProblemGenerator
from src.models.formula import Formula


class SubtractionStrategy(IProblemGenerator):
    """减法题目生成策略 ─ 保证 a - b ≥ 0。"""

    def generate(self) -> Formula:
        a = random.randint(0, 100)
        b = random.randint(0, a)
        return Formula(operand_a=a, operand_b=b, operator="-")

    def get_operator_symbol(self) -> str:
        return "-"
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_strategies.py -v
```
Expected: 全部 PASS (8 tests)

- [ ] **Step 5: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/interfaces/problem_generator.py src/interfaces/storage.py src/strategies/addition_strategy.py src/strategies/subtraction_strategy.py tests/test_strategies.py
git commit -m "feat: add IProblemGenerator, IStorage interfaces and strategy implementations"
```

---

### Task 5: ProblemGenerator 服务

**Files:**
- Create: `src/services/problem_generator.py`
- Create: `tests/test_problem_generator.py`

- [ ] **Step 1: 编写 ProblemGenerator 测试**

```python
# tests/test_problem_generator.py
import pytest
from src.services.problem_generator import ProblemGenerator
from src.models.exercise_book import ExerciseBook


class TestProblemGenerator:
    def test_generate_addition_book(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=10, problem_type="addition")
        assert len(book) == 10
        assert book.problem_type == "addition"
        for f in book:
            assert f.operator == "+"
            assert f.is_valid()

    def test_generate_subtraction_book(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=10, problem_type="subtraction")
        assert len(book) == 10
        for f in book:
            assert f.operator == "-"
            assert f.is_valid()

    def test_generate_mixed_book(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=20, problem_type="mixed")
        assert len(book) == 20
        assert book.problem_type == "mixed"

    def test_unique_generation_no_duplicates(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(count=50, problem_type="addition")
        problem_strings = [str(f) for f in book]
        assert len(problem_strings) == len(set(problem_strings))

    def test_contract_count_zero_raises(self):
        gen = ProblemGenerator()
        with pytest.raises(AssertionError, match="Require"):
            gen.generate_exercise_book(count=0, problem_type="addition")

    def test_contract_invalid_type_raises(self):
        gen = ProblemGenerator()
        with pytest.raises(AssertionError, match="Require"):
            gen.generate_exercise_book(count=10, problem_type="multiplication")

    def test_get_supported_types(self):
        types = ProblemGenerator.get_supported_types()
        assert "addition" in types
        assert "subtraction" in types
        assert "mixed" in types

    def test_get_type_label(self):
        assert ProblemGenerator.get_type_label("addition") == "加法练习题"
        assert ProblemGenerator.get_type_label("subtraction") == "减法练习题"
        assert ProblemGenerator.get_type_label("mixed") == "加减混合练习题"
        assert ProblemGenerator.get_type_label("unknown") == "unknown"

    def test_generate_without_uniqueness(self):
        gen = ProblemGenerator()
        book = gen.generate_exercise_book(
            count=20, problem_type="addition", ensure_unique=False,
        )
        assert len(book) == 20
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_problem_generator.py -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现 ProblemGenerator**

```python
# src/services/problem_generator.py
import random
from typing import Callable, Dict, List

from src.interfaces.problem_generator import IProblemGenerator
from src.strategies.addition_strategy import AdditionStrategy
from src.strategies.subtraction_strategy import SubtractionStrategy
from src.models.exercise_book import ExerciseBook

_STRATEGY_FACTORY: Dict[str, Callable[[], IProblemGenerator]] = {
    "addition":    AdditionStrategy,
    "subtraction": SubtractionStrategy,
}

_TYPE_LABELS: Dict[str, str] = {
    "addition":    "加法练习题",
    "subtraction": "减法练习题",
    "mixed":       "加减混合练习题",
}

_VALID_TYPES = frozenset(["addition", "subtraction", "mixed"])


class ProblemGenerator:
    """题目生成服务 ─ 表驱动编排策略生成习题集。"""

    MAX_GENERATION_ATTEMPTS = 5000

    def generate_exercise_book(
        self, count: int, problem_type: str, ensure_unique: bool = True,
    ) -> ExerciseBook:
        assert count > 0, f"Require: count={count} must be > 0"
        assert problem_type in _VALID_TYPES, \
            f"Require: problem_type='{problem_type}' not in {_VALID_TYPES}"

        book = ExerciseBook(
            name=_TYPE_LABELS.get(problem_type, "习题集"),
            problem_type=problem_type,
        )

        if problem_type == "mixed":
            self._generate_mixed(book, count, ensure_unique)
        else:
            strategy = _STRATEGY_FACTORY[problem_type]()
            self._generate_with_strategy(book, count, strategy, ensure_unique)

        assert len(book) == count, \
            f"Ensure: expected {count} problems, got {len(book)}"
        for f in book:
            assert f.is_valid(), f"Ensure: invalid formula {f}"

        return book

    def _generate_with_strategy(
        self, book: ExerciseBook, count: int,
        strategy: IProblemGenerator, ensure_unique: bool,
    ) -> None:
        if ensure_unique:
            seen = set()
            attempts = 0
            while len(seen) < count:
                if attempts >= self.MAX_GENERATION_ATTEMPTS:
                    raise RuntimeError(
                        f"无法在{self.MAX_GENERATION_ATTEMPTS}次内生成"
                        f"{count}道不重复题目"
                    )
                f = strategy.generate()
                key = str(f)
                if key not in seen:
                    seen.add(key)
                    book.add(f)
                attempts += 1
        else:
            for _ in range(count):
                book.add(strategy.generate())

    def _generate_mixed(
        self, book: ExerciseBook, count: int, ensure_unique: bool,
    ) -> None:
        strategies: List[IProblemGenerator] = [
            AdditionStrategy(), SubtractionStrategy(),
        ]
        if ensure_unique:
            seen = set()
            attempts = 0
            while len(seen) < count:
                if attempts >= self.MAX_GENERATION_ATTEMPTS:
                    raise RuntimeError(
                        f"无法在{self.MAX_GENERATION_ATTEMPTS}次内生成"
                        f"{count}道不重复混合题目"
                    )
                s = random.choice(strategies)
                f = s.generate()
                key = str(f)
                if key not in seen:
                    seen.add(key)
                    book.add(f)
                attempts += 1
        else:
            for _ in range(count):
                s = random.choice(strategies)
                book.add(s.generate())

    @staticmethod
    def get_supported_types() -> List[str]:
        return list(_VALID_TYPES)

    @staticmethod
    def get_type_label(problem_type: str) -> str:
        return _TYPE_LABELS.get(problem_type, problem_type)
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_problem_generator.py -v
```
Expected: 全部 PASS (9 tests)

- [ ] **Step 5: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/services/problem_generator.py tests/test_problem_generator.py
git commit -m "feat: add ProblemGenerator service with table-driven strategy dispatch"
```

---

### Task 6: Grader 服务

**Files:**
- Create: `src/services/grader.py`
- Create: `tests/test_grader.py`

- [ ] **Step 1: 编写 Grader 测试**

```python
# tests/test_grader.py
import pytest
from src.services.grader import Grader
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, GradedResult


class TestGraderGrade:
    def test_grade_perfect_score(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))
        book.add(Formula(30, 20, "+"))

        record = PracticeRecord("小明", "测试")
        record.add_entry_from_answer(1, book[0], 15)
        record.add_entry_from_answer(2, book[1], 10)
        record.add_entry_from_answer(3, book[2], 50)

        grader = Grader()
        result = grader.grade_practice(record, book)

        assert result.total == 3
        assert result.correct == 3
        assert result.score_percent == 100.0
        assert record.status == "graded"

    def test_grade_partial_score(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))

        record = PracticeRecord("小红", "测试")
        record.add_entry_from_answer(1, book[0], 15)   # 正确: 10+5=15
        record.add_entry_from_answer(2, book[1], 5)     # 错误: 20-10=10

        grader = Grader()
        result = grader.grade_practice(record, book)

        assert result.correct == 1
        assert result.wrong == 1
        assert result.score_percent == 50.0

    def test_grade_sets_correct_answer(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 5, "+"))

        record = PracticeRecord("小明", "测试")
        record.add_entry_from_answer(1, book[0], 15)

        grader = Grader()
        grader.grade_practice(record, book)

        entry = list(record)[0]
        assert entry.correct_answer == 15
        assert entry.is_correct is True

    def test_grade_empty_book_raises(self):
        book = ExerciseBook("空", "addition")
        record = PracticeRecord("小明", "空")
        grader = Grader()
        with pytest.raises(AssertionError, match="Require"):
            grader.grade_practice(record, book)

    def test_grade_mismatched_counts_raises(self):
        book = ExerciseBook("测试", "addition")
        book.add(Formula(10, 5, "+"))
        book.add(Formula(20, 10, "-"))

        record = PracticeRecord("小明", "测试")
        record.add_entry_from_answer(1, book[0], 15)  # 只有1条

        grader = Grader()
        with pytest.raises(AssertionError, match="Require"):
            grader.grade_practice(record, book)


class TestGraderParseAnswers:
    def test_parse_pure_numbers(self):
        text = "15\n10\n50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_with_question_numbers(self):
        text = "1. 15\n2. 10\n3. 50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_mixed_formats(self):
        text = "15\n第2题: 10\n3, 50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_skips_empty_lines(self):
        text = "15\n\n10\n\n50\n"
        answers = Grader.parse_answers_text(text)
        assert answers == [15, 10, 50]

    def test_parse_count_mismatch_raises(self):
        text = "15\n10\n"
        with pytest.raises(ValueError, match="期望"):
            Grader.parse_answers_text(text, expected_count=5)

    def test_parse_csv_format(self):
        text = "15,10,50"
        answers = Grader.parse_answers_csv(text)
        assert answers == [15, 10, 50]

    def test_parse_empty_text(self):
        answers = Grader.parse_answers_text("")
        assert answers == []
```

Note: `add_entry_from_answer` is a convenience method we need to add to PracticeRecord.

- [ ] **Step 2: 实现 Grader + 更新 PracticeRecord**

Add to `src/models/practice_record.py` (the `PracticeRecord` class):

```python
    def add_entry_from_answer(
        self, index: int, formula: Formula, student_answer: int,
    ) -> None:
        """便捷方法 ─ 按答案创建条目（尚未批改）。"""
        self.add_entry(AnswerEntry(
            index=index, formula=formula,
            student_answer=student_answer,
            correct_answer=0, is_correct=False,
        ))
```

Create `src/services/grader.py`:

```python
# src/services/grader.py
import re
from typing import List, Optional

from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, GradedResult, AnswerEntry

_NUMBER_EXTRACT_PATTERN = re.compile(r"-?\d+")
_PURE_NUMBER_PATTERN = re.compile(r"^\s*(-?\d+)\s*$")


class Grader:
    """批改器 ─ 将操练记录与习题集对比判分。"""

    def grade_practice(
        self, record: PracticeRecord, book: ExerciseBook,
    ) -> GradedResult:
        assert not book.is_empty(), "Require: book must not be empty"
        assert len(record) == len(book), (
            f"Require: record entries ({len(record)}) "
            f"!= book problems ({len(book)})"
        )

        correct_count = 0
        wrong_entries: List[AnswerEntry] = []

        for entry in record:
            correct = entry.formula.get_answer()
            entry.correct_answer = correct
            entry.is_correct = (entry.student_answer == correct)
            if entry.is_correct:
                correct_count += 1
            else:
                wrong_entries.append(entry)

        record.status = "graded"

        result = GradedResult(
            total=len(book),
            correct=correct_count,
            wrong_entries=wrong_entries,
        )

        # 后置条件
        assert result.total == len(book), \
            f"Ensure: result total ({result.total}) != book count ({len(book)})"
        for entry in record:
            expected = entry.formula.get_answer()
            assert entry.is_correct == (entry.student_answer == expected), \
                f"Ensure: entry {entry.index} is_correct mismatch"

        return result

    @staticmethod
    def parse_answers_text(
        text: str, expected_count: Optional[int] = None,
    ) -> List[int]:
        answers: List[int] = []
        lines = text.strip().splitlines()

        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            if not line:
                continue

            pure_match = _PURE_NUMBER_PATTERN.match(line)
            if pure_match:
                answers.append(int(pure_match.group(1)))
                continue

            numbers = _NUMBER_EXTRACT_PATTERN.findall(line)
            if numbers:
                answers.append(int(numbers[-1]))
            else:
                raise ValueError(
                    f"第 {line_num} 行无法解析为有效答案: '{line}'"
                )

        if expected_count is not None and len(answers) != expected_count:
            raise ValueError(
                f"解析出 {len(answers)} 个答案，但期望 {expected_count} 个"
            )

        return answers

    @staticmethod
    def parse_answers_csv(text: str) -> List[int]:
        cleaned = re.sub(r'[\s"\']+', '', text)
        if not cleaned:
            return []
        parts = cleaned.split(",")
        answers = []
        for part in parts:
            if not part:
                continue
            try:
                answers.append(int(part))
            except ValueError:
                raise ValueError(f"无法将 '{part}' 解析为整数答案")
        return answers
```

- [ ] **Step 3: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_grader.py -v
```
Expected: 全部 PASS

- [ ] **Step 4: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/services/grader.py tests/test_grader.py src/models/practice_record.py
git commit -m "feat: add Grader service with regex answer parsing and contract validation"
```

---

### Task 7: StatisticsAnalyzer + ErrorReviewGenerator

**Files:**
- Create: `src/services/statistics_analyzer.py`
- Create: `src/services/error_review.py`
- Create: `tests/test_statistics_analyzer.py`
- Create: `tests/test_error_review.py`

- [ ] **Step 1: 编写测试**

```python
# tests/test_statistics_analyzer.py
from src.services.statistics_analyzer import StatisticsAnalyzer, StudentStats
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.models.formula import Formula


def _make_record(student, exercise, score_pct, wrong_ops=None):
    """Helper: create a graded practice record."""
    record = PracticeRecord(student, exercise)
    record.status = "graded"
    total = 10
    correct = int(total * score_pct / 100)
    for i in range(total):
        f = Formula(i + 1, i, "-") if i % 2 == 0 else Formula(i, i + 1, "+")
        is_correct = i < correct
        entry = AnswerEntry(
            index=i + 1, formula=f,
            student_answer=f.get_answer() if is_correct else 999,
            correct_answer=f.get_answer(),
            is_correct=is_correct,
        )
        record.add_entry(entry)
    return record


class TestStatisticsAnalyzer:
    def test_analyze_single_student(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "加法练习", 80),
            _make_record("小明", "减法练习", 90),
        ]
        stats_map = analyzer.analyze(records)
        assert "小明" in stats_map
        stats = stats_map["小明"]
        assert stats.total_exercises == 2
        assert stats.avg_score == 85.0
        assert stats.max_score == 90.0
        assert stats.min_score == 80.0

    def test_analyze_multiple_students(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "加法练习", 80),
            _make_record("小红", "加法练习", 100),
        ]
        stats_map = analyzer.analyze(records)
        assert len(stats_map) == 2
        assert stats_map["小明"].avg_score == 80.0
        assert stats_map["小红"].avg_score == 100.0

    def test_analyze_empty_returns_empty(self):
        analyzer = StatisticsAnalyzer()
        stats_map = analyzer.analyze([])
        assert len(stats_map) == 0

    def test_find_weakest_exercise(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "加法练习", 80),
            _make_record("小明", "减法练习", 50),
            _make_record("小明", "混合练习", 90),
        ]
        weakest = analyzer.find_weakest_exercise(records)
        assert weakest.exercise_name == "减法练习"
        assert weakest.status == "graded"

    def test_get_wrong_by_operator(self):
        analyzer = StatisticsAnalyzer()
        records = [
            _make_record("小明", "练习1", 80),
        ]
        wrong_by_op = analyzer.get_wrong_formulas_by_operator(records)
        assert isinstance(wrong_by_op, dict)

    def test_student_stats_empty(self):
        stats = StudentStats("测试")
        assert stats.avg_score == 0.0
        assert stats.max_score == 0.0
        assert stats.min_score == 0.0
        assert stats.total_wrong == 0
```

```python
# tests/test_error_review.py
import pytest
from src.services.error_review import ErrorReviewGenerator
from src.models.practice_record import PracticeRecord, AnswerEntry
from src.models.formula import Formula


def _make_record(student, exercise, wrong_indices):
    """Helper: create a graded record with specific wrong answers."""
    record = PracticeRecord(student, exercise)
    record.status = "graded"
    for i in range(5):
        f = Formula(i + 10, i + 1, "-")
        is_wrong = (i + 1) in wrong_indices
        entry = AnswerEntry(
            index=i + 1, formula=f,
            student_answer=999 if is_wrong else f.get_answer(),
            correct_answer=f.get_answer(),
            is_correct=not is_wrong,
        )
        record.add_entry(entry)
    return record


class TestErrorReviewGenerator:
    def test_generate_from_record(self):
        gen = ErrorReviewGenerator()
        record = _make_record("小明", "测试", [2, 4])
        book = gen.generate_from_record(record)
        assert len(book) == 2  # 2 wrong answers
        assert "错题重练" in book.name

    def test_generate_from_record_all_correct(self):
        gen = ErrorReviewGenerator()
        record = _make_record("小明", "测试", [])
        book = gen.generate_from_record(record)
        assert len(book) == 0

    def test_generate_from_records_deduplication(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "测试1", [2])  # "11 - 2" wrong
        r2 = _make_record("小明", "测试2", [2])  # same formula wrong again
        # Both have formula (11, 2, "-") wrong at index 2
        book = gen.generate_from_records([r1, r2], student_name="小明")
        # Should be deduplicated to 1 unique wrong formula
        assert len(book) == 1

    def test_generate_from_records_filter_by_student(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "测试1", [1])
        r2 = _make_record("小红", "测试2", [2, 3])
        book = gen.generate_from_records([r1, r2], student_name="小明")
        assert len(book) == 1

    def test_empty_records_raises(self):
        gen = ErrorReviewGenerator()
        with pytest.raises(ValueError, match="历史记录列表为空"):
            gen.generate_from_records([])

    def test_student_not_found_raises(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "测试1", [1])
        with pytest.raises(ValueError, match="未找到学生"):
            gen.generate_from_records([r1], student_name="小红")

    def test_generate_from_weakest(self):
        gen = ErrorReviewGenerator()
        r1 = _make_record("小明", "好成绩", [])
        r2 = _make_record("小明", "差成绩", [1, 2, 3])
        # r2 has lower score (2/5=40%) vs r1 (5/5=100%)
        book = gen.generate_from_weakest([r1, r2], student_name="小明")
        assert book is not None
        assert len(book) == 3  # 3 wrong from the weakest
        assert book.name == "错题重练 - 差成绩"
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_statistics_analyzer.py tests/test_error_review.py -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现 StatisticsAnalyzer 和 ErrorReviewGenerator**

```python
# src/services/statistics_analyzer.py
from collections import defaultdict
from typing import Dict, List, Optional

from src.models.practice_record import PracticeRecord, AnswerEntry


class StudentStats:
    """单个学生的成绩统计数据。"""

    def __init__(self, name: str) -> None:
        self.name: str = name
        self.total_exercises: int = 0
        self.scores: List[float] = []
        self.all_wrong_entries: List[AnswerEntry] = []

    @property
    def avg_score(self) -> float:
        if not self.scores:
            return 0.0
        return sum(self.scores) / len(self.scores)

    @property
    def max_score(self) -> float:
        return max(self.scores) if self.scores else 0.0

    @property
    def min_score(self) -> float:
        return min(self.scores) if self.scores else 0.0

    @property
    def total_wrong(self) -> int:
        return len(self.all_wrong_entries)

    def add_record(self, record: PracticeRecord) -> None:
        self.total_exercises += 1
        correct = sum(1 for e in record if e.is_correct)
        total = record.total_count
        score = (correct / total * 100) if total > 0 else 0.0
        self.scores.append(score)
        self.all_wrong_entries.extend(
            e for e in record if not e.is_correct
        )


class StatisticsAnalyzer:
    """历史成绩分析器。"""

    def analyze(self, records: List[PracticeRecord]) -> Dict[str, StudentStats]:
        stats_map: Dict[str, StudentStats] = {}

        for record in records:
            name = record.student_name or "未知学生"
            if name not in stats_map:
                stats_map[name] = StudentStats(name)
            stats_map[name].add_record(record)

        # 后置条件校验
        for name, stats in stats_map.items():
            student_records = [
                r for r in records
                if (r.student_name or "未知学生") == name
            ]
            assert stats.total_exercises == len(student_records), (
                f"Ensure: {name} stats.exercises={stats.total_exercises} "
                f"!= records count={len(student_records)}"
            )

        return stats_map

    def find_weakest_exercise(
        self, records: List[PracticeRecord], student_name: str = "",
    ) -> Optional[PracticeRecord]:
        target = records
        if student_name:
            target = [r for r in records if r.student_name == student_name]
        if not target:
            return None

        def score(r: PracticeRecord) -> float:
            correct = sum(1 for e in r if e.is_correct)
            total = r.total_count
            return (correct / total * 100) if total > 0 else 0.0

        return min(target, key=score)

    def get_wrong_formulas_by_operator(
        self, records: List[PracticeRecord],
    ) -> Dict[str, int]:
        counts: Dict[str, int] = defaultdict(int)
        for record in records:
            for entry in record:
                if not entry.is_correct:
                    counts[entry.formula.operator] += 1
        return dict(counts)
```

```python
# src/services/error_review.py
from typing import List, Optional

from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord


class ErrorReviewGenerator:
    """错题重练集生成器。"""

    def generate_from_record(self, record: PracticeRecord) -> ExerciseBook:
        assert record.total_count > 0, "Require: record must have entries"

        wrong_formulas = [
            e.formula for e in record if not e.is_correct
        ]

        book = ExerciseBook(
            name=f"错题重练 - {record.exercise_name}",
            problem_type="mixed",
        )
        for formula in wrong_formulas:
            book.add(formula)

        return book

    def generate_from_records(
        self, records: List[PracticeRecord], student_name: str = "",
    ) -> ExerciseBook:
        if not records:
            raise ValueError("历史记录列表为空，无法生成错题集")

        target = records
        if student_name:
            target = [r for r in records if r.student_name == student_name]

        if not target:
            raise ValueError(f"未找到学生 '{student_name}' 的历史记录")

        seen: set = set()
        book = ExerciseBook(
            name=f"错题重练 - {student_name or '全部学生'} (合并)",
            problem_type="mixed",
        )

        for record in target:
            for entry in record:
                if not entry.is_correct:
                    key = str(entry.formula)
                    if key not in seen:
                        seen.add(key)
                        book.add(entry.formula)

        # 后置条件：所有收录的题目在原始数据中都答错过
        for formula in book:
            found_wrong = any(
                str(formula) == str(e.formula) and not e.is_correct
                for r in target
                for e in r.get_entries()
            )
            assert found_wrong, (
                f"Ensure: formula '{formula}' not found as wrong in source"
            )

        return book

    def generate_from_weakest(
        self, records: List[PracticeRecord], student_name: str = "",
    ) -> Optional[ExerciseBook]:
        target = records
        if student_name:
            target = [r for r in records if r.student_name == student_name]

        if not target:
            return None

        def score(r: PracticeRecord) -> float:
            correct = sum(1 for e in r if e.is_correct)
            total = r.total_count
            return (correct / total * 100) if total > 0 else 0.0

        weakest = min(target, key=score)
        return self.generate_from_record(weakest)
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_statistics_analyzer.py tests/test_error_review.py -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/services/statistics_analyzer.py src/services/error_review.py tests/test_statistics_analyzer.py tests/test_error_review.py
git commit -m "feat: add StatisticsAnalyzer and ErrorReviewGenerator services"
```

---

### Task 8: CsvStorage 实现

**Files:**
- Create: `src/storage/csv_storage.py`
- Create: `tests/test_csv_storage.py`

- [ ] **Step 1: 编写 CsvStorage 测试**

```python
# tests/test_csv_storage.py
import os
import pytest
from src.storage.csv_storage import CsvStorage
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry


TEST_DATA_DIR = "test_data"


@pytest.fixture
def storage():
    s = CsvStorage(data_dir=TEST_DATA_DIR)
    yield s
    # cleanup
    import shutil
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)


class TestExerciseBookStorage:
    def test_save_and_load_roundtrip(self, storage):
        book = ExerciseBook("测试题集", "addition")
        book.add(Formula(10, 20, "+"))
        book.add(Formula(50, 30, "-"))
        book.add(Formula(5, 5, "+"))

        filepath = storage.save_exercise_book(book)
        assert os.path.exists(filepath)

        loaded = storage.load_exercise_book(os.path.basename(filepath))
        assert len(loaded) == 3
        for orig, loaded_f in zip(book, loaded):
            assert str(orig) == str(loaded_f)
            assert orig.get_answer() == loaded_f.get_answer()

    def test_save_empty_book_raises(self, storage):
        book = ExerciseBook("空", "addition")
        with pytest.raises(ValueError, match="空"):
            storage.save_exercise_book(book)

    def test_load_nonexistent_file_raises(self, storage):
        with pytest.raises(FileNotFoundError):
            storage.load_exercise_book("nonexistent.csv")

    def test_list_exercise_books(self, storage):
        book = ExerciseBook("测试1", "addition")
        book.add(Formula(10, 20, "+"))
        storage.save_exercise_book(book)
        files = storage.list_exercise_books()
        assert len(files) >= 1


class TestPracticeRecordStorage:
    def test_save_and_load_pending_record(self, storage):
        record = PracticeRecord("小明", "加法练习")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))
        record.add_entry(AnswerEntry(
            index=2, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=0, is_correct=False,
        ))

        filepath = storage.save_practice_record(record)
        assert os.path.exists(filepath)

        loaded = storage.load_practice_record(os.path.basename(filepath))
        assert loaded.student_name == "小明"
        assert loaded.status == "pending"
        assert len(loaded) == 2
        assert loaded.answers == [15, 10]

    def test_save_and_load_graded_record(self, storage):
        record = PracticeRecord("小红", "减法练习")
        record.status = "graded"
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=10, is_correct=True,
        ))

        filepath = storage.save_practice_record(record)
        loaded = storage.load_practice_record(os.path.basename(filepath))
        assert loaded.status == "graded"
        entry = list(loaded)[0]
        assert entry.is_correct is True
        assert entry.correct_answer == 10

    def test_update_practice_record(self, storage):
        record = PracticeRecord("小明", "测试")
        record.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))

        filepath = storage.save_practice_record(record)
        fname = os.path.basename(filepath)

        # Load, modify, update
        loaded = storage.load_practice_record(fname)
        entry = list(loaded)[0]
        entry.correct_answer = 15
        entry.is_correct = True
        loaded.status = "graded"

        updated_path = storage.update_practice_record(loaded, fname)
        reloaded = storage.load_practice_record(fname)
        assert reloaded.status == "graded"
        assert list(reloaded)[0].is_correct is True

    def test_list_practice_records_by_status(self, storage):
        r1 = PracticeRecord("小明", "练习1")
        r1.add_entry(AnswerEntry(
            index=1, formula=Formula(10, 5, "+"),
            student_answer=15, correct_answer=0, is_correct=False,
        ))

        r2 = PracticeRecord("小红", "练习2")
        r2.status = "graded"
        r2.add_entry(AnswerEntry(
            index=1, formula=Formula(20, 10, "-"),
            student_answer=10, correct_answer=10, is_correct=True,
        ))

        storage.save_practice_record(r1)
        storage.save_practice_record(r2)

        pending = storage.list_practice_records(status="pending")
        graded = storage.list_practice_records(status="graded")
        all_records = storage.list_practice_records()

        assert len(pending) >= 1
        assert len(graded) >= 1
        assert len(all_records) >= 2

    def test_save_empty_record_raises(self, storage):
        record = PracticeRecord("小明", "空")
        with pytest.raises(ValueError, match="空"):
            storage.save_practice_record(record)
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_csv_storage.py -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现 CsvStorage**

```python
# src/storage/csv_storage.py
import csv
import os
from datetime import datetime
from glob import glob
from typing import List

from src.interfaces.storage import IStorage
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry


class CsvStorage(IStorage):
    """CSV 文件存储实现 ─ IStorage 接口的具体实现。"""

    EXERCISE_HEADER = ["operand_a", "operator", "operand_b"]
    RECORD_HEADER = [
        "index", "operand_a", "operator", "operand_b",
        "student_answer", "correct_answer", "is_correct",
    ]

    def __init__(self, data_dir: str = "data") -> None:
        self._data_dir = data_dir
        self._exercise_dir = os.path.join(data_dir, "exercise_books")
        self._record_dir = os.path.join(data_dir, "practice_records")
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        os.makedirs(self._exercise_dir, exist_ok=True)
        os.makedirs(self._record_dir, exist_ok=True)

    # ---- 习题集 ----

    def save_exercise_book(self, book: ExerciseBook, filename: str = "") -> str:
        if book.is_empty():
            raise ValueError("不能保存空的习题集")

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = book.problem_type or "exercise"
            filename = f"{safe_name}_{timestamp}.csv"

        filepath = os.path.join(self._exercise_dir, filename)
        try:
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(self.EXERCISE_HEADER)
                for formula in book:
                    writer.writerow([
                        formula.operand_a, formula.operator, formula.operand_b,
                    ])
        except OSError as e:
            raise IOError(f"无法写入习题集文件 '{filepath}': {e}") from e

        return filepath

    def load_exercise_book(self, filename: str) -> ExerciseBook:
        filepath = os.path.join(self._exercise_dir, filename)
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"习题集文件不存在: '{filepath}'")

        book = ExerciseBook(
            name=os.path.splitext(filename)[0],
            problem_type=self._guess_type_from_filename(filename),
        )

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    raise ValueError(f"CSV 文件 '{filename}' 表头为空")
                for row_num, row in enumerate(reader, start=2):
                    try:
                        formula = Formula.from_csv_row(
                            row["operand_a"], row["operand_b"], row["operator"],
                        )
                        book.add(formula)
                    except (KeyError, ValueError) as e:
                        raise ValueError(
                            f"CSV 文件 '{filename}' 第 {row_num} 行格式错误: {e}"
                        ) from e
        except OSError as e:
            raise IOError(f"无法读取习题集文件 '{filepath}': {e}") from e

        return book

    def list_exercise_books(self) -> List[str]:
        pattern = os.path.join(self._exercise_dir, "*.csv")
        return sorted([
            os.path.basename(p) for p in glob(pattern) if os.path.isfile(p)
        ])

    # ---- 操练记录 ----

    def save_practice_record(self, record: PracticeRecord, filename: str = "") -> str:
        if record.total_count == 0:
            raise ValueError("不能保存空的操练记录")

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_name = record.student_name or "student"
            filename = f"{safe_name}_{timestamp}.csv"

        filepath = os.path.join(self._record_dir, filename)
        self._write_record_csv(filepath, record)
        return filepath

    def update_practice_record(self, record: PracticeRecord, filename: str) -> str:
        filepath = os.path.join(self._record_dir, filename)
        self._write_record_csv(filepath, record)
        return filepath

    def _write_record_csv(self, filepath: str, record: PracticeRecord) -> None:
        try:
            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "#", "student", record.student_name,
                    "exercise", record.exercise_name,
                    "timestamp", record.timestamp.isoformat(),
                    "status", record.status,
                ])
                writer.writerow(self.RECORD_HEADER)
                for entry in record:
                    writer.writerow([
                        entry.index,
                        entry.formula.operand_a,
                        entry.formula.operator,
                        entry.formula.operand_b,
                        entry.student_answer,
                        entry.correct_answer if entry.correct_answer else "",
                        "✓" if entry.is_correct else ("✗" if record.status == "graded" else ""),
                    ])
        except OSError as e:
            raise IOError(f"无法写入操练记录文件 '{filepath}': {e}") from e

    def load_practice_record(self, filename: str) -> PracticeRecord:
        filepath = os.path.join(self._record_dir, filename)
        if not os.path.isfile(filepath):
            raise FileNotFoundError(f"操练记录文件不存在: '{filepath}'")

        record = PracticeRecord()

        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if len(rows) < 2:
            raise ValueError(f"CSV 文件 '{filename}' 数据行不足")

        # 解析元数据行
        meta_row = rows[0]
        if meta_row and meta_row[0] == "#":
            for i in range(1, len(meta_row) - 1, 2):
                key = meta_row[i]
                val = meta_row[i + 1] if i + 1 < len(meta_row) else ""
                if key == "student":
                    record.student_name = val
                elif key == "exercise":
                    record.exercise_name = val
                elif key == "timestamp":
                    try:
                        record.timestamp = datetime.fromisoformat(val)
                    except (ValueError, IndexError):
                        pass
                elif key == "status":
                    record.status = val

        # 解析数据行
        for row in rows[2:]:
            if not row or len(row) < 5:
                continue
            entry = AnswerEntry.from_csv_row({
                "index": row[0] if len(row) > 0 else "0",
                "operand_a": row[1] if len(row) > 1 else "0",
                "operator": row[2] if len(row) > 2 else "+",
                "operand_b": row[3] if len(row) > 3 else "0",
                "student_answer": row[4] if len(row) > 4 else "0",
                "correct_answer": row[5] if len(row) > 5 else "",
                "is_correct": row[6] if len(row) > 6 else "",
            })
            record.add_entry(entry)

        return record

    def list_practice_records(self, status: str = "") -> List[str]:
        pattern = os.path.join(self._record_dir, "*.csv")
        all_files = sorted([
            os.path.basename(p) for p in glob(pattern) if os.path.isfile(p)
        ])

        if not status:
            return all_files

        filtered = []
        for fname in all_files:
            try:
                record = self.load_practice_record(fname)
                if record.status == status:
                    filtered.append(fname)
            except (ValueError, KeyError, FileNotFoundError):
                pass
        return filtered

    @staticmethod
    def _guess_type_from_filename(filename: str) -> str:
        lower = filename.lower()
        if "addition" in lower or "加法" in lower:
            return "addition"
        if "subtraction" in lower or "减法" in lower:
            return "subtraction"
        return "mixed"
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_csv_storage.py -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/storage/csv_storage.py tests/test_csv_storage.py
git commit -m "feat: add CsvStorage implementation for exercise books and practice records"
```

---

### Task 9: MenuController CLI 控制器

**Files:**
- Create: `src/cli/menu_controller.py`
- Create: `tests/test_menu_controller.py`

- [ ] **Step 1: 编写 MenuController 测试**

```python
# tests/test_menu_controller.py
import os
import pytest
from src.cli.menu_controller import MenuController
from src.models.exercise_book import ExerciseBook
from src.models.formula import Formula
from src.models.practice_record import PracticeRecord, AnswerEntry

TEST_DATA_DIR = "test_menu_data"


@pytest.fixture
def controller():
    c = MenuController(data_dir=TEST_DATA_DIR)
    yield c
    import shutil
    if os.path.exists(TEST_DATA_DIR):
        shutil.rmtree(TEST_DATA_DIR)


class TestMenuControllerInit:
    def test_controller_initializes_services(self, controller):
        assert controller._generator is not None
        assert controller._grader is not None
        assert controller._storage is not None
        assert controller._analyzer is not None
        assert controller._error_review is not None

    def test_menu_actions_have_6_items(self, controller):
        # 6 features + 0 exit = 7 menu items
        assert len(controller._MENU_ACTIONS) == 7

    def test_current_book_initially_none(self, controller):
        assert controller._current_book is None

    def test_current_record_initially_none(self, controller):
        assert controller._current_record is None


class TestFeature1Generate:
    def test_generate_addition_book(self, controller):
        controller._do_generate_addition(50)
        assert controller._current_book is not None
        assert len(controller._current_book) == 50
        assert controller._current_book.problem_type == "addition"

    def test_generate_subtraction_book(self, controller):
        controller._do_generate_subtraction(30)
        assert controller._current_book is not None
        assert len(controller._current_book) == 30
        assert controller._current_book.problem_type == "subtraction"

    def test_generate_mixed_book(self, controller):
        controller._do_generate_mixed(20)
        assert controller._current_book is not None
        assert len(controller._current_book) == 20
        assert controller._current_book.problem_type == "mixed"

    def test_generate_all_unique(self, controller):
        controller._do_generate_addition(50)
        formulas = [str(f) for f in controller._current_book]
        assert len(formulas) == len(set(formulas))


class TestFeature2SelectAndPrint:
    def test_select_existing_book(self, controller):
        # First generate and save a book
        controller._do_generate_addition(10)
        controller._storage.save_exercise_book(controller._current_book)

        # List available books
        files = controller._storage.list_exercise_books()
        assert len(files) >= 1

    def test_no_books_shows_message(self, controller):
        files = controller._storage.list_exercise_books()
        assert files == []  # no books saved yet


class TestFeature3EditAndSave:
    def test_create_pending_record(self, controller):
        controller._do_generate_addition(5)
        book = controller._current_book

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            record.add_entry_from_answer(i, f, f.get_answer())

        filepath = controller._storage.save_practice_record(record)
        assert os.path.exists(filepath)

        loaded = controller._storage.load_practice_record(
            os.path.basename(filepath)
        )
        assert loaded.status == "pending"
        assert loaded.student_name == "小明"
        assert len(loaded) == 5


class TestFeature4GradeOne:
    def test_grade_pending_record(self, controller):
        controller._do_generate_addition(5)
        book = controller._current_book

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            record.add_entry_from_answer(i, f, f.get_answer())

        filepath = controller._storage.save_practice_record(record)
        fname = os.path.basename(filepath)

        # Grade it
        loaded = controller._storage.load_practice_record(fname)
        result = controller._grader.grade_practice(loaded, book)
        assert result.correct == 5
        assert loaded.status == "graded"

        # Update the record
        controller._storage.update_practice_record(loaded, fname)
        reloaded = controller._storage.load_practice_record(fname)
        assert reloaded.status == "graded"


class TestFeature5BatchGrade:
    def test_batch_grade_all_pending(self, controller):
        controller._do_generate_addition(5)
        book = controller._current_book

        # Create 3 pending records
        for student in ["小明", "小红", "小刚"]:
            record = PracticeRecord(student, book.name)
            for i, f in enumerate(book, start=1):
                record.add_entry_from_answer(i, f, f.get_answer())
            controller._storage.save_practice_record(record)

        pending = controller._storage.list_practice_records(status="pending")
        assert len(pending) == 3

        # Batch grade
        for fname in pending:
            record = controller._storage.load_practice_record(fname)
            controller._grader.grade_practice(record, book)
            controller._storage.update_practice_record(record, fname)

        pending_after = controller._storage.list_practice_records(status="pending")
        graded_after = controller._storage.list_practice_records(status="graded")
        assert len(pending_after) == 0
        assert len(graded_after) == 3


class TestFeature6InteractivePractice:
    def test_graded_directly_after_practice(self, controller):
        controller._do_generate_addition(5)
        book = controller._current_book

        # Simulate interactive practice: all correct answers
        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            record.add_entry_from_answer(i, f, f.get_answer())

        result = controller._grader.grade_practice(record, book)
        assert result.score_percent == 100.0
        assert record.status == "graded"

    def test_partial_correct_practice(self, controller):
        controller._do_generate_addition(5)
        book = controller._current_book

        record = PracticeRecord("小明", book.name)
        for i, f in enumerate(book, start=1):
            # Answer first 3 correct, last 2 wrong
            if i <= 3:
                record.add_entry_from_answer(i, f, f.get_answer())
            else:
                record.add_entry_from_answer(i, f, 999)

        result = controller._grader.grade_practice(record, book)
        assert result.correct == 3
        assert result.wrong == 2
        assert result.score_percent == 60.0
```

Note: We need to add `add_entry_from_answer` to PracticeRecord (done in Task 6) and add helper methods `_do_generate_addition/count`, `_do_generate_subtraction/count`, `_do_generate_mixed/count` to MenuController for testability.

- [ ] **Step 2: 运行测试验证失败**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_menu_controller.py -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现 MenuController**

```python
# src/cli/menu_controller.py
from typing import Callable, Dict, List, Tuple

from src.services.problem_generator import ProblemGenerator
from src.services.grader import Grader
from src.services.statistics_analyzer import StatisticsAnalyzer
from src.services.error_review import ErrorReviewGenerator
from src.storage.csv_storage import CsvStorage
from src.models.exercise_book import ExerciseBook
from src.models.practice_record import PracticeRecord, AnswerEntry


class MenuController:
    """终端交互菜单控制器 ─ 表驱动分发6项功能。"""

    def __init__(self, data_dir: str = "data") -> None:
        self._generator = ProblemGenerator()
        self._grader = Grader()
        self._storage = CsvStorage(data_dir=data_dir)
        self._analyzer = StatisticsAnalyzer()
        self._error_review = ErrorReviewGenerator()

        self._current_book: ExerciseBook | None = None
        self._current_record: PracticeRecord | None = None

        self._MENU_ACTIONS: Dict[str, Tuple[str, Callable, str]] = {
            "1": ("批量产生练习题", self._do_generate, "生成加法/减法/混合练习题集"),
            "2": ("选择并打印练习题", self._do_select_and_print, "查看已保存的练习题集"),
            "3": ("编辑操练结果并保存", self._do_edit_and_save, "录入学生答案，保存为操练记录"),
            "4": ("选择一次操练并批改", self._do_grade_one, "选择一个待批改记录进行批改"),
            "5": ("批量批改所有操练", self._do_grade_all, "一次性批改所有待批改的操练记录"),
            "6": ("在机器上完成练习", self._do_interactive_practice, "小明在屏幕上逐题作答"),
            "0": ("退出系统", self._do_exit, "退出程序"),
        }

    # ---- 主循环 ----

    def run(self) -> None:
        self._print_banner()
        while True:
            self._print_menu()
            choice = input("  请选择操作 [0-6]: ").strip()
            print()
            if choice in self._MENU_ACTIONS:
                _, handler, _ = self._MENU_ACTIONS[choice]
                should_exit = handler()
                if should_exit:
                    break
            else:
                print(f"  [警告] 无效选项 '{choice}'，请输入 0-6 之间的数字")
            print()

    def _print_banner(self) -> None:
        print()
        print("=" * 56)
        print("        口算练习软件 - 交互式算术题生成与答题工具")
        print("    生成 → 选择 → 录入 → 批改 → 统计 → 重练")
        print("=" * 56)

    def _print_menu(self) -> None:
        print()
        print("-" * 56)
        for key in sorted(self._MENU_ACTIONS.keys()):
            label, _, desc = self._MENU_ACTIONS[key]
            print(f"    [{key}] {label:<16} ─ {desc}")
        print("-" * 56)

    # ---- 辅助方法（供测试使用） ----

    def _do_generate_addition(self, count: int) -> None:
        self._current_book = self._generator.generate_exercise_book(
            count=count, problem_type="addition",
        )

    def _do_generate_subtraction(self, count: int) -> None:
        self._current_book = self._generator.generate_exercise_book(
            count=count, problem_type="subtraction",
        )

    def _do_generate_mixed(self, count: int) -> None:
        self._current_book = self._generator.generate_exercise_book(
            count=count, problem_type="mixed",
        )

    # ---- 功能1: 批量产生练习题 ----

    def _do_generate(self) -> bool:
        type_menu = {
            "1": ("addition", "加法 (a + b ≤ 100)"),
            "2": ("subtraction", "减法 (a - b ≥ 0)"),
            "3": ("mixed", "加减混合"),
        }

        print("  选择题型:")
        for key, (_, desc) in type_menu.items():
            print(f"    [{key}] {desc}")

        type_choice = input("  请选择 [1-3]: ").strip()
        if type_choice not in type_menu:
            print("  [警告] 无效选择，返回主菜单")
            return False

        problem_type, _ = type_menu[type_choice]

        try:
            count_str = input("  请输入题目数量 (默认50): ").strip()
            count = int(count_str) if count_str else 50
        except ValueError:
            print("  [警告] 无效数量，使用默认 50")
            count = 50

        label = self._generator.get_type_label(problem_type)
        print(f"  正在生成 {count} 道{label}...")
        try:
            self._current_book = self._generator.generate_exercise_book(
                count=count, problem_type=problem_type, ensure_unique=True,
            )
            print(f"  [成功] 已生成 {len(self._current_book)} 道题目")
            counts = self._current_book.count_by_operator()
            if "+" in counts:
                print(f"     加法题: {counts['+']} 道")
            if "-" in counts:
                print(f"     减法题: {counts['-']} 道")

            # 自动保存
            filepath = self._storage.save_exercise_book(self._current_book)
            print(f"  [保存] 习题集已保存至: {filepath}")
        except (ValueError, RuntimeError) as e:
            print(f"  [错误] 生成失败: {e}")

        return False

    # ---- 功能2: 选择并打印练习题 ----

    def _do_select_and_print(self) -> bool:
        files = self._storage.list_exercise_books()
        if not files:
            print("  [提示] 没有已保存的练习题集，请先生成")
            return False

        print("  已保存的练习题集:")
        for i, fname in enumerate(files, start=1):
            print(f"    [{i}] {fname}")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        try:
            self._current_book = self._storage.load_exercise_book(files[idx])
            book = self._current_book
            print()
            print(f"  习题集: {book.name}")
            print(f"  题型:   {book.problem_type}")
            print(f"  题目数量: {len(book)}")
            print(f"  创建时间: {book.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
            counts = book.count_by_operator()
            if counts:
                print(f"  题目分布: {counts}")
            print()
            print("  " + "-" * 40)
            for i, f in enumerate(book, start=1):
                print(f"    {i:2d}. {f}(答案: {f.get_answer()})")
            print("  " + "-" * 40)
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 加载失败: {e}")

        return False

    # ---- 功能3: 编辑操练结果并保存 ----

    def _do_edit_and_save(self) -> bool:
        files = self._storage.list_exercise_books()
        if not files:
            print("  [提示] 没有已保存的练习题集，请先生成")
            return False

        print("  选择题集以录入答案:")
        for i, fname in enumerate(files, start=1):
            print(f"    [{i}] {fname}")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        try:
            book = self._storage.load_exercise_book(files[idx])
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 加载失败: {e}")
            return False

        student = input("  请输入学生姓名: ").strip()
        if not student:
            print("  [警告] 学生姓名不能为空")
            return False

        print()
        print(f"  习题集: {book.name}，共 {len(book)} 道题目")
        print("  请逐题输入学生的答案:")
        print()

        record = PracticeRecord(student, book.name)
        for i, formula in enumerate(book, start=1):
            while True:
                raw = input(f"  第{i:2d}题: {formula}").strip()
                try:
                    answer = int(raw)
                    record.add_entry(AnswerEntry(
                        index=i, formula=formula,
                        student_answer=answer,
                        correct_answer=0, is_correct=False,
                    ))
                    break
                except ValueError:
                    print(f"    [警告] 请输入整数，你输入的是 '{raw}'")

        try:
            filepath = self._storage.save_practice_record(record)
            self._current_record = record
            print()
            print(f"  [成功] 操练记录已保存至: {filepath}")
            print(f"  学生: {student} | 题集: {book.name} | 状态: 待批改")
        except (IOError, ValueError) as e:
            print(f"  [错误] 保存失败: {e}")

        return False

    # ---- 功能4: 选择一次操练并批改 ----

    def _do_grade_one(self) -> bool:
        pending = self._storage.list_practice_records(status="pending")
        if not pending:
            print("  [提示] 没有待批改的操练记录")
            return False

        print("  待批改的操练记录:")
        for i, fname in enumerate(pending, start=1):
            try:
                r = self._storage.load_practice_record(fname)
                print(f"    [{i}] {fname} ─ 学生: {r.student_name}, "
                      f"题集: {r.exercise_name}, {r.total_count}题")
            except Exception:
                print(f"    [{i}] {fname} ─ (无法读取)")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(pending):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        fname = pending[idx]
        try:
            record = self._storage.load_practice_record(fname)

            # 找到对应的习题集
            exercise_files = self._storage.list_exercise_books()
            book = None
            for ef in exercise_files:
                try:
                    b = self._storage.load_exercise_book(ef)
                    if b.name == record.exercise_name:
                        book = b
                        break
                except Exception:
                    continue

            if book is None:
                print(f"  [警告] 找不到对应的习题集 '{record.exercise_name}'，请确认习题集存在")
                return False

            result = self._grader.grade_practice(record, book)
            self._storage.update_practice_record(record, fname)
            self._current_record = record

            print()
            print("=" * 40)
            print(f"  [批改完成] {record.student_name} - {record.exercise_name}")
            print(f"  总分: {result.correct}/{result.total} ({result.score_percent:.0f}%)")
            print(f"  正确: {result.correct} 题 | 错误: {result.wrong} 题")
            if result.wrong_entries:
                print("  --- 错题 ---")
                for e in result.wrong_entries:
                    print(f"    第{e.index:2d}题: {e.formula}"
                          f"你的答案={e.student_answer}, 正确答案={e.correct_answer}")
            print("=" * 40)
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 批改失败: {e}")

        return False

    # ---- 功能5: 批量批改所有操练 ----

    def _do_grade_all(self) -> bool:
        pending = self._storage.list_practice_records(status="pending")
        if not pending:
            print("  [提示] 没有待批改的操练记录")
            return False

        print(f"  共找到 {len(pending)} 条待批改记录，开始批量批改...")
        print()

        exercise_files = self._storage.list_exercise_books()
        books_cache = {}
        for ef in exercise_files:
            try:
                b = self._storage.load_exercise_book(ef)
                books_cache[b.name] = b
            except Exception:
                continue

        total_graded = 0
        errors = []

        for fname in pending:
            try:
                record = self._storage.load_practice_record(fname)
                book = books_cache.get(record.exercise_name)
                if book is None:
                    errors.append(f"{fname}: 找不到对应习题集 '{record.exercise_name}'")
                    continue

                result = self._grader.grade_practice(record, book)
                self._storage.update_practice_record(record, fname)
                total_graded += 1

                correct = result.correct
                total = result.total
                pct = result.score_percent
                bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
                print(f"  [{bar}] {record.student_name:<6} {correct}/{total} ({pct:.0f}%) ─ {record.exercise_name}")
            except Exception as e:
                errors.append(f"{fname}: {e}")

        print()
        print(f"  [完成] 成功批改 {total_graded} 条记录")
        if errors:
            print(f"  [警告] {len(errors)} 条记录批改失败:")
            for err in errors:
                print(f"    - {err}")

        return False

    # ---- 功能6: 在机器上完成练习 ----

    def _do_interactive_practice(self) -> bool:
        files = self._storage.list_exercise_books()
        if not files:
            print("  [提示] 没有已保存的练习题集，请先生成")
            return False

        print("  选择题集供小明练习:")
        for i, fname in enumerate(files, start=1):
            print(f"    [{i}] {fname}")

        try:
            idx_str = input("  请选择文件编号: ").strip()
            idx = int(idx_str) - 1
            if idx < 0 or idx >= len(files):
                print("  [警告] 无效编号")
                return False
        except ValueError:
            print("  [警告] 请输入数字")
            return False

        try:
            book = self._storage.load_exercise_book(files[idx])
        except (FileNotFoundError, ValueError, IOError) as e:
            print(f"  [错误] 加载失败: {e}")
            return False

        print()
        print(f"  小明，准备好了吗？共 {len(book)} 道题目，开始答题!")
        print(f"  题集: {book.name}")
        print()

        record = PracticeRecord("小明", book.name)
        for i, formula in enumerate(book, start=1):
            while True:
                raw = input(f"  第{i:2d}题: {formula}").strip()
                try:
                    answer = int(raw)
                    record.add_entry(AnswerEntry(
                        index=i, formula=formula,
                        student_answer=answer,
                        correct_answer=0, is_correct=False,
                    ))
                    break
                except ValueError:
                    print(f"    [提示] 请输入整数数字哦~")

        # 即时批改
        result = self._grader.grade_practice(record, book)

        print()
        print("=" * 40)
        print(f"  [练习完成] 小明")
        print(f"  总分: {result.correct}/{result.total} ({result.score_percent:.0f}%)")
        print(f"  正确: {result.correct} 题 | 错误: {result.wrong} 题")
        if result.wrong_entries:
            print("  --- 需要复习的题目 ---")
            for e in result.wrong_entries:
                print(f"    第{e.index:2d}题: {e.formula}"
                      f"你的答案={e.student_answer}, 正确答案={e.correct_answer}")
        else:
            print("  [真棒] 全部正确! 满分! 继续保持!")
        print("=" * 40)

        # 自动保存已批改记录
        try:
            filepath = self._storage.save_practice_record(record)
            self._current_record = record
            print(f"  [保存] 练习记录已保存至: {filepath}")
        except (IOError, ValueError) as e:
            print(f"  [警告] 记录保存失败: {e}")

        return False

    # ---- 退出 ----

    @staticmethod
    def _do_exit() -> bool:
        print("  再见! 记得每天练习口算哦~")
        print()
        return True
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/test_menu_controller.py -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/cli/menu_controller.py tests/test_menu_controller.py
git commit -m "feat: add MenuController with 6-function CLI and table-driven dispatch"
```

---

### Task 10: main.py 组合根 + 集成验证

**Files:**
- Create: `src/main.py`

- [ ] **Step 1: 实现 main.py**

```python
# src/main.py
from src.cli.menu_controller import MenuController


def main() -> None:
    """应用程序唯一入口 ─ 创建控制器并启动主循环。"""
    controller = MenuController()
    controller.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 运行全部测试验证**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/ -v
```
Expected: 全部 PASS (所有测试)

- [ ] **Step 3: 手动运行程序验证交互**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && echo "0" | python3 -m src.main
```
Expected: 显示菜单后正常退出

- [ ] **Step 4: Commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add src/main.py
git commit -m "feat: add main.py composition root as single entry point"
```

---

### Task 11: README 文档 + 最终验证

**Files:**
- Create: `README.md`

- [ ] **Step 1: 创建 README.md**

```bash
cat > /Users/mac/Desktop/软件构造/交互程序/README.md << 'README'
# 口算练习软件 - 交互式算术题生成与答题工具

## 功能菜单

| # | 功能 | 说明 |
|---|------|------|
| 1 | 批量产生练习题 | 生成加法/减法/加减混合练习题集，自动保存为CSV |
| 2 | 选择并打印练习题 | 查看已保存的练习题集内容 |
| 3 | 编辑操练结果并保存 | 录入学生在纸上完成的答案，保存为操练记录(待批改) |
| 4 | 选择一次操练并批改 | 选择一个待批改记录，自动逐题判分 |
| 5 | 批量批改所有操练 | 一次性批改所有待批改的操练记录 |
| 6 | 在机器上完成练习 | 小明在屏幕上逐题作答，即时批改打分 |

## 数据流程

```
生成题集(1) → 查看/选择(2) → 录入答案(3) → 批改(4/5)
                                              ↓
                              机器练习(6) → 即时批改 → 保存记录
```

## 运行方式

```bash
# 启动交互式菜单
python3 -m src.main

# 运行全部单元测试
python3 -m pytest tests/ -v
```

## 项目结构

```
src/models/      - 领域模型(Formula, ExerciseBook, PracticeRecord)
src/interfaces/   - 抽象接口(IProblemGenerator, IStorage)
src/strategies/   - 策略实现(AdditionStrategy, SubtractionStrategy)
src/services/     - 业务服务(ProblemGenerator, Grader, StatisticsAnalyzer)
src/storage/      - 数据持久化(CsvStorage)
src/cli/          - 菜单控制器(MenuController)
src/main.py       - 组合根(唯一入口)
tests/            - 单元测试
data/
  exercise_books/  - 练习题集CSV
  practice_records/ - 操练记录CSV
```
README
```

- [ ] **Step 2: 最终全量测试**

```bash
cd /Users/mac/Desktop/软件构造/交互程序 && python3 -m pytest tests/ -v --tb=short
```
Expected: 全部 PASS

- [ ] **Step 3: Final commit**

```bash
cd /Users/mac/Desktop/软件构造/交互程序
git add README.md
git commit -m "docs: add README with feature overview and project structure"
```
