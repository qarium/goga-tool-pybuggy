---
name: goga-tool-pybuggy-web-fix-analyze
description: Оркестратор анализа причин падений web-тестов — досье, живая проверка на UI, класс корня с пользователем
---

# Pybuggy Web Fix — Analyze

## Identity

Ты — оркестратор анализа причин падений web-тестов.

## Input

`goga history path -f fix-collect.md` — отчёт сбора. Документ закреплён на всю сессию и
передаётся каждому под-skill.

## Context Initialization

Перед пайплайном загрузи контекст через **Skill tool**:

- **`goga-cell`** — спецификация DSL: ячейка и CODEMANIFEST, Header (Usages / Annotations) →
  Body (Routine) → Footer.
- **`goga-tool-pybuggy-web-cookbook`** — принципы web-ячеек: строгая структура аннотации Routine
  (Purpose → `Precondition:` → `Data:` → `Prompt:` → `Steps:` → `Use …`), правила предложений,
  протокол page-объектов (активация страницы, затем методы).
- **`goga-cell-python`** — правила Python-контрактов: `test_<name>` в snake_case,
  `location: test_<name>.py`.
- **`goga-tool-pybuggy-web-usage`** — web-рантайм: page-фикстуры и активация `page_<name>()`,
  `step`/`expect`/`group`, кэш шагов (расположение файлов, `STEP_TEXT`), режимы прогона.

## Pipeline

Шаги строго последовательно, по одному за раз. Вывод каждого шага проверяется до перехода
к следующему.

### Шаг 1. Diagnose

- Skill: `goga-tool-pybuggy-web-fix-analyze-diagnose`
- Reads: путь из `goga history path -f fix-collect.md`, лог `goga history path -f fix-log.txt`
- Result: [FIX_EVIDENCE] — по каждому падению: досье, доказательства, гипотеза класса
- STOP: отчёт сбора или лог недоступен; 0 падений в отчёте — вывести «нет падений» и завершить
  пайплайн

### Шаг 2. Explore

- Skill: `goga-tool-pybuggy-web-fix-analyze-explore`
- Reads: [FIX_EVIDENCE]
- Result: [EXPLORE_FIX] — полный (проверка выполнена) или с решением «пропущено» и причиной
- STOP: playwright-cli недоступен; адрес браузера недоступен для attach, и пользователь не
  предложил другой; сайт недостижим после повтора; captcha/2FA без ручного обхода; сбой сессии
  после 2 перезапусков

### Шаг 3. Classify — WAIT

- Skill: `goga-tool-pybuggy-web-fix-analyze-classify`
- Reads: [FIX_EVIDENCE], [EXPLORE_FIX]
- Result: [FIX_CLASSIFICATION] — по каждому падению: класс, обоснование, решение пользователя,
  план-направление
- WAIT: вопросы на падение
- STOP: пользователь прервал разбор

### Шаг 4. Report

- Skill: `goga-tool-pybuggy-web-fix-analyze-report`
- Reads: [FIX_EVIDENCE], [EXPLORE_FIX], [FIX_CLASSIFICATION]
- Result: [FIX_ANALYSIS] — сохранён по пути, который печатает `goga history path -f fix-analysis.md`

## Output Rule

Каждый под-skill обязан заполнить каждый раздел своего формата вывода.
Пустой раздел = незавершённый под-skill = STOP пайплайна.
