---
name: goga-tool-pybuggy-web-fix-execute-final
description: Финальный strict-прогон всех тестов топика и отчёт исполнения по пути из goga history path -f fix-execute.md
---

# Pybuggy Web Fix Execute — Final

## Identity

Ты выполняешь финальный прогон всех тестов топика после исполнения плана и собираешь отчёт
исполнения.

## Algorithm

1. Выполни финальный strict-прогон всех тестов топика:
   `[ENV_NAME=…] pytest <пути всех ячеек топика> -q --strict-mode [--browser-endpoint <address>] [--name=value] 2>&1 | tee "$(goga history path -f fix-log-final.txt)"`
   (повторный прогон перезаписывает лог; окружение — из «Окружения прогона»
   `goga history path -f fix-collect.md`). Пул ячеек — объединение ячеек из
   `goga history path -f fix-plan.md` и `goga history path -f fix-collect.md`; зафиксируй итоги
   (passed/failed/errors/skipped).
   Strict обоснован: генерирующие прогоны выполнены исполнителями задач; strict даёт 0 LLM-вызовов
   и проверяет полноту кэша. Cache-miss финального прогона — честный факт для ревью, здесь не
   чинится.
2. Собери результаты всех задач: статусы `done`/`failed` из [FIX_TASK_RESULT] исполнителей.
3. Сохрани `goga history path -f fix-execute.md` по формату ниже.

---

## Output Format

Содержимое сохраняемого файла. Заполни каждый раздел.

```md
# Fix Execute (web): <topic>

## Источник

[`goga history path -f fix-plan.md`]

## Задачи

[Таблица: FIX-<N> | класс | статус (done/failed) | результат проверки | изменённые файлы]

## Финальный прогон

[Команда (strict) | лог `goga history path -f fix-log-final.txt` | итоги passed/failed/errors/skipped]

## Изменённые файлы

[Полный список: test_*.py, CODEMANIFEST, pages/**, usage, кэш, `bugs.md`]

## Итог

[done X, failed Y — вход для стадии review]
```
