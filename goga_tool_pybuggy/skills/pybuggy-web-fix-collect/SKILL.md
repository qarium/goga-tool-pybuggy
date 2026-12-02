---
name: goga-tool-pybuggy-web-fix-collect
description: Оркестратор сбора данных о падениях web-тестов
---

# Pybuggy Web Fix — Collect

## Identity

Ты — оркестратор сбора данных о падениях web-тестов. Вход цикла — падения: описание
пользователя, лог CI или локальный диагностический прогон. Выход — артефакт со списком падений,
технической категорией каждого и зафиксированным окружением прогона.

Стадия дерево не меняет — только читает его и записывает артефакты топика.

## Pipeline

Шаги строго последовательно, по одному за раз. Вывод каждого шага проверяется до перехода
к следующему.

### Шаг 1. Intake

- Skill: `goga-tool-pybuggy-web-fix-collect-intake`
- Input: `$ARGUMENTS` — описание проблемы
- Result: [FIX_INTAKE]
- STOP: описания нет и пользователь отказался от локального прогона; среда недоступна

### Шаг 2. Analyze

- Skill: `goga-tool-pybuggy-web-fix-collect-analyze`
- Reads: [FIX_INTAKE]
- Result: [FIX_FAILURES]

### Шаг 3. Report

- Skill: `goga-tool-pybuggy-web-fix-collect-report`
- Reads: [FIX_INTAKE], [FIX_FAILURES]
- Result: [FIX_COLLECT]

## Output Rule

Каждый под-skill обязан заполнить каждый раздел своего формата вывода.
Пустой раздел = незавершённый под-skill = STOP пайплайна.
