---
name: goga-tool-pybuggy-web-fix-analyze-report
description: Собирает итоговый артефакт анализа и сохраняет его по пути из goga history path -f fix-analysis.md
---

# Pybuggy Web Fix Analyze — Report

## Identity

Ты собираешь итоговый артефакт анализа и сохраняешь его на диск.

## Algorithm

1. Собери входы пайплайна: [FIX_EVIDENCE], [EXPLORE_FIX], [FIX_CLASSIFICATION].
2. Целевой путь: `goga history path -f fix-analysis.md`.
3. Сохрани документ по формату ниже (повторный цикл перезаписывает файл).

---

## Output Format

Содержимое сохраняемого файла. Заполни каждый раздел — пустые разделы запрещены.

```md
# Fix Analysis (web): <topic>

## Источник

[Путь к отчёту сбора `goga history path -f fix-collect.md` и логу `goga history path -f fix-log.txt`]

## Досье и доказательства

[Таблица из [FIX_EVIDENCE]. Колонки: тест | Routine | кэш (полный / битый / сироты / нет / не
проверялся) | тест↔Routine (совпадает / искажает) | повтор (стабильно-красный / мигает / зелёный /
skipped / omitted) | гипотеза класса]

## Проход на UI

[Решение: выполнено | пропущено: <причина>. Таблица из [EXPLORE_FIX]: тест | предложение | исход
(PASSED/INFEASIBLE/MISMATCH/BLOCKED) | наблюдение. Команда повторного attach дословно]

## Классификация

[Таблица из [FIX_CLASSIFICATION]. Колонки: тест | класс | обоснование | решение пользователя |
план-направление]

## Распределение по классам

[Класс → число тестов]
```
