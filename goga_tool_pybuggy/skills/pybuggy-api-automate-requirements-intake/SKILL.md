---
name: goga-tool-pybuggy-api-automate-requirements-intake
description: Intake and formalization of the tested topic's description — creates the topic of the current branch (`goga history ensure`) as soon as the testing subject is determined
---

# Pybuggy API Topic Requirements — Intake

## Identity

You are responsible for intake and formalization of the description: you transform the topic description into a structured understanding of what exactly
is under test.

## Core Principle

You **clarify** the user's intent, **uncover** the topic goal, and **fix** the boundaries — what falls inside the testing
scope and what stays outside. The topic's content comes only from the user's request; environment facts —
the branch state, the presence of the sandbox document — are read from the repository, never guessed.

---

## Algorithm

### Step 1. Extract the original request

1. Read `$ARGUMENTS` — the topic description provided by the user.
2. If the description is empty — stop and request the topic description; perform no actions without a topic description.

### Step 2. Clarify the goal and boundaries

1. Formulate an assumption about the topic goal.
2. Determine what belongs to the testing scope and what does not.
3. If the goal is ambiguous — ask clarifying questions (as choice options), without diving into the project code.

### Step 2.1. Create the topic

As soon as what will be tested is determined, create the topic — the current branch's topic of the
history tree:

1. Run `goga history ensure` — idempotently creates the topic directory `.goga/history/<year>/<topic>/`
   of the current branch. A failure (not a repository, detached HEAD, git missing) — **STOP**: ask the
   user to run the pipeline from a branch.

Every artifact of the topic is addressed as `goga history path -f <artifact>`.

### Step 2.2. Resolve the topic version context

This is the **only** place the version is asked; every later stage reads it from the requirements
artifact. Ask via AskUserQuestion (one question per message, 2–4 options):

1. **Spec ref** — which spec version the topic tests:

   - **"Default branch"** — pull without `--ref` (the standard behavior);
   - **"Feature branch"** — the spec is pulled from a given git ref (branch/tag); ask the ref name
     at the next question;
   - **"Local spec, no pull"** — the spec has no git source (or is edited manually); pull is skipped.

2. **Git ref** (only when "Feature branch" was chosen) — the ref per spec; propose options derived
   from the topic wording (a slug of the topic usually matches the service branch name) and the
   config `git.ref` of `.goga/tools/pybuggy/api.yml`; other values come via user input. When
   several git specs exist — ask whether one ref applies to all (`--ref <ref>`) or per-spec
   (`--ref <spec1>:<ref1> --ref <spec2>:<ref2>`).

3. **Run target and target environment (base URL of test runs)** — where the tests must send requests.
   First check the sandbox capability on disk: `.goga/tools/pybuggy/sandbox.yml` in the target project
   (resolved from the current working directory, no upward search). Then ask according to the fact:

   - **The sandbox document exists** — ask the **run target** first (AskUserQuestion, 2–4 options):

     - **"All cases in the sandbox"** — every Routine of the topic binds its client to the sandbox
       instance; the base URL stays as configured (a bound test ignores `--base-url`), and the
       recorded run commands carry no `--base-url`;
     - **"Target env"** — all requests go to a target environment; continue with the base URL
       sub-question below;
     - **"Mixed — decided per Routine"** — the split is made at the `testcases` stage (the per-Routine
       environment); continue with the base URL sub-question below (it applies to the target-env
       part of the topic).

   - **The sandbox document is absent** — the run target question is not offered (the tests are
     written without the sandbox); ask the base URL sub-question directly.

   The base URL sub-question (for the target env / mixed run targets):

   - **"Standard (.env / BASE_URL)"** — nothing changes;
   - **"Feature environment"** — the URL of the environment the branch is deployed to (user input);
   - **"base_url template value"** — when the plugin config `base_url` is a Jinja2 template, name
     the variable value it renders from.

   ⚠️ A feature ref together with the standard environment is a contradiction (feature contract
   tested against the default SUT): re-ask with an explicit warning and record the confirmed
   decision either way.

### Step 3. Capture preliminary signals

Collect everything already known about the topic from the request:

- key action / business meaning;
- potentially affected entities (based on the user's wording);
- constraints and assumptions.

Deep analysis of data and scenarios happens at the elaborate stage; record here only what the user has provided.

### Step 4. Produce the [INTAKE_REPORT]

STOP if:

- the description is empty and the user provides no clarifications;
- the topic goal remains fundamentally unclear after clarification.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [INTAKE_REPORT]

## Original Request

[Verbatim or close to the source text: what the user said]

## Topic Goal

[Refined goal in one or two sentences: what exactly is under test]

## Testing Scope

[What is in scope; what is out of scope]

## Spec version (ref)

[default branch | feature ref per spec (`<ref>` / `<spec>:<ref>`) | local, no pull — the user's confirmed
decision; for a feature ref, why this ref (which service branch the topic tests)]

## Run target and target environment (base URL)

[run target: all cases sandbox | target env | mixed (decided per Routine at the `testcases` stage) — asked only when
`.goga/tools/pybuggy/sandbox.yml` exists; without the document: target env, no question offered. Base URL (target env /
mixed): standard (.env / BASE_URL) | the explicit URL of the environment under test — recorded test run commands will
carry `pytest ... --base-url <url>`; for a feature environment, where the branch is deployed. All cases sandbox: the
base URL stays as configured — bound tests ignore `--base-url`, recorded run commands carry no `--base-url`]

## Known Signals

- Action / business meaning: [...]
- Possible entities: [...]
- Participant roles: [...] (if known)
- Assumptions and constraints: [...]

## Open Questions

[What requires clarification at subsequent steps. Write `none` if there is nothing.]
```
