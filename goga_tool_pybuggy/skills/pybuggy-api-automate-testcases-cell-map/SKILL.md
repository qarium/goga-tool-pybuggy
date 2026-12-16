---
name: goga-tool-pybuggy-api-automate-testcases-cell-map
description: Cell map for approved Routines — proposes cell boundaries (a design decision — one cell per endpoint, a merged cell for the endpoints of a chain, or several cells per endpoint) and the Routine distribution; WAIT for user approval
---

# Pybuggy API Topic Testcases — Cell Map

## Identity

You distribute the approved Routines across cells. This is a design decision: the cell path becomes
`tests/<spec>/<id>/` — the directory `goga tool pybuggy endpoint generate` created per endpoint is the
starting structure, not a rule.

## Core Principle

A cell is the unit of materialization and ownership: `tests/<spec>/<id>/` + CODEMANIFEST.

- The starting hypothesis is one cell per endpoint (`tests/<spec>/<endpoint-id>/`).
- Merging the endpoints of one chain into a flow cell, or splitting an endpoint's Routines into several
  cells, are deliberate alternatives — justified by the cohesion of the Routines and navigation
  convenience, not by a formal rule.
- Fixtures stay per endpoint (`api/<spec>/<endpoint-id>/api.py`) — a cell wires in the ones its Routines
  call.

---

## Algorithm

### Step 1. Load context

1. [ROUTINES_REPORT] — the approved Routines: their fixtures, the initiator (the first fixture parameter),
   the environment of each.
2. [TESTCASES_INTAKE] — §2 endpoints, §9 existing coverage.
3. The existing cells `tests/<spec>/**/CODEMANIFEST` on disk — new Routines of the same endpoints adjoin
   them (merge semantics at the assembly step).

### Step 2. Propose the layout

1. Group the Routines by the initiating endpoint — the first fixture parameter (the primary SUT) ↔ an
   endpoint of §2.
2. Starting hypothesis: one cell per endpoint — the path `tests/<spec>/<endpoint-id>/`.
3. Alternatives: Routines spanning the endpoints of one chain → a flow cell named by the initiator or the
   group (`tests/<spec>/orders-flow/`); an endpoint with many heterogeneous Routines → splitting into
   several cells.
4. Keep the `sandbox`-environment Routines together — their cells carry the sandbox usages while the other
   cells stay without them; a cell without sandbox Routines gets no sandbox usages.
5. For each cell: the path, the endpoints (fixtures) it covers, the Routines, a one-line rationale. `<id>`
   derives from the endpoint-id or the group name.

### Step 3. WAIT — user approval

AskUserQuestion (one question per message, 2–4 options):

- **question**: "Layout: <cells with paths and the list of Routines>. Approve?"
- **options**: "Approve" / "Merge <…>" (if applicable) / "Split <…>" / "Other" (clarify in free text).

### Step 4. Produce the [CELL_MAP_REPORT]

STOP if:

- 0 cells resulted;
- a Routine remains unassigned;
- the user does not approve the layout after an iteration.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [CELL_MAP_REPORT]

## Cells

| Cell (tests/<spec>/<id>/) | Endpoints (fixtures) | Routines | Sandbox Routines | Rationale |
|---------------------------|----------------------|----------|------------------|-----------|
| tests/orders/create_order/ | create_order (post_create_order) | test_…, … | none | one cell per endpoint |

## Routine → Cell

| Routine | Cell |
|---------|------|
| test_…  | tests/<spec>/<id>/ |

## User Decision

[Approved / changed — what exactly the user confirmed]

## Notes

[Existing `tests/<spec>/**` cells affected by the assembly merge semantics. Write `none` if there are none.]
```
