# Steps

The step sentence is the unit of generation: each sentence becomes Playwright code through
an LLM **once**, is cached next to the test, and replays from the cache on every later run.
The basic forms — `web.step` / `web.expect` / `web.group` — are covered in
[Web — Overview](index.md#writing-a-web-test); this page covers the step parameters,
captured variables, dynamic references, groups, the raw-Playwright escape hatch, and the failure
verdicts.

## Step parameters

`step` and `expect` (and the page-object proxies `page.step` / `page.expect`) take three
keyword-only parameters:

- `tries=N` — the total number of executions of the step's code, the first execution
  included. `None` (default) — the **settle mode**: on a pollable failure the same code
  re-executes after `agent.polling.delay` while time remains inside
  `agent.polling.timeout`
  ([web.yml](configuration.md#keys)). The settle window starts at the **first execution**,
  never at the first failure; the step's internal auto-waits count inside it, and the first
  execution may consume the whole window (no repetitions follow). Non-pollable failures
  (locator ambiguity, Python-level errors of the step code) never re-execute — they
  propagate.
- `delay=S` — a quiet pause before the step, seconds (non-negative, fractional allowed).
- `vars={...}` — call-local inputs of this one step: a mapping of names to values of any type.
  A separate namespace from captures: `{{ name }}` reads a captured memory value,
  `{{ vars.name }}` reads a call input — call inputs never establish memory.

A sentence is always a plain string literal: `{{ … }}`, `{{ vars.… }}`, `{% var %}`,
`{% dynamic %}` and `{% static %}` are prettyplay markers reaching the engine verbatim, and a
Python value enters a step only through `vars=`. There are two forms, and both are valid:

- static — `{{ vars.… }}`: the value is rendered into the sentence and is part of its cache
  address;
- dynamic — `{% dynamic vars.… %}`: the value stays out of the sentence and reaches the step
  code at execution (see
  [Dynamic references](#dynamic-references-values-that-resolve-at-execution)).

```python
page.expect(
    "The driver row {% dynamic driver_id %} shows {{ vars.expected_telephone }}",
    vars={"expected_telephone": expected_telephone},
)
```

Here `driver_id` is a value captured earlier in the test (see
[Capture vars](#capture-vars-from-a-page)) in the dynamic form, `expected_telephone` a Python
value of the test in the static form; either could take the other form.

Pass to a sentence only the inputs it references: an input that no `{% dynamic %}` names is a
static binding — on the generating run its value reaches the LLM request and the log line of
the step.

## Capture vars from a page

```python
def test_open_third_video(page_feed):
    with page_feed() as page:  # page_feed — the /feed page object of the tested site
        page.step("Save the title of the third video in {% var video_title %}")
        page.step("Open the video '{{ video_title }}'")  # static: the title is part of the sentence

        page.expect("The opened video page shows the text {% dynamic video_title %}")  # dynamic: it is not
```

- `{% var <name> %}` inside a step sentence captures a value from the page into a variable —
  place the marker inline at the point of the sentence where the value belongs.
- A captured value is referenced in any later sentence — a step or an expectation — in one of
  two forms, and both are valid:
    - static — `{{ <name> }}`: the value is rendered into the sentence and is part of its cache
      address, so each value is a separate step with its own generated code; the log line and
      the Allure step title show the value;
    - dynamic — `{% dynamic <name> %}`: the value stays out of the sentence and resolves at
      every execution of the step's code, so the sentence keeps one cache entry for any value —
      a replay, `--strict-mode` included, works with whatever the page holds at the moment.
- Choose by the value: one that is the same across runs, or from a small known set, reads
  naturally in the static form; one that changes between runs (a generated order number, a
  title other users keep changing) fits the dynamic form — in the static form every new value
  is a new step, and a strict replay fails on it.
- A step input travels the same two ways: `{{ vars.<name> }}` (static) and
  `{% dynamic vars.<name> %}` (dynamic) read a call-local input of this step (the `vars=`
  parameter) — a separate namespace from captures: `<name>` reads memory, `vars.<name>` reads
  the call inputs, and call inputs never establish memory.
- Capture only a value the test cannot know at write time — dynamic page data (the title of
  the third video, a generated order number). A value known in advance — a URL, a typed
  text, an expected literal — stays inline in the sentence; capturing it is noise. A
  captured var lives inside its own test only (one session per test, nothing carries
  between tests).
- A marker is part of the sentence text — sentences are plain string literals, and a Python value
  rides the `vars=` parameter (see [Step parameters](#step-parameters)).
- Everything captured — and every step sentence — reaches the LLM provider prompt and the
  repository: **never put secrets in step sentences** (no passwords, tokens, keys, personal
  data).

## Dynamic references — values that resolve at execution

The dynamic form keeps a value out of the sentence: the `{% dynamic %}` tag marks the position,
and the value resolves at every execution of the step's code. Typical values are those that
change between runs or between executions of the same step — a name generated per run, a slot
other users keep booking, a one-time code.

```python
from uuid import uuid4


def next_free_slot() -> str:  # your code — runs once per execution of the step
    return booking_api.first_free_slot()


def test_booking(page_booking):
    name = f"guest-{uuid4().hex[:8]}"  # a new name on every run

    with page_booking() as page:
        page.step('Fill the "Guest name" field with {% dynamic vars.name %}', vars={"name": name})
        page.step('Fill the "Slot" field with {% dynamic vars.slot %}', vars={"slot": next_free_slot})
        page.step('Click the "Book" button')
        page.expect("The confirmation shows the guest {% dynamic vars.name %}", vars={"name": name})
```

Two sentences share one value (`name` — a plain value passed twice) and one takes a callable
(`next_free_slot`): a callable input runs afresh on every execution, a plain value is passed as is.

- Grammar: one name — `{% dynamic video_title %}` reads the captured var of this test;
  `vars.` plus one name — `{% dynamic vars.slot %}` reads the call input `slot`. Anything else (a
  dotted path, a string literal, a filter) fails at the call as an authoring error, the same
  family as a malformed capture tag.
- Availability is checked at the call, before any cache or LLM work: a reference to an input
  this step never passed, or to a capture not saved yet, fails with `PrettyplayError` naming the
  reference.
- `vars=` takes values of any type: a static `{{ vars.x }}` interpolates the string form, a
  dynamic value reaches the step code as is (a number stays a number). A callable input runs
  once per execution of the step — the generating run, a settle retry, a cached replay — so
  every execution observes the current value; a callable that raises fails the step with an
  error naming its input. A value several sentences must share is computed once and passed as a
  plain value; a callable referenced only through `{{ vars.x }}` interpolates its `str()` form —
  keep callables behind the dynamic tag.
- `{% static expr %}` is the plain interpolation written as a tag — an exact synonym of
  `{{ expr }}` for any Jinja expression: the value enters the sentence and the cache address.
- Where the value goes: the LLM instruction carries a `<dynamic:key>` placeholder and the
  request names the reference — never the value — in its DYNAMICS block; the generated code reads
  `DYNAMICS["key"]`, and a deterministic check before the first execution rejects any other
  way of reading it. The key is what follows `{% dynamic ` in the tag — `vars.slot` for a call
  input, `video_title` for a capture — so one name may serve as both in one sentence, each read
  through its own key. The cache address, the log line and the Allure step title keep the tag
  verbatim.
- The parameterized page activation is a dynamic step —
  `page_search(params={":shard": 0, "search": "ноутбук"})`, the page of the
  `/catalog/:shard/search.aspx` templated path, opens through `Open {% dynamic vars.url %}`: the
  address `url_for(params=...)` renders as the `url` input, so the page's `__call__` keeps one
  cache entry for any parameter values, path and/or query parameters alike, given as one `params`
  mapping. A page reached by an interaction (a card click) is not activated — the page is
  already open (see [Tested-site pages](index.md#tested-site-pages-basepage)).
- Hygiene: the runtime writes a resolved value into no request and no log record. The exception
  is the error of a failed comparison — its text may quote the value, and the requests and logs
  that follow the failure read that text.
- A dynamic tag works in `step` / `expect` sentences only — the group prompt is not a template.

## Transient elements

A toast / notification banner that appears on an action and auto-disappears seconds later is
checked (or read) **in the very sentence that triggers it**:

```python
web.step('Click the "Save" button — the "Changes saved" toast appears in the top-left corner')
```

On the generating run each sentence's code is produced by an LLM round (tens of seconds)
immediately before the sentence executes, so a separate expectation sentence only starts
generating after the trigger already ran — by the time its check executes the transient
element is long gone and the polling can never observe it. The sentence is the unit of
generation: wrapping the two in a group or a page-object method does not help — fold the
check into the triggering sentence. A toast-borne value rides a `{% var %}` capture placed
in that same sentence.

## Groups

```python
def test_checkout(page_checkout):
    with page_checkout() as page:  # the activation opens /checkout — the URL comes from base_url
        with page.group("Apply a promo code to the order") as g:
            g.step('Click the "Promo code" link')
            g.expect('The promo code field is open')
            g.step('Fill the "Promo code" field with SAVE10')
            g.step('Click the "Apply" button')
            g.expect('The order total shows the discounted price')
```

- `page.group(prompt)` / `web.group(prompt)` — the authoring block for the steps of one work
  context; the prompt
  names that context and its goal and reaches generation requests verbatim. Inside the block
  the surface is the group object: `g.step` / `g.expect` with the `tries` / `delay` / `vars`
  step parameters.
- **Group as much as possible, by work context.** Every sequence of steps that works with one
  context — a widget, a dialog, a form, an entity — goes into one group: opening the widget,
  working inside it, saving, and the check that the result is displayed. There is no limit on
  the number of steps in a group, and checks belong inside it as `g.expect` — the final check
  of a context stays in the group it confirms.
- Outside groups stay only what belongs to no multi-step context: the page activation
  (`with page_<name>() as page:`), a sentence that stands alone, and a page-object method call
  (a method call is not a group member — its sentences run under the method's own cache scope).
- A sentence is a group member only when it goes through the group object: a `web.step` (or
  `page.step`, `self.step`) written inside the block is an ordinary step outside the group.
- A group heals as a unit: on a non-strict run a failed group step is diagnosed once against
  the whole group, and a `recoverable` verdict regenerates the affected steps forward — the
  case where a later step fails because an earlier action never actually moved the page to
  the expected state. A diagnosed product defect still fails the test loudly.
- Group membership changes no step's cache address: cached group steps replay as ordinary
  steps, `--strict-mode` included; the steps after the block are ordinary steps again.
- `speed` (0–100, the between-step pace) and `delay` (the entry pause, seconds) optionally
  pace the block.
- The group prompt follows the same no-secrets rule as step sentences.

## Raw Playwright escape hatch (`run_on_page`)

`web.run_on_page(action)` (or `page.web.run_on_page(action)` from a page object) executes
the callable wholly inside the driver worker thread with the **genuine sync Playwright
`Page`** — the stateful actions excluded from generated code (auth headers, dialog handlers,
downloads, uploads, exact waits) are the author's explicit tools here:

```python
def test_delete_confirm(page_drivers):
    with page_drivers() as page:
        page.web.run_on_page(lambda pw: pw.on("dialog", lambda dialog: dialog.accept()))
        page.step("Click the Delete button of the first row")
```

- The callable runs sequentially with every step; whatever it raises propagates to the
  caller as-is; a call back into the test object from inside is rejected loudly.
- Returns plain data only — Playwright objects never cross back to the calling thread.
- Requires an open page: the page opens lazily on the first step — run a step (or activate a
  page object) first; before that the call fails with the loud "no test page yet" error.
- The same no-secrets rule: credentials come from env inside the callable, never from
  sentences.

## Terminal failures and verdicts

Every library failure is a structured `PrettyplayError`. The terminal ones a test author
meets:

- `ProductDefectError` — the step's expectation is genuinely broken in the product: neither
  replay nor regeneration helps, the test fails loudly (the triage signal of a service bug).
- `IncurableStepError` — the step never generated successfully, or the diagnosis verdict
  says regeneration cannot help.
- A **recoverable** verdict — a later step failed because an earlier action never actually
  moved the page to the expected state — regenerates the affected steps forward (group
  healing on non-strict runs); a diagnosed product defect still fails the test loudly.

In `--strict-mode` nothing regenerates: a cache miss or a failing step fails the test as-is —
that is exactly what CI replay checks. A dynamic reference never misses on a changed value —
its address carries the tag, not the value.
