# goga-tool-pybuggy

**pybuggy** is a **goga**(<https://github.com/qarium/goga>) tool for testing:

#### API

It turns OpenAPI/Swagger specifications into ready-made pytest fixtures — HTTP client,
endpoint fixtures, response schemas, per-endpoint `meta.json` input contracts (query
parameters, request body, URL variables) — and wires everything into the consumer's test
suite; **Sandbox** — session-scoped isolated service testing: when
`.goga/tools/pybuggy/sandbox.yml` is present, the product `sandbox` pytest fixture
starts the instance under test plus mocked dependencies (postgresql, kafka, vault, http,
redis) in containers on first use, wires them into the service env, applies the declared
goose-format SQL migrations once per session, and lets a test bind its api to the sandbox
explicitly via `endpoint.bind(sandbox)` (requires a docker-compatible container runtime);

#### Web

Browser UI tests written as plain step sentences: when
`.goga/tools/pybuggy/web.yml` is present, the `web` pytest fixture turns each sentence
(`web.step('Click the "Sign in" button')`) into Playwright code through an LLM once, caches it next
to the test, and replays it LLM-free (`--strict-mode` for CI).
The package contains a pytest plugin and a CLI.

**Documentation**: <https://qarium.github.io/goga-tool-pybuggy/>

## Quickstart

Three commands in the target project root — the last one selects the test kind:

```bash
goga install pybuggy                 # 1. install pybuggy into the goga environment
goga tool pybuggy init               # 2. onboarding session + bootstrap: goga project, tool config, conftest.py
goga pipeline pybuggy:api.automate   # 3. run the automated API-test lifecycle
goga pipeline pybuggy:web.automate   #    … or the web (browser UI) test lifecycle
```

The pipeline asks for the testing subject (the topic is the current git branch) and
drives the whole chain — requirements, test cases, test code — until accepted
`test_*.py` suites land in `tests/`.
The full stage list and artifact chain:
[the api.automate lifecycle](https://qarium.github.io/goga-tool-pybuggy/pipelines/api-automate/) 
and [the web.automate lifecycle](https://qarium.github.io/goga-tool-pybuggy/pipelines/web-automate/).
