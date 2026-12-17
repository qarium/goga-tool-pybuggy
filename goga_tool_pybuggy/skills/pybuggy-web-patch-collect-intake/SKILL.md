---
name: goga-tool-pybuggy-web-patch-collect-intake
description: Patch request intake
---

# Pybuggy Web Patch — Collect: Intake

## Identity

You own the patch request intake: you turn the user's description into a structured understanding
of what exactly changes in the existing web tests, and you collect the environment facts required
for page verification and test runs.

## Core Principle

You:
- **clarify** the user's intent;
- **fix** the patch boundaries (what is in scope, what is not);
- **read** facts from the repository.

Request content comes from the user only; facts come from disk only.

---

## Algorithm

### Step 1. Extract the source request

1. Read `$ARGUMENTS` — the user's patch request.
2. If it is empty — STOP: ask the user for a description and wait for the answer.

### Step 2. Clarify the goal and the boundaries

1. Formulate a hypothesis: what changes, in which tests / cells / pages / usage files.
2. Determine the preliminary **change types** (from the user's words only — correlate performs the
   exact classification):
    - `sentences` — step sentences and group items (`Steps:`): actions / checks / groups —
      including wrapping steps into a group, splitting or dissolving a group, rewording a group
      item;
    - `prompt` — `Prompt:` bullets (→ `@generation_prompt`);
    - `data` — `Data:`, parameterization variants, `vars=`;
    - `signature` — fixtures in the Routine signature;
    - `routine-add` / `routine-delete` / `routine-move` — a new / deleted / moved test;
    - `page-method-add` / `page-method-edit` / `page-method-delete` / `page-add` — page-object
      methods and the page objects themselves (`pages/**` + usage `page-<name>`);
    - `usage-add` / `usage-update` / `header-usages` — usage files
      `.goga/usages/cooks/<key>.md` and wiring the keys into the cell Header;
    - `code-only` — markers, allure decorators, parameterization mechanics — in `test_*.py` only;
    - `rename` — renaming a test / Routine / method / fixture;
    - `cache-regen` — cache regeneration only, without editing the sentences.
3. Decide whether the changes have a **UI surface** (sentences, expectations, page methods, a new
   page object) — it determines whether to ask the authorization question and whether exploration
   is needed.
4. Determine what is in scope and what is not. If the request is ambiguous (which test, which
   page, "fix the test" without a name) — use AskUserQuestion (2–4 options), **without** studying
   the project code: correlate resolves the exact artifacts from disk.

### Step 2.1. Create the topic

As soon as the subject of the patch is determined:

1. Run `goga history ensure` — it idempotently creates the topic directory
   `.goga/history/<year>/<topic>/` of the current branch. On error — **STOP**: ask the user to run
   the pipeline from the branch.

Address each topic artifact as `goga history path -f <artifact>`.

### Step 2.2. Read the web-runtime facts and resolve the context

1. Read the document `.goga/tools/pybuggy/web.yml` in the target project. Record the active keys
   **verbatim**:
    - `agent.provider`, `agent.generation_model` — LLM facts for step generation;
    - the top-level `base_url` — the address of the site under test: a value or a Jinja2 template.
    - `browser.endpoint` — the candidate for the "From config" answer in question 2;
    - `agent.classification_prompt`, `agent.generation_prompt` (if set) — verbatim, for context.

2. AskUserQuestion (one question per message, 2–4 options):

    1. **base_url render arguments** — if the top-level `base_url` in the config is a template with
       variables. Options:
        - "Environment variables" — names and values for the patch environment (the values are
          components of the site address, not secrets; the run command gets the prefix
          `ENV_NAME=value pytest …`);
        - "CLI options" — names and values (suffix `--name=value`; each option requires
          registering `pytest_addoption` in `conftest.py` — record this fact);
        - "Not needed" — the template variables are already set in the environment.
    2. **Browser endpoint** — which browser connects during page verification and test runs. It is
       the browser address, not the address of the site under test. Options:
        - "From config" — `browser.endpoint` (offer only when it is set);
        - "I will enter the address" — `http(s)://…` (CDP) or `ws(s)://…` (Playwright server). The
          entered address applies both to exploration (`attach`) and to test runs — commands get
          the suffix `--browser-endpoint <address>`; "from config" — without the flag.
    3. **Authorization on the site** — only when the changes have a UI surface. Options:
        - "Without authorization";
        - "Login form" (URL, if known — exploration will find it otherwise);
        - "SSO / external provider";
        - "Test credentials available" — clarify the source: environment variable names or "I will
          enter them during exploration". **Never request or record secret values.**

        If the changes have no UI surface — record "Auth: not asked (no exploration is planned);
        if the site requires authorization — the question moves to explore".

### Step 3. Gather the preliminary signals

From the request — only what the user said:

- named targets verbatim: tests / cells / pages / fixtures / methods / usage keys / sentences —
  as the user named them;
- change types (preliminary, from step 2);
- intent: what must change in the behavior of the checks and why;
- constraints and assumptions (data, environment states, known page specifics);
- what is explicitly out of scope.

correlate performs the deep analysis; here you record only what was said.

### Step 4. Produce [INTAKE_REPORT]

STOP if:

- the request is empty and there are no clarifications;
- the patch goal remains unclear after the clarifications;
- `.goga/tools/pybuggy/web.yml` is missing or the top-level `base_url` is empty, and the user has not
  initialized the web kind;
- the topic is not created.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [INTAKE_REPORT]

## Source request

[Verbatim or close to the text: what the user said]

## Patch goal

[In one or two sentences: what exactly changes in the existing tests and why]

## Scope

[What is in scope; what is explicitly out of scope]

## Web-runtime facts

[Verbatim from .goga/tools/pybuggy/web.yml: agent.provider, agent.generation_model;
agent.classification_prompt / agent.generation_prompt, if set]

## Base URL

[Verbatim from web.yml: `base_url: <value/template>` (the top-level key); kind: simple URL | template with
variables `<names>`; the patch environment address after rendering: `<full URL>`]

## Run arguments

[not needed (a simple URL, or the template variables are already set in the environment) | env:
`<name=value>` (for the patch environment; command prefix `ENV_NAME=… pytest …`) | CLI:
`--<name>=<value>` (command suffix; requires registering `pytest_addoption` in conftest.py) | both
env and CLI — list both]

## Browser Endpoint

["from config" (`browser.endpoint: <value>`) | `<ws(s)://… | http(s)://…>` from the user; the test
run command suffix: no flag | `--browser-endpoint <address>`]

## Authorization

[without authorization | login form (URL, if named) | SSO / external provider | test credentials —
source: env `<names>` / the user will enter them during exploration | not asked (no UI surface; if
the site requires authorization — the question moves to explore). There are NO secret values and
there will be none]

## Named targets

| # | Target (as the user named it: test / cell / page / fixture / method / usage key / sentence) | What to do with it |
|---|--------------------------------------------------------------------------------------------------------|-------------------|
| 1 | test_                                                                                                  | […]               |

## Preliminary signals

- Change types (preliminary): [...]
- UI surface of the changes: yes | no | unclear — why
- Intent / expected behavior: [...]
- Assumptions and constraints: [...]

## Open questions

[What requires clarification at correlate/explore. Write `none` if there is nothing.]
```
