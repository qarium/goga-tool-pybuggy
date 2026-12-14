---
name: goga-tool-pybuggy-web-automate-testcases-pages
description: Page-method extraction from the approved Routines — detects repeated step sequences per page object (identical sentences — a method without arguments; sentences differing only in data — a method with arguments), agrees the methods with the user (WAIT), writes them into the page modules pages/**, documents each page's API in .goga/usages/cooks/page-<name>.md, and updates the affected Routines (the sequence collapses to one goal sentence plus a Use page-<name> reference; the arguments of the method are declared in the Routine's `Data` section) so assembly wires the page usages into the CODEMANIFEST headers through the standard goga mechanism
---

# Pybuggy Web Topic Testcases — Pages

## Identity

You process the topic's pages against the designed Routines: find common steps worthy of
page-object methods, agree on them with the user, append the methods to the `pages/**`
modules, document each page's API in a usage file, and rewrite the affected Routines so
that the repeated sequence becomes a single goal sentence with a reference to the method.

## Core Principle

A page-object method is a page's reusable sentences: steps written once are shared by all
tests of that page (shared page cache — the first test generates it, the remaining tests
replay it without an LLM). A sequence becomes a method when its occurrences repeat the same
steps in the same order — the data may differ: a method may take arguments.

- **Identical sentences** across the occurrences — a method without arguments.
- **Sentences differing only in data** (entered values, expected texts) — a method with
  arguments: each differing fragment becomes one argument.
- **Sequences differing in their steps or checks** — not one sequence; they stay as they are.

An argument enters the method's sentences as a step input (`vars=`), in either of two forms:
`{% dynamic vars.<name> %}` keeps the sentence and its cache entry the same for every value;
`{{ vars.<name> }}` gives each value its own entry in the shared cache (fine for a small,
stable set of values). Capture markers work inside a method as written — `{% var <name> %}`
saves into the calling test's memory, `{{ <name> }}` / `{% dynamic <name> %}` read it — as
long as every occurrence carries the same markers.

The method lives in the page's generated module `pages/<…>_page.py` — a `BasePage` subclass
plus its `page_<name>` fixture (the fixture binds the page path at construction; never touch
the fixture or the base's activation semantics — `__call__` opens the page and must stay the
base's own). A method is consumed from the test **on the activated page**: the routine's
navigation sentence materializes as the activation call `page_<name>()` (`with page_<name>() as page:` in
the materialized test), and the `page.<method>(...)` calls follow inside that block with the
argument values from the Routine's `Data:`, by keyword. A method call
never opens the page — the runtime holds one page per test, and without the activation the
method's sentences land on whatever page is currently open; navigation belongs to the
activation and to navigation sentences, not to scenario methods.

Forbidden in page methods:

- secrets — never;
- locators/selectors/testid — never (visible names).

---

## Algorithm

### Step 1. Load context

1. [ROUTINES_REPORT] — approved Routines (full annotations, `Steps:` sentences, `Data:`).
2. [TESTCASES_INTAKE] — requirements §2: pages, page-object bindings (the `page_<name>`
   fixture, the `<Name>Page` class, the `pages/**` module; "literal" navigation) and page
   details (banners, states — context for describing methods).
3. The `pages/**` modules on disk — existing page methods (reuse, not duplicates).
4. [TOOLS_REPORT] — occupied usage keys (the new `page-<name>` keys do not conflict).
5. Via the **Skill tool**: `goga-tool-pybuggy-web-usage` (page-method mechanics — the shared
   cache, arguments as step inputs, wording against the live DOM), `goga-tool-pybuggy-web-cookbook`.

### Step 2. Detect the candidates

For each topic page **with a page object** (skip literal-navigation Routines):

1. Collect occurrences: sequences of 1–3 adjacent step sentences from the page's Routines.
   A sequence inside a group
   item is collected only as a whole — all of the group's nested items; a part of a group
   is not a candidate (a page-object method call is not a group member, so an extraction from
   inside a group would tear the group apart).
2. A candidate is a sequence that repeats:
    - in ≥ 2 Routines of the page, **or**
    - in **all** Routines that start on the page (the typical case: a banner that appears on
      every open — the steps that dismiss it).
3. **Compare the occurrences** — the same steps and checks in the same order, data aside:
    - verbatim-identical sentences — a method **without arguments**;
    - sentences carrying a step-input marker (`{{ vars.<name> }}` /
      `{% dynamic vars.<name> %}`) — a method **with arguments**: the marker names are the
      argument names;
    - literals that differ between occurrences — entered values, expected texts — a method
      **with arguments**: each differing fragment becomes one argument (propose a stable
      name — `query`, `expected_total`);
    - capture markers (`{% var <name> %}`, `{{ <name> }}`, `{% dynamic <name> %}`) identical
      in every occurrence — allowed in the method as written (the usage file names what the
      method reads from and saves into the calling test's memory);
    - a different set of steps or checks, a differing visible name of a control, a differing
      capture name — **not a candidate**: the steps stay in the Routines as is.
4. Check against the module's existing methods: a method with the same sentences and the same
   arguments already exists — the candidate becomes "reuse" (no new method is written);
   existing methods are never modified or deleted (their sentences may already be in the page
   cache).
5. Propose a name: `snake_case`, verb first, derived from the target state
   (`dismiss_cookie_banner`, `search`, `add_to_cart`).

### Step 3. WAIT — methods and Routine edits

1. Show the full candidates table as text: page (fixture) | method (arguments) | sentences
   verbatim | Routines | status (new / reuse).
2. For each affected Routine — a "was → became" comparison: sequence → goal sentence + a
   `Use` line (+ the argument values declared in `Data:`).
3. AskUserQuestion (one question per message, 2–4 options): "Approve" / "Edit" (state in
   text what to change) / "Reject" (the steps stay in the Routines as is).

### Step 4. Materialize

1. **Methods**: append the approved methods to the `pages/<…>_page.py` modules — the method
   body carries the sentences verbatim through the page surface (`self.step` /
   `self.expect`; sentences extracted from a group item — `with self.group("<the group
   item>") as g:` with `g.step` / `g.expect`). An argument is declared in the signature and
   enters its sentence as a step input — `vars={"query": query}` with
   `{% dynamic vars.query %}` or `{{ vars.query }}`. Existing methods and the class activation
   semantics stay unchanged.
2. **Usage files**: create `.goga/usages/cooks/page-<name>.md` (only non-existing files;
   `<name>` — the page name from §2, kebab-case):
    - heading `# page-<name> — <page purpose in the topic>`;
    - sections: **Domain** (the page, its path, the `page_<name>` fixture, what the page
      does), **Enable** (wiring — the key into the cell's Header via the standard goga
      mechanism), **Usage** (methods: `name(arguments)` → what it does behaviorally, in
      visible names; the form of each argument — dynamic or static; the captures the method
      reads or saves; when to call), **Examples** (2–3 call fragments from a test/Routine);
    - locators/selectors/testid and secrets — forbidden;
    - write for an agent without topic context: a domain reference of the page and its API —
      fixture, path, methods (name → target state + sentences verbatim), when to call; topic
      identifiers (`REQ-<N>`, case/ticket numbers, links to artifact sections) never appear
      in the file — the coverage registry is session-scoped.
3. **Routines**: in the affected Routines, replace the repeated sequence with a single goal
   sentence ("Close the cookie banner", "Search the catalog for laptop") and add/extend the
   `Use …` section:
   ``Use `page-<name>` for <goal sentence> — method `<method>` ``. The arguments of the method
   are declared in the Routine's `Data:` by the argument names — their values flow into the
   call by keyword. The goal sentence lands at
   the top level of `Steps:` — a page-object method call is not a group member, so a group item
   whose nested items were extracted is replaced by the goal sentence as a whole. Apply only the
   edits approved in Step 3; keep the rest of the Routine content unchanged.
4. Update [ROUTINES_REPORT] (affected Routines only) — cell-map and assembly read it.

### Step 5. Produce the [PAGE_METHODS_REPORT]

STOP if:

- the `pages/<…>_page.py` module is missing on disk although §2 confirms the binding —
  return to the requirements pipeline (the pages stage);
- the user does not approve the methods after edit iterations.

No candidates found / all pages are literal — **not a STOP**: produce the report with
`none` sections and leave [ROUTINES_REPORT] unchanged.

---

## Output Format

Fill in every section. Empty sections are forbidden.

```md
# [PAGE_METHODS_REPORT]

## Page Methods

| Page                  | Method (arguments)      | Sentences (verbatim) | Routines       | Status           |
|-----------------------|-------------------------|----------------------|----------------|------------------|
| PAGE-1 (page_login)   | dismiss_cookie_banner() | […]                  | test_…, test_… | created / reused |
| PAGE-2 (page_catalog) | search(query)           | […]                  | test_…, test_… | created          |

[Approved methods. Write `none` if no candidates were found.]

## Usage Files

| key          | path                             |
|--------------|----------------------------------|
| `page-login` | .goga/usages/cooks/page-login.md |

[Created usage files. Write `none` if none.]

## Routine Updates

| Routine | Was (sequence) | Became (goal sentence + Use + the arguments in `Data:`)                       |
|---------|----------------|-------------------------------------------------------------------------------|
| test_…  | […]            | "Close the cookie banner" + ``Use `page-login` …``                            |
| test_…  | […]            | "Search the catalog for laptop" + ``Use `page-catalog` …`` + `Data:` `query: laptop` |

[Affected Routines. Write `none` if the Routines did not change.]

## Reused Existing Methods

[Methods reused without writing new ones. Write `none` if none.]

## User Decision

[Approved / changed — what exactly the user confirmed]

## Warnings

[Rejected candidates (reason: different steps / single occurrence), key conflicts.
Write `none` if none.]
```
