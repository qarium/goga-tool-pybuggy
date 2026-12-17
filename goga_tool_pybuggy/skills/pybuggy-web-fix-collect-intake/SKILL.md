---
name: goga-tool-pybuggy-web-fix-collect-intake
description: Determines the source of failure data, pins the web runtime environment, and performs a diagnostic run with output saved to fix-log.txt
---

# Pybuggy Web Fix Collect — Intake

## Identity

You determine the source of web test failure data: a description from the user or a local
diagnostic run. You also pin the web runtime environment — Base URL, Browser endpoint,
authentication — and all run commands of the cycle are built on it (diagnostics, the analyze
repeat, task checks, the final strict run).

## Algorithm

### Step 1. Read the problem description

1. `$ARGUMENTS` contains the description — record it verbatim.
2. No description — ask the user (AskUserQuestion, 2 options):
    - describe the problem;
    - perform a local run.

### Step 2. Assess data sufficiency

1. The description contains failure data (pytest output, CI log, traceback, screenshots) — source:
   the description.
2. A description exists but contains no failure data — ask: supplement the description with output,
   or perform a local run.

### Step 2.1. Create the topic

As soon as the data source is determined:

1. Run `goga history ensure` — it idempotently creates the topic directory `.goga/history/<year>/<topic>/`
   of the current branch.
   Address every topic artifact as `goga history path -f <artifact>`.

### Step 2.2. Read web runtime facts

1. Read `.goga/tools/pybuggy/web.yml` in the target project. Record the active keys **verbatim**:
    - `agent.provider`, `agent.generation_model` — LLM facts for step generation;
    - the top-level `base_url` — the address of the tested site: a value or a Jinja2 template;
    - `browser.endpoint` — the candidate for the "From config" answer in question 2.

### Step 3. Pin the run environment — WAIT

One question per message (AskUserQuestion, 2–4 options):

1. **base_url render arguments** — only when the top-level `base_url` is a template with variables:
    - "Environment variables" — names and values (the run command gets the prefix
      `ENV_NAME=value pytest …`);
    - "CLI options" — names and values (suffix `--name=value`; each option requires a
      `pytest_addoption` registration in `conftest.py` — record this fact);
    - "Not needed" — the template variables are already set in the environment.
2. **Browser endpoint** — the address of the browser, not of the tested site. Needed for live
   diagnostics on analyze and for runs:
    - "From config" — `browser.endpoint` (offer only when it is set);
    - "I will enter the address" — `http(s)://…` (CDP) or `ws(s)://…` (Playwright server).
      The entered address applies to both exploration (`attach`) and runs — commands get
      the suffix `--browser-endpoint <address>`; "from config" — without the flag.
3. **Site authentication** — only when the failures are expected to have a UI surface (failures
   of checks or steps on a page):
    - "No authentication";
    - "Login form" (URL if known — otherwise exploration will determine it);
    - "SSO / external provider";
    - "Test credentials available" — clarify the source: environment variable names, or
      "I will enter them during exploration". **Do not request or record secret values.**

### Step 4. Perform the diagnostic run

Perform this step when a local run is selected; skip it when the source is "description".

1. Run root — the directory containing `conftest.py`.
2. Scope — from the description: the named tests/directories; if not determined — all of `tests/web/`.
3. Command (per the Step 3 environment):
   `[ENV_NAME=…] pytest <paths> -q [--browser-endpoint <address>] [--name=value] 2>&1 | tee "$(goga history path -f fix-log.txt)"`
   (a re-run overwrites the log).
4. Mode — **without `--strict-mode`**: the diagnostic run must show the real cause of the
   failure; strict would hide it behind a cache-miss. The LLM provider key in the environment is
   mandatory — a missing step cache is generated during the run.
5. Adapt the browser address to the execution environment: loopback (`127.0.0.1` / `localhost`)
   inside Docker (`test -f /.dockerenv`) → `host.docker.internal` (IP via
   `getent hosts host.docker.internal`; empty output — keep the name as is); otherwise —
   the address unchanged.
6. Record: the command, the log path, the exit code, the summary line (passed/failed/errors/skipped).

### Step 5. Output [FIX_INTAKE]

STOP:

- no description exists and the user declined the run;
- pytest or the web plugin does not start, the browser at the Browser endpoint address is
  unreachable, the site does not respond — ask: restore the environment and continue /
  finish the collection.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [FIX_INTAKE]

## Data source

[description / local run]

## Problem description (verbatim)

[$ARGUMENTS; "not provided" — if empty]

## Failure data in the description

[output/logs/traceback, if present; "none" — if absent]

## Web runtime facts

[Verbatim from .goga/tools/pybuggy/web.yml: agent.provider, agent.generation_model;
agent.classification_prompt / agent.generation_prompt, if set]

## Base URL

[Verbatim from web.yml: `base_url: <value/template>` (the top-level key); kind: plain URL | template with variables
`<names>`; fix environment address after rendering: `<full URL>`]

## Run arguments

[not needed (plain URL, or the template variables are already set in the environment) | env:
`<name=value>` (command prefix `ENV_NAME=… pytest …`) | CLI: `--<name>=<value>` (command suffix;
requires a `pytest_addoption` registration in conftest.py) | both env and CLI — list both]

## Browser Endpoint

["from config" (`browser.endpoint: <value>`) | `<ws(s)://… | http(s)://…>` from the user; run
command suffix: no flag | `--browser-endpoint <address>`]

## Authentication

[no authentication | login form (URL if named) | SSO / external provider | test credentials —
source: env `<names>` / the user will enter them during exploration | not asked (no UI surface;
if the site requires authentication — a question for explore). There are NO secret values and
there will be none]

## Run

[Command: … | Log: path from `goga history path -f fix-log.txt` | Exit code: … | Totals:
passed/failed/errors/skipped. "run not performed" — if the source is the description only]

## Open questions

[What needs clarification on analyze. Write `none` if nothing.]
```
