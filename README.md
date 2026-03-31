# Georgia docket ping service (Northflank)

This is a tiny worker that periodically requests a Georgia Court of Appeals docket URL and emits **JSON logs**.

## What it logs

Each ping produces one JSON line with:
- `ts` (UTC timestamp)
- `status`, `elapsed_ms`
- `content_length`
- `content_sha256` (fingerprint so you can detect page changes)

Logs always go to **stdout** (captured by Northflank). Optionally, also append to a file via `LOG_FILE`.

## Environment variables

- **`TARGET_URL`**: URL to ping  
  Default: the `A25A1577` docket URL.
- **`INTERVAL_SECONDS`**: delay between pings (default `300`)
- **`TIMEOUT_SECONDS`**: request timeout (default `20`)
- **`JITTER_SECONDS`**: small +/- jitter to avoid exact periodicity (default `2`)
- **`PING_COUNT`**: if set to `10`, ping 10 times then exit (default: run forever)
- **`LOG_FILE`**: if set, also append logs to this file path (e.g. `/data/pings.log`)
- **`USER_AGENT`**: override the User-Agent header

## Run locally

```bash
docker build -t ga-docket-pinger .
docker run --rm -e INTERVAL_SECONDS=60 ga-docket-pinger
```

## Deploy on Northflank

Create a new **service** from this folder (`georgia/`) and set:
- `INTERVAL_SECONDS` (e.g. `300`)
- `TARGET_URL` (if you want to change case number)

If you want file logs, attach persistent storage and set:
- `LOG_FILE=/data/pings.log`

