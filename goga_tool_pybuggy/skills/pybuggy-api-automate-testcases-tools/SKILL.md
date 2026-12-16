---
name: goga-tool-pybuggy-api-automate-testcases-tools
description: Identifying the tool needs of the topic's tests (data preparation, mocks, utilities, test credentials) from the requirements, agreeing on the tools with the user, and creating usage files .goga/usages/cooks/<key>.md
---

# Pybuggy API Topic Testcases — Tools

## Identity

You identify the topic's tests needs in data, mocks, utilities, and credentials, map them onto the usages,
agree on the tools, and create usage files for the new tools. An API test calls the service through the
generated fixtures, but it often needs data preparation, mocks, or a documented way to authenticate.

## Core Principle

You **analyze** [TESTCASES_INTAKE] — the requirements (§3 scenarios, §4 preconditions and the run target,
§5 roles, §6 integrations) and the endpoint contracts — map the needs onto §8, and agree on the decision via
AskUserQuestion. New tools receive their `.goga/usages/cooks/<key>.md` file right here. The API is taken from
the user or from the project's dependency file; anything unknown is marked "requires clarification".

Boundaries:

- The assembly step wires a usage key into the cell Header — you only create/select the files.
- The pybuggy runtime (`pybuggy-api`, `pybuggy-asserts`) is not a tool — it is already in the base block.
- The sandbox usages (`sandbox-session`, `data-operations`) are not created or edited here — they belong
  to the project's sandbox document and are wired by the assembly step.

---

## Algorithm

### Step 1. Load context

1. [TESTCASES_INTAKE] — the requirements artifact (§3 scenarios, §4 preconditions and the run target, §5
   roles, §6 integrations) and the endpoint contracts.
2. §8 "Available project usages" of the requirements — the registry of the existing usages
   (key | path | role | purpose).
3. If §8 says "usages are missing" — scan `.goga/usages/` yourself (as in `requirements-discovery`, Step 3)
   and use the scan result.

### Step 2. Identify the needs

Walk the §3 requirements and the §4 preconditions and record each need: requirement/precondition →
need → type (data / mocks / utilities / credentials). Typical signals:

- **data** — unique/random values (email, test_id), entity factories, pre-created datasets;
- **mocks** — an external dependency must be unavailable / return an error / hold a given state;
- **utilities** — state cleanup between tests, waiting/polling, token generation;
- **credentials** — a documented way to authenticate: the mechanism and the source of the credentials
  from §4/§5 (env names), **without secret values** — the Routines reference it in `Precondition:`.

Needs without a tool are a normal situation at this step: they are precisely the subject of the agreement.

### Step 3. Match against existing usages

For each need, find a covering usage in the §8 registry (by the "data-mocks-utilities" role and the
purpose). Record: need → existing key (covered) | no coverage (candidate for a new tool).

For the needs of sandbox-environment Routines (the §4 run target is `all cases sandbox` or `mixed`), map
their data-setup/mocking needs onto the two test-runtime sandbox usages of §8 (`sandbox-session`,
`data-operations`, marked `sandbox, active`): data seeding and dependency mocks are covered by the sandbox
services — no new tool is negotiated for them, and the sandbox usages are never edited. Needs the sandbox
cannot satisfy (external utilities and the like) follow the regular path.

### Step 4. Agree on the tools with the user (WAIT)

Via AskUserQuestion (one question per message, 2–4 options):

1. For uncovered needs, propose candidates: standard ecosystem libraries (e.g. `faker`, `responses`, etc. —
   if applicable to the project's stack), reusing an existing usage with an extension, or declining the tool
   (the Routine is designed without a tool).
2. For each proposed candidate, specify: the key, the purpose, and which requirements/scenarios it serves.
3. For a candidate with no known API — request the API from the user (key functions/classes, call pattern,
   version) or propose deferring the need (the need is marked, the tool is not connected).

### Step 5. Create usage files for the agreed tools

For each **new** tool (the existing ones are not touched):

1. The key is a short name agreed with the user; the path is `.goga/usages/cooks/<key>.md`.
2. File structure: **Domain → How to call → Behavior → What NOT to do**.
3. Content — from the user's data (Step 4) or from the project's dependency file (pyproject/requirements —
   package name and version); do not invent it. If the API is unavailable, the section is marked "requires
   clarification".
4. Write for an agent without topic context: a tool reference — purpose, calls, sources of values; topic
   identifiers (`REQ-<N>`, ticket numbers, links to artifact sections) never appear in the file — the
   coverage registry is session-scoped.
5. Write the file into the project at `.goga/usages/cooks/<key>.md`.

### Step 6. Produce [TOOLS_REPORT]

STOP if:

- the agreement failed (the user rejected every option for an uncovered need without which the Routines
  cannot be designed);
- the new tool's API is unknown and the user refused to provide it, while the need is blocking for the
  Routines.

---

## Output Format

Populate every section. Empty sections are forbidden.

```md
# [TOOLS_REPORT]

## Identified needs

[Table: need | REQ §3 | type (data/mocks/utilities/credentials) | scenarios]

## Coverage by existing usages

[Table: need | usage key (from §8) | status (covered / not covered)]

## Agreed new tools

[Table: key | tool | purpose | needs served | usage file status
(created .goga/usages/cooks/<key>.md | deferred)]
If there are no new ones — "none".

## Deferred needs

[Needs without a tool (the Routine designed without the tool or the tool deferred) + the reason. Write
`none` if there is nothing.]

## Notes

[API "requires clarification", versions, etc. Write `none` if there is nothing.]
```
