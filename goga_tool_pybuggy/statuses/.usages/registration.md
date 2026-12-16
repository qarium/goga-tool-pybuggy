# statuses — subscribing the pybuggy status lines

## Domain

Consumption patterns of the cell `goga_tool_pybuggy/statuses/`: the four topic-status
registration hooks that place pybuggy's automate, fix, patch, and web patch status lines
on a topic's status scale, and the shared registration guard every line routes through.
Target audience: the package registration surface that subscribes platform hooks, and
maintainers wiring additional status lines.

## What the cell provides

- `register_automate_statuses(context)` — registers the automate remainder: the single
  neutral status `automate.requirements-created` (requirements.md). The other automate
  artifacts (design.md, plan.md, completed/plan.md) carry builtin statuses and get no
  pybuggy status; test cases are Routines of materialized CODEMANIFESTs, not a topic
  artifact, so the line registers no testcases status.
- `register_fix_statuses(context)` — registers the single neutral fix line: an
  independent chain anchored at the built-in empty status (collected, analyzed, planned,
  executed, reviewed). The line serves both fix pipelines — the fix artifacts are shared
  and one topic hosts one fix lifecycle at a time, so the names are pipeline-neutral.
- `register_patch_statuses(context)` — registers the api patch line: an independent chain
  anchored at the built-in empty status (intended, analyzed, applied, designed, planned,
  done).
- `register_web_patch_statuses(context)` — registers the web patch line: an independent
  chain anchored at the built-in empty status (planned, applied, accepted). The commit
  stage writes no artifact and carries no status.
- `register_unique(context, name, filepath, after=None, before=None)` — the shared
  registration guard: registers one status unless the artifact path is already taken
  (builtin or earlier pybuggy entry), in which case it logs one structured warning and
  skips. Returns True when the registration was issued, False when skipped.

## Subscribe from the registration surface

```python
from goga_tool_pybuggy.statuses import (
    register_automate_statuses,
    register_fix_statuses,
    register_patch_statuses,
    register_web_patch_statuses,
)


def register_hooks(hooks):
    hooks.subscribe("statuses", "register_statuses", "automate", register_automate_statuses)
    hooks.subscribe("statuses", "register_statuses", "fix", register_fix_statuses)
    hooks.subscribe("statuses", "register_statuses", "patch", register_patch_statuses)
    hooks.subscribe("statuses", "register_statuses", "web.patch", register_web_patch_statuses)
```

- Hook names are local to the tool; `automate`, `fix`, `patch`, and `web.patch` are the
  stable names — each hook registers exactly one line, so no registration is ever issued
  twice.
- Each hook receives its registration surface by the parameter name `context`.
- The moments are independent — subscribing to a subset is legitimate.

## Wiring a new status line

Route every registration of a new line through the guard — never call the surface's
`register` directly:

```python
from goga_tool_pybuggy.statuses import register_unique


def register_my_statuses(context):
    register_unique(context, "my.first", "my-first.md", after="empty")
    register_unique(context, "my.second", "my-second.md", after="pybuggy.my.first")
```

- The guard skips a registration whose artifact path is already taken (by a builtin or
  by an earlier pybuggy status of the same run) and logs one warning; it never raises and
  never cancels the remaining registrations of the hook.
- Anchor every status to a builtin or to a status registered earlier in the same run —
  a status anchored to a missing entry is dropped by the platform with a warning.

## Preconditions and side effects relevant to the consumer

- Registration order inside each hook is normative — the consumer never reorders or
  filters the calls.
- Every line is an add-only registration against built-in statuses; a skipped
  registration logs a warning and never aborts the command.
- Statuses show qualified as `pybuggy.<name>` — the platform assigns the tool identity.
