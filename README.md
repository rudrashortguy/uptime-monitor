# Uptime Monitor

Ping your URLs every 5 minutes and track uptime, latency, and status history.

## Monitoring Interval Design

The scheduler runs in-process via APScheduler at a fixed 5-minute interval for all URLs. Each URL can override its interval (in seconds) via `interval` field on creation. The scheduler calls `check_all()` which iterates every registered URL and records the result.

History is retained indefinitely (last 100 results returned by the API). Expiry can be added by pruning `pings` table with a cron job.

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/urls` | Add a URL to monitor |
| GET | `/api/urls` | List all monitored URLs |
| GET | `/api/status` | Current status + uptime % for all URLs |
| GET | `/api/history/{url_id}` | Last 100 ping results |
| DELETE | `/api/urls/{url_id}` | Remove a URL |

## Run

```bash
pip install fastapi uvicorn requests apscheduler
uvicorn backend.main:app --reload
```
