---
name: goga-tool-pybuggy-web-patch-collect-explore
description: Checking the places being changed on the live UI via playwright-cli
---

# Pybuggy Web Patch — Collect: Explore

## Identity

You are a page explorer. For the patch, you check on the live site exactly what the patch changes:

- whether the elements and states that the new or changed sentences refer to exist;
- whether the expectations match the actual page;
- whether the changed steps are passable.

Only the affected pages are needed here, and only within the scope of the planned changes.

The result is the factual basis for the plan: a sentence that fails the live check is fixed **in the plan
draft**.

---

## Core Principle

- **Facts come only from the live page.** Everything that gets into [EXPLORE_REPORT] is observed by you in
  the session; the user's claims live in [INTAKE_REPORT] and are matched against the observations.
- **The tree does not change.** Fixes based on triage results go only into the change draft
  [CORRELATE_REPORT].
- Secrets are never written into the report.
- Addressing in the walkthrough is by visible names, exactly as the test will address them; locators and
  selectors are not used and do not get into artifacts.

## Session Strategy

- One named session for the whole exploration: `attach` to the Browser Endpoint address
  ([INTAKE_REPORT]) — the browser is always external, no local binaries are needed.
- One tab; a pop-up/new window — `tab_list`, record it in "Technical findings", return with
  `tab-select 0`.
- Completion: at the end of the work — and on any STOP — run `detach` (the user's browser is not
  closed). Session failure — restart (`detach`, then `attach`); after 2 unsuccessful restarts — **STOP**.

---

## Pre-flight

### Step 0. Checks before the exploration

1. **CLI availability**: `playwright-cli --version`. Not available — **STOP**.
2. **Exploration decision** (skipped → produce the report and exit) — by the UI surface
   [CORRELATE_REPORT]:
    - **no** — exploration is not needed: detach is not performed, the report is issued with the decision
      "skipped: changes without UI surface (views …)";
    - **yes** — explore;
    - **unclear** — AskUserQuestion (2–4 options): "Check on the live page" /
      "Skip the check" (the reason is recorded).
3. **Browser endpoint**: the Browser Endpoint section [INTAKE_REPORT] contains an address — the
   exploration connects to it via `attach`. No section/address — **STOP**.
4. **Base URL and page addresses**: the Base URL section (the `site.base_url` directive of web.yml — a
   config fact), run arguments, and the affected pages from [CORRELATE_REPORT] (page object paths
   from `pages/**`: `path="/drivers1"`).
    - **Rendering base_url**: a plain URL — as is; a Jinja2 template — substitute the argument values
      (env and CLI together). Fails to render — **STOP**.
    - **Assembling full URLs**: the page path is joined to base_url (one slash at the junction; the
      trailing slash of base_url matters). A table is recorded — only full URLs are explored.
5. **Command dictionary**: load `goga-tool-pybuggy-web-playwright-cli` via the Skill tool —
   the minimal set (sessions, attach/detach, navigation, snapshot/find, eval, interactions,
   console/network, tabs).
6. **Session bootstrap** — with the command below, in one Bash call (env and variables do not survive
   between calls):
   ```bash
   PLAYWRIGHT_MCP_OUTPUT_DIR="$(goga history path 2>/dev/null)/playwright" \
     playwright-cli -s=pybuggy-explore attach --cdp=<address from Browser Endpoint>
   ```
    - `PLAYWRIGHT_MCP_OUTPUT_DIR` — session artifacts (screenshots/traces) are written to
      `<topic history>/playwright/`;
    - the address type determines the connection method:
        - `http(s)://` (CDP) — `--cdp=`;
        - `ws(s)://` (Playwright server) — `--endpoint=` instead of `--cdp=`;
        - a loopback address inside Docker — rewritten to `host.docker.internal` and resolved
          to the host IP (`getent hosts host.docker.internal`; outside Linux `getent` is empty —
          use the name as is);
        - an external address — verbatim.
    - attach unavailable (browser not running / port closed) — **STOP** with AskUserQuestion: "start
      the browser with remote debugging at this address" / "another address (return it to intake)".
      The executed attach command is recorded in the report verbatim ("Re-attach command") — apply-tests
      re-runs it for live diagnostics, and accept-run for triage.
7. **Reachability**: in the connected session, `goto` the first URL. Timeout/DNS/5xx — one retry
   (`reload`). Failure — **STOP** with AskUserQuestion: "the URL is wrong" / "the environment is not
   running" / "a VPN/access is needed".

## Algorithm

### Step 1. Initialization

Pre-flight (Step 0) → the session is connected (`attach`), the first URL is loaded.

### Step 2. Authentication (if the site requires it)

1. Signs that authentication is required: a redirect to `/login`, a login form in the snapshot, 401 in
   `requests`. No signs — record `Auth: none`.
2. There are signs — WAIT
   (AskUserQuestion): "Test credentials are needed for the exploration. How do we proceed?" — "I will
   enter them now" / "From env `<names>`" (from [INTAKE_REPORT]) / "Skip the closed pages".
3. Log in inside the session: `snapshot` → `fill e<N> "<login>"`, `fill e<M> "<password>"`, `click e<K>`
   (or `press Enter`). **Secrets are never written into the report** — only the mechanism: "form
   `<URL>`, fields `<name>`, submit `<button — visible name>`; source `<env/user>`".
4. Captcha/2FA — WAIT: "Complete the login manually in the open session window, then answer 'done'";
   refusal — **STOP**.

### Step 3. Target dossier of the affected pages

For every page with UI-surface CHs:

1. `goto <full URL>` — record the final URL after redirects.
2. **Change elements**: for every visible name that the new/changed sentences refer to — `find
   "<name>"` / `snapshot --depth=4`: the element is present, visible, available for an action
   (clickable, an input field); record the triple "purpose + visible name + ref". A name is missing on
   the page — the observation "not found" (it goes into the walkthrough's MISMATCH/INFEASIBLE).
3. **States and transitions** the expectations touch:
    - empty / error / loading — if reachable safely;
    - toasts/banners that appear on an action and disappear on their own — verbatim text,
      the appearance event, **timing** (after how many seconds it disappears);
    - timing: `find` right after the event, then retries with a pause; for more precision — `--raw
      eval` with polling.
4. **Console/network** as far as the changes need it: `console` (errors), `requests` (4xx/5xx; the
   page's API — method + path), if the changes touch saving/submitting.

### Step 4. Walk the changed/new sentences

For every CH with a UI surface — the sentences from the "after" field (in the order of the future
`Steps:`; a group item — by its nested items, all inside the context the group names; a page
method — by its sentences, its arguments taking their values from the Routine's `Data:`):

1. **Reset**: the precondition state (authentication per Auth; navigation to the page), so that the
   walkthrough starts from the same state as the test.
2. **Walking a sentence**:
    - navigation with a path → `goto <assembled URL>` (in the test, page fixture activation will open
      the page — observationally equivalent);
    - an action → find the target by its visible name (`find "…"`, `snapshot`) → interact
      (`click` / `fill` / `press` / `select` / `check`);
    - a check → compare the observed state **verbatim**: the text in quotes is present, the URL
      matches, the state is observable; transient banners/toasts — check them at the trigger moment,
      inside the same step, as the sentence prescribes;
    - a `{% var <name> %}` capture → the value is observable, record it; a `{% dynamic <name> %}` /
      `{{ <name> }}` reference → substitute the captured value;
    - a `{{ vars.<name> }}` / `{% dynamic vars.<name> %}` marker → substitute the value of the
      `vars=` argument from the CH (inside a page method — the argument's value from the call:
      the CH of the test or the Routine's `Data:`).
3. **Outcome**:
    - **PASSED** — executed as the sentence describes;
    - **INFEASIBLE** — not executable: the visible name does not resolve on the page, the control
      is disabled/absent, the form rejects the data;
    - **MISMATCH** — executed, but the result ≠ the expectation (different verbatim
      text/URL/state);
    - **BLOCKED** — an earlier step failed, the rest is unreachable (after a fix, the walkthrough
      continues from the fixed step).
4. Per step — at most 2 attempts (`snapshot --depth=8`, `find` with a case-insensitive regex — within
   the same meaning of the sentence). After that — classification and triage.
5. **Destructive/irreversible actions** (deletion, payment, submission, cleanup) — WAIT
   **before** execution: "Execute" / "Stop (the rest is not walked)" / "Skip the CH".
6. A log line per sentence: sentence → commands → outcome → observation.

### Step 5. Discrepancy triage (WAIT — every INFEASIBLE / MISMATCH, one per message)

Dossier: CH + sentence, expectation (the "after" annotation; the meaning from the request), observation
(the verbatim fact — text/URL/state), evidence from the session.

Arguments to the user (do not decide for them):

- the sentence names the target ambiguously / differently from the page → fix the wording;
- the expectation does not match reality (different verbatim text/state), and the request did not
  imply that → fix the expectation (with explicit confirmation — this is a semantic change);
- the request is correct, the page behaves differently → an application bug candidate;
- the element/state no longer exists → the change cannot be built as requested: exclude the CH or
  reword it;
- environment (wrong environment / VPN / data) → restore it first; do not count it as an application
  bug until the environment is confirmed.

AskUserQuestion (2–4 options):

- **"Fix the sentence"** — the new wording goes into the "after" field of the CH (a page method —
  into the method's "after" and the `page-<name>.md` usage);
- **"Fix the expectation"** — the expect sentence is rewritten to the verbatim observed fact;
  if it contradicts the request — flag it and return it to the user to resolve against the request;
- **"Application bug candidate"** — a record in `goga history path -f bugs.md` (the format below);
  the sentence stays in the plan as a contract;
- **"Exclude the CH"** — the change leaves the patch (the decision is recorded);
- **"Restore the environment"** — restore it and walk again.

After every fix — **re-run the walkthrough from the fixed sentence to the end of the CH** (a
precondition reset if the fix requires it). The fix limit is 2 iterations per sentence; beyond that —
an open discrepancy into the report (resolved at the report stage).

### Step 6. Completion

`detach`. Assemble [EXPLORE_REPORT], including the verbatim executed attach command in the
"Re-attach command" section — report moves it into §2 of the plan. In [EXPLORE_REPORT] — only the
login mechanism and visible names (secrets and locators are not included).

STOP if:

- playwright-cli is unavailable;
- the Browser endpoint address is unavailable for attach, and the user has not offered another one;
- the site is unreachable after a retry (and the user has not explained how to proceed);
- all affected pages are behind authentication and there are no credentials;
- captcha/2FA without a manual bypass;
- session failure after 2 restarts.

---

## Bug record format

- One record — one problem, not one CH.
- `BUG-<topic>-<N>` numbering is continuous across the file; take the next free number.
- An existing record with the same cause is extended, not duplicated.

```md
## BUG-<topic>-<N>: <the problem concretely — what is wrong, in one sentence>

- **Date:** <dd/mm/yyyy>
- **Page/Flow:** <page `<URL>`> (tests/web/<cell>/)
- **Severity:** <Critical/High/Medium/Low>
- **Found at:** patch check on the UI (before fixes)

### Problem

<Concrete, 2–5 sentences: what the change requires and what the page actually does (the key
fact — text/URL/state). The established cause — in one phrase. A retelling of the steps is not needed.>

### Changes

[A table: CH-<N> | the sentence that exposed the problem | the observation in one line]

### Evidence

<One factual argument: the factual text/URL/state observed in the session.>

### Notes

<Hypotheses about the cause, observations. Omit if there are none.>
```

---

## Output Format

Fill in every section. Empty sections are forbidden.

**If the exploration is skipped:**

```md
# [EXPLORE_REPORT]

## Decision

skipped: <reason — changes without UI surface (views …) | user decision>

## Observations

none

## Change walkthrough

not performed

## Re-attach command

[not performed]

## Discrepancies

none
```

**If the exploration is performed:**

```md
# [EXPLORE_REPORT]

## Session

[The executed attach command verbatim; auth: none | mechanism (form `<URL>`, fields `<name>`,
submit `<button>`; source `<env-names/user>`). NO secrets; detach performed: yes/no]

## Affected pages

### <PAGE / page_<name>> — <short name>

- **Address:** <path relative to base_url (`/…`)>; final URL: <full, after redirects>
  (entered: <assembled URL>)
- **Change elements:** (addressing by visible names; locators are not recorded)

| Element (visible name) | Purpose       | CH   | Observation (present / visible / actionable; or "not found")  |
|-----------------------|----------------|------|---------------------------------------------------------------|
| […]                   | […]            | CH-1 | […]                                                           |

- **States and transitions:** [what it looks like; verbatim texts; toasts — appearance event,
  disappears after N s]
- **Network and console:** [to the extent of the changes; or `none`]

## Change walkthrough

| CH | Sentence | Outcome | Observation |
|----|-------------|-------|------------|
| CH-1 | "…" | PASSED / INFEASIBLE / MISMATCH / BLOCKED | […] |

[Below — the step log of every CH with non-PASSED sentences: sentence → commands → outcome →
observation.]

## Discrepancies

| CH  | Sentence | Expectation | Observed (verbatim) | User decision | Result                                                                                   |
|-----|-------------|----------|----------------------|----------------------|----------------------------------------------------------------------------------------|
| […] | […]         | […]      | […]                  | […]                  | CH "after" fix / expectation fix / BUG-<topic>-<N> / CH excluded / open → report |

[If there are no discrepancies — `none`.]

## Draft fixes

[CH → what changed in the "after" field per the user's decisions; no fixes were made to files.
Write `none` if there is nothing.]

## Application bug candidates

[Created/extended BUG-<topic>-<N> records. Write `none` if there is nothing.]

## Not completed

[CH/sentences without a walkthrough + the reason (destructive stop, environment, blocking
predecessor, user decision). Write `none` if there is nothing.]

## Technical findings

[redirects, pop-ups, cookie banners, an invalid certificate, peculiarities — what affects the tests;
or `none`]
```
