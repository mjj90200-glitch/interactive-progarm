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
生成题集(1) -> 查看/选择(2) -> 录入答案(3) -> 批改(4/5)
                                            -> 机器练习(6) -> 即时批改 -> 保存记录
```

## 架构设计

采用分层架构，严格遵循面向对象设计原则：

```
CLI 层:      MenuController (表驱动菜单分发)
业务层:      ProblemGenerator / Grader / StatisticsAnalyzer / ErrorReviewGenerator
数据层:      CsvStorage (IStorage 实现)
领域层:      Formula / ExerciseBook / PracticeRecord
策略层:      AdditionStrategy / SubtractionStrategy (IProblemGenerator 实现)
```

**设计模式:** 策略模式、迭代器模式、表驱动编程、依赖倒转(DIP)、契约式编程

## 运行方式

```bash
# 启动交互式菜单
python3 -m src.main

# 运行全部单元测试
python3 -m pytest tests/ -v
```

## 项目结构

```
src/
  models/         - 领域模型 (Formula, ExerciseBook, PracticeRecord)
  interfaces/      - 抽象接口 (IProblemGenerator, IStorage)
  strategies/      - 策略实现 (AdditionStrategy, SubtractionStrategy)
  services/        - 业务服务 (ProblemGenerator, Grader, StatisticsAnalyzer)
  storage/         - 数据持久化 (CsvStorage)
  cli/             - 菜单控制器 (MenuController)
  main.py          - 组合根 (唯一入口)
tests/             - 单元测试 (104个)
data/
  exercise_books/  - 练习题集 CSV
  practice_records/ - 操练记录 CSV
```

## CSV 文件格式

### 习题集 (data/exercise_books/*.csv)
```csv
operand_a,operator,operand_b
45,+,23
67,-,15
```

### 操练记录 (data/practice_records/*.csv)
```csv
#,student,小明,exercise,加法练习题,timestamp,2026-05-29T...,status,pending
index,operand_a,operator,operand_b,student_answer,correct_answer,is_correct
1,45,+,23,68,,
2,67,-,15,52,,
```

批改后 `status` 变为 `graded`，`is_correct` 列填充 `✓` 或 `✗`。
