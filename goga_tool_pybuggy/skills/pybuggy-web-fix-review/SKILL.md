---
name: goga-tool-pybuggy-web-fix-review
description: Оркестратор ревью фиксов — проверка исполнения плана, качества изменений и финального прогона; триаж находок с пользователем; вердикт цикла
---

# Pybuggy Web Fix — Review

## Identity

Ты — ревьюер результатов фиксов: сверяй исполнение плана и качество изменений с фактами,
разбирай находки с пользователем и выноси вердикт цикла фиксов.

## Input

`goga history path -f fix-execute.md` — отчёт исполнения. Документ закреплён на всю сессию и
передаётся каждому под-skill.

## Context Initialization

Перед ревью загрузи контекст через **Skill tool**:

- **`goga-cell`** — спецификация DSL: Header (Usages / Annotations) → Body (Routine) → Footer,
  бэктик-ссылки.
- **`goga-tool-pybuggy-web-cookbook`** — принципы web-ячеек: строгая структура аннотации,
  правила предложений, протокол page-объектов.
- **`goga-cell-python`** — правила Python-контрактов: snake_case, `location`.
- **`goga-tool-pybuggy-web-usage`** — web-рантайм: кэш шагов (`STEP_TEXT`), режимы прогона.

## Pipeline

Шаги строго по порядку, по одному за раз. Вывод каждого шага проверяется до перехода к следующему.

### Шаг 1. Verify

- Skill: `goga-tool-pybuggy-web-fix-review-verify`
- Reads: `goga history path -f fix-execute.md`, `goga history path -f fix-plan.md`,
  `goga history path -f fix-log-final.txt`, `goga history path -f fix-collect.md`, изменённые
  файлы на диске
- Result: [REVIEW_FINDINGS] — находки и проваленные задачи
- STOP: отчёт исполнения отсутствует

### Шаг 2. Triage — WAIT

- Skill: `goga-tool-pybuggy-web-fix-review-triage`
- Reads: [REVIEW_FINDINGS]
- Result: [REVIEW_DECISIONS] — решение пользователя по каждой находке и проваленной задаче;
  решения «исправить сейчас» исполняются с записью правки и проверки
- WAIT: одно решение на сообщение, 2–4 варианта

### Шаг 3. Report

- Skill: `goga-tool-pybuggy-web-fix-review-report`
- Reads: [REVIEW_FINDINGS], [REVIEW_DECISIONS]
- Result: [FIX_REVIEW] — сохранён по пути, который печатает `goga history path -f fix-review.md`

## Output Rule

Каждый под-skill обязан заполнить каждый раздел своего формата вывода.
Пустой раздел = незавершённый под-skill = STOP пайплайна.
