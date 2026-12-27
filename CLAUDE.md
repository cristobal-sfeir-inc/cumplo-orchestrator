# cumplo-orchestrator

## Overview
FastAPI service on Cloud Run that takes the available funding requests and publishes one event per user, so that
`cumplo-spotter` applies each user's filters. Users without an enabled channel are skipped.

- `business/distribution.py`: the rules. One user's failure never stops the others.
- `routers/`: HTTP and Pub/Sub only.
- A failure answers 502 and Pub/Sub offers everything again. That's safe: `cumplo-herald` sends each alert once.
- The service has no authentication of its own. Cloud Run's permissions protect it, so it must never be public.

## Build & Run
- Install deps: `poetry install`
- Start locally: `make start` (docker-compose)
- Stop: `make down`
- Build image: `make build`

Python 3.13, FastAPI, Uvicorn, Poetry 2.4.x.

## Code Quality
- Auto-fix lint + format: `make format`
- Verify (CI gate): `make lint`
- Run tests: `poetry run pytest`

Both commands run inside the Poetry virtualenv. `make lint` runs four checks in sequence:
`ruff check`, `ruff format --check`, `basedpyright`, `docformatter --check`. A failure in any
step exits non-zero and blocks the PR.

`make format` is auto-fix only — run it before committing. After format, run `make lint` to
confirm the CI gate passes cleanly before pushing.

## Tooling Config (pyproject.toml)
- **Ruff** `select = ["ALL"]` with line length 120, target Python 3.13, preview mode.
  FAST002 and B008 are ignored (FastAPI `Depends()` patterns).
- **basedpyright** `typeCheckingMode = "standard"`, Python 3.13.
- **docformatter** wraps summaries and descriptions at 120 chars; `pre-summary-newline = true`.

## GitHub Actions
`.github/workflows/ci.yml` runs `make lint` and the tests on every PR. The job authenticates to Artifact
Registry with WIF (`vars.WIF_PROVIDER` + `vars.READER_SA` set at org level) so that
`poetry install` can pull `cumplo-common` from the private registry.

## Build and deploy
- Images are built by `cloudbuild.yaml` on every push to `master` and deployed to Cloud Run.
- No registry key exists anywhere: builds mount a short-lived token as a BuildKit secret.
- Locally, `make build` uses your own `gcloud` login. For the dev container, export
  `CUMPLO_PYPI_TOKEN=$(gcloud auth print-access-token)` before opening it.

## Gotchas
- **`cumplo-common` blast radius.** This service depends on every release of `cumplo-common`.
  A breaking change there breaks this service. After updating `cumplo-common`, run
  `make update_common` to refresh the lock and venv, then retest.
- **Async exception handlers.** FastAPI exception handlers must be `async` even if they don't
  await anything. The `# noqa: RUF029` on `_validation_error_handler` suppresses the
  "unnecessary async" rule intentionally.
- **No tests yet.** Test coverage is thin. Add tests alongside any logic changes.

## Before Committing
- [ ] Run `make format`, then `make lint` — confirm it passes with zero violations.
- [ ] No secrets or credential files committed.
- [ ] If touching `cumplo-common` version, bump pyproject.toml and run `make update_common`.
