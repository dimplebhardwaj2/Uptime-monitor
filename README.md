# Uptime Monitor

A lightweight full-stack uptime monitor: register URLs, ping them on a fixed interval, and view up/down status with response times on a live dashboard.

- **Backend:** FastAPI + SQLite + APScheduler (`/backend`)
- **Frontend:** Plain HTML/CSS/JS, polling-based dashboard (`/frontend`)

## 1-Line Setup

```bash
docker compose up --build
```

- Dashboard: [http://localhost:8080](http://localhost:8080)
- API: [http://localhost:8000](http://localhost:8000) (docs at `/docs`)

The backend pings every registered URL every 30 seconds and stores the HTTP status code, response time, and timestamp of each check in SQLite (persisted in a named Docker volume, `uptime-data`). The frontend polls `GET /monitors` every 5 seconds and re-renders the table.

## Testing Steps (Verifying Up/Down Detection)

1. Run `docker compose up --build` and open [http://localhost:8080](http://localhost:8080).
2. Add a **healthy** URL, e.g. `https://example.com`, and submit.
3. Add an **unreachable/invalid** URL, e.g. `https://this-domain-does-not-exist-xyz123.com`, and submit.
4. Wait up to ~30 seconds for the first check to run (the scheduler also runs one check immediately on backend startup).
5. Confirm the dashboard shows:
   - `https://example.com` with an **Up** badge, a `2xx` status code, and a response time in ms.
   - The broken URL with a **Down** badge, no status code, and a response time (or `-` if the request failed before completing).
6. Optionally verify via the API directly:
   ```bash
   curl http://localhost:8000/monitors
   ```

## Deployment Sketch (AWS, hypothetical)

For an MVP at this scale (a few dozen URLs, one check per minute), a minimal, low-ops setup:

- **Backend:** Single container on **AWS App Runner** (or ECS Fargate, 1 task) running the FastAPI + APScheduler image. App Runner auto-scales on request volume and handles HTTPS termination out of the box.
- **Database:** Swap SQLite for a small **Amazon RDS for PostgreSQL** instance (or keep SQLite on an **EFS** mount if staying zero-ops) so state survives container restarts/redeploys.
- **Frontend:** Static files (`index.html`, `style.css`, `script.js`) deployed to **S3 + CloudFront** instead of the nginx container — cheaper and simpler for static assets.
- **Networking:** CloudFront/App Runner both behind HTTPS; the frontend's API base URL becomes the App Runner service's public HTTPS endpoint instead of `localhost:8000`.
- **Secrets/config:** `CHECK_INTERVAL_SECONDS` and DB connection string as App Runner environment variables / AWS Secrets Manager.

Hypothetical Terraform sketch (illustrative only, not applied/tested):

```hcl
resource "aws_apprunner_service" "backend" {
  service_name = "uptime-monitor-backend"

  source_configuration {
    image_repository {
      image_identifier      = "<ecr-repo-url>:latest"
      image_repository_type = "ECR"
      image_configuration {
        port = "8000"
        runtime_environment_variables = {
          DATABASE_URL            = aws_db_instance.uptime.endpoint
          CHECK_INTERVAL_SECONDS  = "60"
        }
      }
    }
    auto_deployments_enabled = true
  }
}

resource "aws_db_instance" "uptime" {
  engine         = "postgres"
  instance_class = "db.t4g.micro"
  allocated_storage = 20
  db_name        = "uptime"
}

resource "aws_s3_bucket" "frontend" {
  bucket = "uptime-monitor-frontend"
}

resource "aws_cloudfront_distribution" "frontend" {
  # origin -> aws_s3_bucket.frontend, default_cache_behavior, etc.
}
```

## AI Collaboration

See [AI_LOG.md](./AI_LOG.md) for the AI tech stack, the prompts used to generate the backend/frontend, and a course-correction note.

## End-to-End Explanation

See [END_TO_END.md](./END_TO_END.md) for a complete project walkthrough, architecture overview, usage instructions, and deployment notes.
