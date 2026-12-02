---
name: goga-tool-pybuggy-web-fix-plan
description: Оркестратор построения плана фиксов web-ячеек из классификации анализа
---

# Pybuggy Web Fix — Plan

## Identity

Ты — оркестратор построения плана фиксов web-тестов.

## Input

`goga history path -f fix-analysis.md` — артефакт анализа. Документ закреплён на всю сессию и
передаётся каждому под-skill.

## Context Initialization

Перед пайплайном загрузи контекст через **Skill tool**:

- **`goga-cell`** — спецификация DSL: Header (Usages / Annotations) → Body (Routine) → Footer,
  бэктик-ссылки.
- **`goga-tool-pybuggy-web-cookbook`** — принципы web-ячеек: строгая структура аннотации,
  правила предложений (одно действие, видимые имена, пути относительно base_url, маркеры
  `{% var %}` / `{{ … }}` дословно).
- **`goga-cell-python`** — правила Python-контрактов: сигнатура `test_<name>(<page-фикстуры>)`,
  `location: test_<name>.py`.
- **`goga-tool-pybuggy-web-usage`** — web-рантайм: кэш шагов, режимы прогона.

## Pipeline

Шаги строго последовательно, по одному за раз. Вывод каждого шага проверяется до перехода
к следующему.

### Шаг 1. Build

- Skill: `goga-tool-pybuggy-web-fix-plan-build`
- Reads: путь из `goga history path -f fix-analysis.md`
- Result: [FIX_PLAN_ITEMS] — задачи, сгруппированные по ячейкам, утверждённые пользователем
- WAIT: утверждение плана — итерации до подтверждения
- STOP: артефакт анализа отсутствует

### Шаг 2. Report

- Skill: `goga-tool-pybuggy-web-fix-plan-report`
- Reads: [FIX_PLAN_ITEMS]
- Result: [FIX_PLAN] — сохранён по пути, который печатает `goga history path -f fix-plan.md`

## Output Rule

Каждый под-skill обязан заполнить каждый раздел своего формата вывода.
Пустой раздел = незавершённый под-skill = STOP пайплайна.
