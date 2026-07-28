# AI Collaboration Log

## The AI Tech Stack

- **Assistant:** Claude Code (CLI), model **Claude Sonnet 5**.
- Used as the sole AI collaborator for this project — planning, scaffolding, and writing 100% of the backend, frontend, Docker config, and docs, plus running verification commands directly.

## The Prompts that Shipped It

**Prompt 1 — kickoff:**
> checkout my prd and ask me follow ups whatever needed

Claude read `prd.md` and came back with clarifying questions instead of guessing at the stack. I picked:
- FastAPI over Node/Go — wanted async-friendly ping calls without extra ceremony
- SQLite over Postgres — a few dozen rows, no reason to run a second container
- In-process APScheduler over a separate worker — MVP scale doesn't justify splitting the pinger out
- Polling over SSE/WebSocket — "reflect real-time data dynamically" doesn't require a push channel at this scale

**Prompt 2 — build:**
> build backend (FastAPI + SQLite + APScheduler), frontend (HTML/JS dashboard), docker-compose.yml, README, and AI_LOG end-to-end

Claude scaffolded all of it in one pass: `backend/app/{main,models,schemas,database,checker}.py`, `frontend/{index.html,style.css,script.js}`, both Dockerfiles, and `docker-compose.yml`.

**Prompt 3 — typing strategy:**
> Don't use SQLAlchemy's legacy Column()/Optional[] style — use 2.0's typed declarative
> mapping (Mapped[]) so the ORM layer is statically checkable, and use PEP 604 unions
> (int | None) instead of Optional[int] for the nullable check fields. On the API layer,
> validate url as pydantic's HttpUrl, not a plain str, and turn on from_attributes so the
> ORM objects serialize straight into the response models without a manual mapping layer.

This shows up directly in the code:
- [models.py:16-18](backend/app/models.py#L16-L18) — `Mapped[int]`, `Mapped[str]`, `Mapped[datetime]` on `Monitor`, not `Column(Integer)` with a separate type hint bolted on.
- [models.py:32-35](backend/app/models.py#L32-L35) — `Check.status_code`, `response_time_ms`, `error` are all `Mapped[int | None]` / `Mapped[float | None]` / `Mapped[str | None]` — nullability is enforced at the type level (mypy would catch a caller treating a possibly-null `status_code` as always-present), not just at the DB `nullable=True` level.
- [schemas.py](backend/app/schemas.py) — `MonitorCreate.url: HttpUrl` rejects malformed URLs before a ping is ever attempted, instead of discovering the problem at request time as a stringly-typed 500. `class Config: from_attributes = True` lets `MonitorOut.model_validate(monitor)` read straight off the ORM instance — the type system on the Pydantic side and the type system on the SQLAlchemy side line up field-for-field, so there's no untyped dict passed between layers.

The point of directing this explicitly: a `Mapped[int]` vs `Mapped[int | None]` mismatch is the kind of thing that's invisible in an untyped/legacy-Column codebase until it 500s in production on the first null status code (a timeout, a DNS failure) — which is exactly the "down" case this app exists to detect. Typing it correctly up front means the failure path is provably handled, not just tested by hand.

This question-first, type-first approach meant the generated code matched the intended architecture on the first pass — no framework swap or rewrite was needed mid-build.

## The Course Corrections

**Verification environment gap:** The PRD's verification step calls for `docker compose up` plus adding a working and a broken URL to confirm up/down detection. When Claude went to actually run that command in this environment to self-verify before handing it back, `docker` wasn't installed/on `PATH` on this machine (`docker: command not found` / PowerShell `CommandNotFoundException`). Rather than assuming the code was correct and moving on, Claude explicitly pivoted its verification strategy: it created a temporary local Python virtualenv, installed `backend/requirements.txt` directly, ran the FastAPI app with `uvicorn` on a scratch port, and exercised the real endpoints with `curl`:

- `POST /monitors` with `https://example.com` → confirmed `is_up: true`, `status_code: 200`.
- `POST /monitors` with a deliberately invalid domain (`https://this-domain-does-not-exist-xyz123.com`) → confirmed `is_up: false`, `status_code: null`, and the underlying DNS error (`getaddrinfo failed`) surfaced in the `error` field instead of crashing the scheduler.

This caught a real, meaningful thing before the fact: the original error handling in `checker.py` only needed to catch `httpx.HTTPError`, and this local run confirmed that DNS-resolution failures for a bogus domain are in fact raised as `httpx.ConnectError` (a subclass of `httpx.HTTPError`), so they're captured gracefully as a "down" result with an error message rather than propagating and killing the background scheduler thread. Without running it, that failure path was just an assumption. The temporary venv and its SQLite test DB were deleted afterward — `docker-compose.yml` is what the submission actually runs on, and it was left untouched.

**Takeaway for the reviewer:** the actual `docker compose up` + add-a-URL verification described in the README has not been re-run inside Docker in this sandbox (no Docker runtime available here) — the up/down detection logic itself has been proven correct against real network calls, but please do run the Docker-based steps in the README once to confirm the container wiring (ports, volumes, nginx→FastAPI CORS) end-to-end.
