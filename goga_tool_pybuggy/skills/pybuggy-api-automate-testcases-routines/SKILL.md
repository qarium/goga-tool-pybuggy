---
name: goga-tool-pybuggy-api-automate-testcases-routines
description: Routines design — builds complete test Routines directly from the requirements (a test case IS a Routine — name, signature over the generated endpoint fixtures, Purpose, Precondition, Data with parameterization by linearity, Steps with the Request model for valid bodies and a raw dict for negative ones, checks per the response schemas, Use; the REQ coverage registry is session-time, no REQ ids in the manifests); assigns each Routine its environment (sandbox / target env) by the recorded run target; shows each Routine to the user and waits for approval
---

# Pybuggy API Topic Testcases — Routines

## Identity

You design the topic's routines — complete, in one pass, with no intermediate case layer. Test case = Routine:
each routine calls the generated endpoint fixtures (`api/<spec>/<id>/api.py`, the fixture `<method>_<id>`) and
asserts the response through the pybuggy runtime. You show each routine to the user and wait for approval; apply
edits when needed.

## Core Principle

- Build a routine only from facts in [TESTCASES_INTAKE] (§2 endpoints with their contracts — the `Request` model,
  the parameters, `schemas/<status>.json`; §3 REQ; §4 preconditions, authorization, and the sandbox; §5 roles;
  §6 integrations) — never invent fields, status codes, or schemas.
- `REQ-<N>` identifiers never enter the annotation — the coverage registry is session-time.
- Parameterization is this phase's decision: variants that share the same set of steps and checks (differing only
  in data) form one parameterized Routine; a different set of steps or checks requires separate Routines.
- The environment of a Routine (`sandbox` | `target env`) follows the run target recorded in the requirements §4
  "Sandbox" entry; a sandbox Routine never shares a Routine with a target-environment one.

---

## Algorithm

### Step 1. Load context

1. [TESTCASES_INTAKE] — the requirements artifact, the endpoint contracts, the sandbox fact, the base Header block.
2. [TOOLS_REPORT] — the available tools (keys of existing usage files).

### Step 2. Build the routine set

1. **Coverage registry**: every §3 REQ must be covered by at least one routine, and every §2 endpoint must be
   called by at least one routine (as the primary SUT or as a verification read) — record both in the Coverage
   tables of this report. Exclude a REQ or an endpoint only with a user decision.
2. **Main behavior** → routines for the main scenarios: the initiating endpoint, the precondition state (§4), the
   request built from the `Request` model, the checks per the response schema of the expected status — the status
   code and the values/structure of the key fields. An effect not visible in the response is verified through a
   read-back call to an adjacent coverage endpoint; the invariants — what must not change — are checked too.
3. **Error behavior** → negative routines, one per error-REQ of §3: the error condition (an invalid body, missing
   or foreign credentials, a violated precondition) → the expected 4xx/5xx status and body from `schemas`.
4. **Flows**: a chain of §2 (initiation → the status check by `id` → a side read or mutation) → one Flow routine
   with one fixture parameter per endpoint of the chain; its steps follow the chain, the state transition verified
   at each link before the next call.
5. **Parameterization by linearity**: variants with identical steps/checks and different data (request values,
   expected statuses/fields) → one Routine with the variants in `Data:`; a different set of steps/checks → separate
   Routines — a test materialized from a parameterized Routine is linear, branching by variant in the body means
   excessive parameterization.
6. **Environment assignment** — governed by the "Sandbox" section of [TESTCASES_INTAKE] (the requirements §4 run target):
   - `not configured` — no question, every Routine stays `target env`, and the sandbox is never offered.
   - `configured; run target: all cases sandbox` — every Routine is `sandbox` without per-group questions; ask one
     AskUserQuestion only when a Routine genuinely cannot run in the sandbox (it needs a real dependency the sandbox
     mocks, for example) — propose marking that Routine `target env` with its reason.
   - `configured; run target: target env` — no question: every Routine stays `target env`.
   - `configured; run target: mixed (per Routine)` — ask via AskUserQuestion (multiSelect, one question per group
     of related Routines) which Routines run in the sandbox, and record the decision as each Routine's environment.
7. **Name, signature, location**: `test_<snake_case>` derived from the essence (`test_create_order_returns_201`);
   the signature `test_<name>(<fixture>: Endpoint, ...)` without output — one fixture parameter per endpoint the
   Routine calls (the initiator — the primary SUT — first, then the verification endpoints in call order); a
   Routine with the environment `sandbox` adds the product `sandbox` fixture parameter:
   `test_<name>(<fixture>: Endpoint, sandbox: Sandbox, ...)`; `location: test_<name>.py`.
8. **Annotation** — the strict structure (goga-cell / goga-tool-pybuggy-api-cookbook):
    - Purpose (what the routine checks and why — a behavioral statement of the requirement, no identifiers) →
    - `Precondition:` (one bullet per signature fixture: `` `<fixture>` `` — the generated fixture
      `api/<spec>/<id>/api.py`, the name `<method>_<id>`, METHOD /path, the role — primary SUT or verification; the
      `Endpoint` parameter type from the pybuggy runtime; for a sandbox Routine — the `` `sandbox` `` bullet, the
      product session fixture; the state/data BEFORE the test; the authorization per §4; when a tool performs the
      data setup — the key in backticks) →
    - `Data:` (the test's internal data: `test_id`, the values the test sets itself, the ids captured from the
      responses; the parameterization variants — each variant a named set of values; omit if empty) →
    - `Steps:` (numbered items: a sandbox Routine binds the client to the sandbox first, then seeds data and mocks
      the dependencies through the sandbox usages; a call with a valid body — the `Request(...)` model imported from
      the fixture's `api.py`, as plain text without a backtick reference; a call with an invalid body — a raw `dict`
      with the note "bypassing the pydantic model"; every check as its own item — the status code, the
      fields/structure per `schemas/<status>.json`, a read-back through an adjacent endpoint, an invariant; logic,
      no code) →
    - `Use …` (the Routine-specific keys only: the tools from [TOOLS_REPORT]; omit when none).

    Insert a blank line between sections.
9. **Step rules**:
    - concrete data — field values from the `Request` model with correct types; boundary and invalid values for
      negative routines; no placeholders;
    - thorough checks — a status code alone is not a check: describe the structure and the values of the key
      response fields;
    - descriptive, code-free — no pytest code, matcher names, or framework calls;
    - verified facts only — status codes, fields, and schemas from the endpoint contracts of [TESTCASES_INTAKE];
      invent nothing;
    - a sandbox Routine's requests go to the sandbox instance and ignore the topic's `--base-url`; a
      target-environment Routine's requests go to the recorded target environment.

### Step 3. WAIT — approval per routine

Each routine follows a "show → decision" cycle, one routine per message. The order inside the message is strict:

1. **Text first**: print the routine in full as plain message text — name, signature, `location`, and the
   complete annotation (all sections). The printed routine is what the user approves; an AskUserQuestion without
   a routine printed before it = blind approval = a pipeline violation.
2. **Then the question**: AskUserQuestion (2–4 options) in the same message, after the routine text. The question
   names the routine ("Routine `test_<name>` — approve?"); do not duplicate the routine's content into the
   question or the options.
3. Never call AskUserQuestion before the routine text, and never hide the routine in thinking, the question
   description, or the options — it must be visible to the user in the message body.

Options:

- "Approve";
- "Edit" — what to change (apply it, print the full routine as text again, and ask again);
- "Reject" — the routine is not needed (return to the coverage registry: cover the REQ with another routine or
  exclude it with a user decision).

### Step 4. Produce the [ROUTINES_REPORT]

STOP if:

- no concrete routine can be designed at all (no endpoint contracts);
- the REQ registry cannot be covered and the user does not confirm exclusions;
- the user does not approve a routine after iterations of edits.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [ROUTINES_REPORT]

## Routines

### test_<name> (location: test_<name>.py)

    "test_<name>(<fixture>: Endpoint)":
      location: test_<name>.py
      annotations: |
        [full annotation — Purpose, Precondition, Data, Steps, Use]

**User Decision:** approved / edits: <what>

### test_<next_name> (location: test_<next_name>.py)

[…]

## Coverage

| REQ   | Routine(s) |
|-------|------------|
| REQ-1 | test_…     |

[Every §3 REQ is covered (or explicitly excluded with a user decision). The registry is session-time: REQ
identifiers are not stored in the CODEMANIFEST; the assembly step verifies the registry against §3.]

## Endpoint Coverage

| Endpoint-id | Type (Flow/Positive/Negative) | Routine(s) |
|-------------|-------------------------------|------------|
| …           | Positive                      | test_…     |

[Every §2 endpoint is called by at least one Routine.]

## Environment assignment

[The applied rule and its result. When the requirements §4 Sandbox is `configured`: the recorded run target (all
cases sandbox / target env / mixed) +, for a mixed run target, the Routines the user marked for the sandbox.
Otherwise — "not offered: sandbox not configured".]

## Open Questions

[What requires clarification. Write `none` if nothing.]
```
