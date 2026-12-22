# Testing Convention: pytest Configuration, Logging, Allure

This convention defines mandatory rules for all test code in this project — the **api** and the
**web** (browser UI) test kinds alike; a rule that belongs to one kind names it. The convention
covers four areas: pytest configuration, logging via the built-in `logging` library, Allure
reporting, and automatic failure-context capture. The convention does not duplicate pybuggy
mechanics — the pybuggy reference lives in the usages of the project's test kind: `pybuggy-api`
and `pybuggy-asserts` for the api kind (endpoint fixtures, API calls, asserts), `pybuggy-web`
for the web kind (the `web` fixture, step sentences, page objects — see section 7).

General principles:

1. Tests are independent and reproducible: each test generates scenario data that is unique per
   run (uuid identifiers)
2. Tests are deterministic: test code waits for state changes only through pybuggy polling
   asserts (the response assertions of the api kind, the `web.expect` step of the web kind);
   `time.sleep` and any other timer-based waits are **FORBIDDEN**
3. Test failures are informative: the violated contract is visible directly from the failed
   check — status, field, value

---

## 1. pytest Configuration (pytest.ini)

The `pytest.ini` file **MUST** reside in the project root and contain a valid configuration —
running tests without it is **FORBIDDEN**. pytest reads exactly one configuration source, and a
root `pytest.ini` takes precedence over `[tool.pytest.ini_options]` in `pyproject.toml` — the
project may keep its own settings there without conflicting with the test configuration.

### Mandatory template

```ini
[pytest]
# 1. Core execution options
addopts =
    --tb=short
    -v

# 2. Test discovery rules
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

# 3. Custom marker registration (typo protection)
markers =
    positive: positive scenario of the test subject (api: an endpoint; web: a page)
    negative: negative scenario (api: 4xx/5xx, invalid bodies; web: a rejected action on the page)
    integration: scenario across multiple endpoints, pages, or services
    smoke: critical path, smoke sampling
    flaky: set by the pybuggy plugin when retries > 0; do not apply manually

# 4. Live console logging
log_cli = true
log_cli_level = INFO
log_cli_format = %(asctime)s [%(levelname)s] %(name)s: %(message)s (%(filename)s:%(lineno)d)
log_cli_date_format = %Y-%m-%d %H:%M:%S

# 5. File logging — CI artifact
log_file = logs/pytest.log
log_file_level = DEBUG
log_file_format = %(asctime)s [%(levelname)s] %(name)s: %(message)s (%(filename)s:%(lineno)d)
log_file_date_format = %Y-%m-%d %H:%M:%S

# 6. Strictness and collection boundaries
minversion = 9.0
pythonpath = .
strict_markers = true
strict_config = true
xfail_strict = true
filterwarnings =
    error
# targeted exceptions: a justification comment + the narrowest possible scope
# ignore:<message fragment>:<Category>:<module>
```

### Absolute requirements for pytest.ini

1. **addopts**: holds the execution defaults shared by every run (`--tb=short`, `-v`). Allure
   result collection is a CI concern: the CI job passes
   `--alluredir=allure-results --clean-alluredir` on the pytest command line — local runs stay
   free of result directories
2. **Marker control**: All custom markers **MUST** be explicitly registered in `markers`. Using
   an unregistered marker is a blocking violation (`strict_markers = true` fails the run; the
   runner catches typos before execution). Every test **MUST** carry exactly one scenario marker
   (`positive`, `negative`, `integration`); `smoke` **MAY** be applied additionally for run
   selection (`-m smoke`); a full regression run is a bare `pytest` call — every test
   participates; only the pybuggy plugin sets `flaky`
3. **Output levels**: `log_cli_level = INFO` — the standard execution console; `log_file_level =
   DEBUG` — full system logs persist to the CI artifact (`logs/pytest.log`)
4. **Strictness**: `strict_config = true` — a typo in an ini option name fails the run instead of
   being silently ignored (the option exists since pytest 8.4); `xfail_strict = true` — an xfail
   test that passes counts as an error, ruling out 'permanently green' xfails. `minversion = 9.0`
   is the general version floor of the runner, not tied to a single option
5. **filterwarnings = error**: Every warning becomes a test error. Targeted `ignore` lines are
   **ALLOWED** under two conditions: a justification comment and the narrowest possible scope
   (warning category + module). Ignoring an entire category is **FORBIDDEN**
6. `pythonpath = .` is mandatory: tests import the generated fixture trees from the project
   root — the `api/` tree of the api kind, the `pages/` page objects of the web kind

---

## 2. Logging in Python (built-in `logging`)

Test code uses **only the built-in `logging` library**. This single library delivers logs to
three destinations: the console (`log_cli`), the CI file (`log_file`), and the Allure report (the
`log` pseudo-attachment). pytest performs all configuration — levels, format, output — through
`pytest.ini`.

### Base restrictions

1. **Zero `print()` policy**: `print()` in tests and source code is **COMPLETELY FORBIDDEN** —
   code with `print` fails review. Third-party loggers (`loguru`, `structlog`) are **FORBIDDEN**
2. **Logger initialization**: Initialize one isolated logger per module (`.py`), exactly this
   way, at the top of the file:

   ```python
   import logging

   logger = logging.getLogger(__name__)
   ```

3. Calling `logging.basicConfig` or adding handlers in code is **FORBIDDEN** — manual setup
   breaks log capture by pytest and Allure
4. Assert on logs through the built-in `caplog` fixture (`caplog.records`, `caplog.text`); do not
   write stdout parsers. `caplog` sees only the pytest process's logs — remote service logs are
   unavailable to it
5. Keep secrets, credentials, and tokens out of log messages and metadata. Pass context through
   `extra` or message substitution

### Level matrix

| Level     | FORBIDDEN                                                             | MUST                                                                         |
|-----------|-----------------------------------------------------------------------|------------------------------------------------------------------------------|
| `DEBUG`   | high-level step descriptions                                          | request and response bodies, field values, payload details                   |
| `INFO`    | bulk data, loop iterations                                            | test start and end, key scenario actions, HTTP calls                         |
| `WARNING` | routine operational exceptions                                        | flaky retries, safe fallbacks, deprecation notices                           |
| `ERROR`   | test assertion failures — a failure surfaces through the failed check | caught exceptions that do not block execution; state dump before the failure |

The matrix is written in the vocabulary of the api kind (`HTTP calls`, request and response
bodies); a web test keeps the same level discipline over its own facts — the step sentences it
executes are its key scenario actions (`INFO`).

Do not use `CRITICAL` in test code.

---

## 3. Data Preparation Fixtures

Place reusable fixtures (scenario data preparation, utilities) in the `conftest.py` of the same
package as the tests; pytest picks them up automatically through the directory hierarchy:

```text
tests/
    conftest.py                  # fixtures shared by all tests (+ automatic capture — section 5)
    <spec>/
        conftest.py              # fixtures shared by the domain/specification
        <endpoint_id>/
            conftest.py          # fixtures of a specific endpoint
            test_<name>.py       # markup, steps, and checks only
```

The web kind nests its tests by cells the same way — `tests/web/<cell>/test_<name>.py`.

RULES:

1. A data preparation fixture **MUST** live in the `conftest.py` of the package closest to the
   tests: one endpoint — `tests/<spec>/<endpoint_id>/conftest.py`; several endpoints of a domain —
   `tests/<spec>/conftest.py`; one cell of the web kind — `tests/web/<cell>/conftest.py`; all
   tests — `tests/conftest.py`. Importing fixtures or declaring them in test modules is
   **FORBIDDEN**
2. Give every fixture a brief docstring (one line: what data it prepares) and a typed return
3. Keep test modules to markup, steps, and checks only — data generation and preparation logging
   stay in fixtures
4. Section 2 rules apply to fixture code in full (isolated module logger, level discipline,
   prohibitions)
5. Fixture-generated data is unique per run (uuid) — see General principles

---

## 4. Allure Reporting Standards

Build reporting on Allure; the pytest integration is the `allure-pytest` plugin — a mandatory
test dependency: test code imports `allure` decorators, and the CI run passes `--alluredir`
(without the plugin both fail).

### Metadata markup

Every test class and every standalone test function **MUST** carry Allure categorization
decorators. A test without metadata is a direct policy violation.

1. **Architectural hierarchy**: Maintain a strict three-level feature tree —
   `@allure.epic("System/Domain")` → `@allure.feature("Service/Module")` →
   `@allure.story("User action/Story")`
2. **Test titles**: Technical function names are unreadable for business stakeholders — every
   test function **MUST** have a human-readable `@allure.title("Action description")`.
3. **Priorities**: Set `@allure.severity(...)` on critical paths (authorization, payments,
   domain core) — level `CRITICAL` or `BLOCKER`; other tests **MAY** use `NORMAL`/`MINOR`/
   `TRIVIAL`
4. **docstring as description**: Without `@allure.description`, a test function's docstring
   automatically becomes the test description in the report — keep it **brief**: one or two lines
   stating what the test verifies, nothing else. Preconditions, step sequences, and expected
   results are already carried by the title, the `allure.step` names, and the asserts — restating
   them in the docstring is noise. allure-pytest does **NOT** parse structured keys inside a
   docstring (`title:`, `severity:`, etc.): set title, severity, and the epic/feature/story
   hierarchy only through decorators or `allure.dynamic.*` from the test body

### Step architecture

1. **Test functions**: Wrap test phases in the `with allure.step("...")` context manager —
   nested blocks form substeps. A step names a scenario action of the case; infrastructure
   wiring is not a phase — the sandbox bind (`endpoint.bind(sandbox)`) and similar plumbing
   stay bare lines in the test body, never wrapped in `allure.step`
   In the web kind every step sentence is already reported as an Allure step by the web
   plugin (`web.step` / `web.expect`, groups as `[group] <prompt>`) — never wrap a single
   sentence in `allure.step`; the context manager frames the test phases above the sentences
2. **Helpers/utilities**: Decorate methods with `@allure.step("...")`, parameterizing the step
   name with placeholders to inject runtime data:

```python
@allure.step("Create an order for customer '{customer}' with amount {amount}")
def create_order(customer: str, amount: int): ...
```

3. **Zero comments**: every action is already named by an `allure.step` — explanatory comments
   in test and fixture code are **FORBIDDEN**. A line that seems to need a comment means the
   enclosing step is misnamed or missing; fix the step instead of commenting the code

### Miscellaneous

1. Results are written to `allure-results/` in the project root only on CI runs (the CI command
   passes `--alluredir`); the `allure-results/`, `allure-report/`, and `logs/` directories
   **MUST** be excluded from VCS (`.gitignore`)
2. Allure attaches the `log` pseudo-file (built-in `logging` output) to every test automatically
   — no separate `allure.attach` calls for logs; `stdout`/`stderr` appear only when non-empty,
   which the zero-print policy (section 2) makes the exception
3. A selective test-plan run **MAY** be performed through the `ALLURE_TESTPLAN_PATH` environment
   variable (the `testplan.json` file); the `environment.properties` file in `allure-results/`
   **MAY** be added to describe the environment

---

## 5. Automatic Failure-Context Capture

To avoid attaching failure data manually, `tests/conftest.py` **MUST** contain two components:

```python
import logging

import allure
import pytest

logger = logging.getLogger(__name__)


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Isolates test lifecycle phases: each phase's report is available on the item."""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)


@pytest.fixture(autouse=True)
def attach_failure_context(request):
    """Attaches failure context to Allure immediately after the call phase."""
    yield
    if hasattr(request.node, "rep_call") and request.node.rep_call.failed:
        rep = request.node.rep_call
        allure.attach(
            f"{rep.when}: {rep.longreprtext}",
            name="FAILURE_SUMMARY",
            attachment_type=allure.attachment_type.TEXT,
        )
        logger.info("failure context attached to allure report")
```

RULES:

1. The `pytest_runtest_makereport` hook **MUST** store phase reports (`rep_setup`/`rep_call`/
   `rep_teardown`) on the item — the foundation of any automatic capture
2. The autouse fixture **MUST** run after the call phase and attach failure context to Allure —
   without manual actions in the test body. The attachment lands in the report's teardown section
   of the autouse fixture, not among the test body attachments — look for `FAILURE_SUMMARY` under
   the fixture of the failed test
3. The capture is kind-neutral — it attaches the pytest failure text of any test. The api kind
   has no UI capture; the web kind gets its failure screenshot from the web plugin itself
   (`screenshot.png` on a failed step, when allure-pytest is installed) — no screenshot code
   in `tests/conftest.py`

---

## 6. Reference Test Implementation

The reference implementation is an **api-kind** test that satisfies every section: a data
preparation fixture in the `conftest.py` of the test's package with an isolated logger (picked
up by pytest automatically, no import); mandatory Allure markup (epic → feature → story, title,
severity); a scenario marker + smoke; `allure.step` steps. Call and assertion mechanics come
from pybuggy (reference: the usages `pybuggy-api` and `pybuggy-asserts`). A web-kind test keeps
the same markup, fixtures, and logging, and takes its call mechanics from `pybuggy-web`
(section 7).

The data preparation fixture — in the test package's conftest:

```python
# tests/shop/api_v1_orders_post/conftest.py
import logging
import uuid

import pytest

from api.shop.api_v1_orders_post.api import Request

logger = logging.getLogger(__name__)


@pytest.fixture
def order_payload() -> Request:
    """Prepares unique scenario data: a customer and an order body."""
    customer = f"cust-{uuid.uuid4().hex[:8]}"
    payload = Request(customer=customer, amount=100)
    logger.info("order payload prepared", extra={"customer": customer})
    logger.debug(f"payload: {payload.model_dump_json(indent=2)}")
    return payload
```

The test itself — markup, steps, and checks only:

```python
# tests/shop/api_v1_orders_post/test_create_order.py
import allure
import pytest

from api.shop.api_v1_orders_post.api import Request


@allure.epic("Shop")
@allure.feature("Orders")
@allure.story("Order creation")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("Order is created with a minimal body")
@pytest.mark.positive
@pytest.mark.smoke
def test_create_order(order_payload: Request, post_api_v1_orders, get_api_v1_orders):
    """A minimal-body order is created and visible in the customer's order list."""
    with allure.step("create an order via POST /api/v1/orders"):
        allure.attach(
            order_payload.model_dump_json(indent=2), name="request", attachment_type=allure.attachment_type.JSON
        )
        with post_api_v1_orders(json=order_payload) as response:
            response.expect.has_status_code(201)
            response.expect("id").not_empty()

    with allure.step("check the order in the list via GET /api/v1/orders"):
        with get_api_v1_orders(params={"customer": order_payload.customer}) as response:
            response.expect.has_status_code(200)
            response.expect("$[*]").has_length(1)
```

---

## 7. The web test kind

A web test drives a browser through step sentences; the reference is the usage `pybuggy-web`.
Sections 1–6 apply to a web test unchanged (markers, Allure decorators, `conftest.py` fixtures,
logging, failure capture). What differs:

1. **Step sentences are the call mechanics**: `web.step("…")` acts, `web.expect("…")` checks
   (polled until it holds), `web.group("…")` gathers the steps of one work context (group as
   much as possible, checks included) — one action per sentence,
   the target named by its visible text, never by a CSS/XPath selector or a testid
2. **Page objects navigate**: a page of the site under test opens only through its page object —
   the activation call `page_<name>()` composes the URL from `base_url` (`web.yml`, top level) and the
   page path; a templated path (`:name` route tokens) takes its values at the same call —
   `page_<name>(params={":id": 42, "q": "x"})` — the `:`-prefixed keys fill the tokens, the rest
   become the percent-encoded query; a full URL appears in a sentence only for an external page
3. **Allure steps come from the web plugin**: every sentence and every group is reported as an
   Allure step, a failed step attaches `screenshot.png` — `allure.step` frames the test phases
   above the sentences only
4. **Layout**: tests live by cells — `tests/web/<cell>/test_<name>.py`; page objects and their
   shared step cache under `pages/`; the step cache is committed to the repository and never
   edited by hand
5. **Secrets never enter a step sentence**: sentences reach the LLM provider and the repository;
   credentials come from the environment or a usage file
