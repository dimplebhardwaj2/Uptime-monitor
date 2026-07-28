# Uptime Monitor — End-to-End Project Explanation

## Overview

`Uptime Monitor` is a lightweight full-stack application that lets users add web URLs to a monitoring list, automatically checks their availability at regular intervals, and displays live status and response metrics on a dashboard.

The project is split into two main components:

- **Backend:** FastAPI service that stores monitors and checks in SQLite, runs periodic URL checks using APScheduler, and exposes HTTP API endpoints.
- **Frontend:** Plain HTML/CSS/JavaScript dashboard that lets users add/remove monitors and polls the backend for live monitor status.

## Architecture

### Backend

The backend is located in `backend/` and has the following responsibilities:

- Persist monitor records and check history in SQLite
- Accept new monitor registrations and delete existing monitors
- Expose the monitor list via `GET /monitors`
- Run periodic health checks on all registered URLs

Key files:

- `backend/app/main.py`
  - Creates the FastAPI app and enables CORS
  - Starts the scheduler on startup
  - Defines API routes:
    - `POST /monitors` to add a new URL
    - `GET /monitors` to list all monitors and latest check results
    - `DELETE /monitors/{monitor_id}` to remove a monitor

- `backend/app/models.py`
  - Defines `Monitor` and `Check` SQLAlchemy models
  - `Monitor` stores URL and creation timestamp
  - `Check` stores HTTP status, response time, availability flag, error text, and timestamp
  - Relationship keeps each monitor linked to its checks, sorted newest first

- `backend/app/checker.py`
  - Contains the `ping_url` function that makes an HTTP request with `httpx`
  - Marks the URL as up if the response status is less than 400
  - Captures request duration and any error message
  - `run_checks` loads all monitors and writes a new `Check` record for each

- `backend/app/database.py`
  - Builds a SQLite engine using `DB_PATH` environment variable
  - Creates a session factory and helper generator for request-scoped database access

### Scheduling

`backend/app/main.py` uses `APScheduler` for periodic execution:

- On application startup, the backend runs one immediate check on all monitors
- Then it schedules `run_checks` to execute every `CHECK_INTERVAL_SECONDS` seconds (default 30)
- On shutdown, the scheduler is stopped cleanly

### Frontend

The frontend is located in `frontend/` and delivers a simple monitoring dashboard.

- `frontend/index.html`
  - Page structure and a form for adding new URLs
  - A table for rendering monitor state and metrics

- `frontend/style.css`
  - Styles for the dashboard, badges, table layout, and responsive spacing

- `frontend/script.js`
  - Uses `fetch` to call the backend API
  - Posts new URLs to `POST /monitors`
  - Polls `GET /monitors` every 5 seconds and re-renders the dashboard
  - Displays up/down status, HTTP status code, response time, last checked time, and delete buttons
  - Sanitizes URL text before rendering to prevent injection

The frontend assumes the backend API is available at `http://<host>:8000` and uses the page hostname to build the base URL.

## Data Flow

1. User submits a URL via the frontend form.
2. Frontend sends `POST /monitors` with the URL.
3. Backend validates the URL and creates a `Monitor` record.
4. The scheduler runs `run_checks` immediately and every interval.
5. For every registered monitor, the backend sends an HTTP request to the target URL.
6. The backend stores the result as a `Check` record with status code, response time, and up/down state.
7. The frontend polls `GET /monitors` every 5 seconds.
8. The dashboard updates to show the latest check result for each monitor.

## Storage and Persistence

The app uses SQLite for persistence.

- Database file path is configured by `DB_PATH`
- Docker Compose mounts a named volume `uptime-data` at `/data`
- This ensures monitor history survives container restarts

## Docker Setup

The project includes `docker-compose.yml` that defines two services:

- `backend`
  - Builds from `backend/Dockerfile`
  - Exposes port `8000`
  - Stores SQLite data in a Docker volume named `uptime-data`
  - Uses environment variables:
    - `DB_PATH=/data/uptime.db`
    - `CHECK_INTERVAL_SECONDS=30`

- `frontend`
  - Builds from `frontend/Dockerfile`
  - Exposes port `8080`
  - Depends on the backend service

Run the entire stack with:

```bash
docker compose up --build
```

Then visit the dashboard at:

- `http://localhost:8080`

API docs are available at:

- `http://localhost:8000/docs`

## How to Use

1. Start the app with Docker Compose.
2. Open the frontend dashboard at `http://localhost:8080`.
3. Enter a URL and click `Add`.
4. Watch the table update as checks occur.
5. Remove any monitor using the delete icon.

## Testing and Verification

To verify the system end to end:

- Add a healthy URL like `https://example.com` and confirm it shows `Up`.
- Add an invalid or unreachable URL and confirm it shows `Down`.
- Inspect the backend API directly via `curl http://localhost:8000/monitors`.
- Restart the containers and confirm the URL list persists.

## Deployment Notes

For production, the simplest path is:

- Build a container for the backend and run it on a service that supports long-running applications
- Use a persistent storage layer for SQLite or replace it with PostgreSQL
- Host the frontend as static files on a CDN or static hosting service
- Keep the backend API URL configurable, rather than hard-coded to localhost

## Summary

This project demonstrates a complete monitoring workflow:

- URL registration
- scheduled health checks
- persistent result storage
- live dashboard updates
- containerized deployment

It is a good foundation for expanding into alerting, authentication, custom check intervals, and advanced reporting.
