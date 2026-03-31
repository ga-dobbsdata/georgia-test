import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _log(obj: dict) -> None:
    line = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    print(line, flush=True)

    log_file = os.getenv("LOG_FILE", "").strip()
    if log_file:
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError as e:
            print(
                json.dumps(
                    {
                        "ts": _utc_now_iso(),
                        "event": "log_write_failed",
                        "log_file": log_file,
                        "error": str(e),
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                file=sys.stderr,
                flush=True,
            )


def fetch_once(url: str, timeout_s: int) -> dict:
    start = time.perf_counter()
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": os.getenv(
                "USER_AGENT",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Upgrade-Insecure-Requests": "1",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            status = getattr(resp, "status", None)
            headers = dict(resp.headers.items())
            body = resp.read()
    except urllib.error.HTTPError as e:
        status = e.code
        headers = dict(getattr(e, "headers", {}).items()) if getattr(e, "headers", None) else {}
        body = e.read() if hasattr(e, "read") else b""
        error = f"HTTPError: {e}"
    except Exception as e:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            "ts": _utc_now_iso(),
            "event": "ping",
            "url": url,
            "ok": False,
            "elapsed_ms": elapsed_ms,
            "error": f"{type(e).__name__}: {e}",
        }
    else:
        error = None

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    sha256 = hashlib.sha256(body).hexdigest()

    return {
        "ts": _utc_now_iso(),
        "event": "ping",
        "url": url,
        "ok": status is not None and 200 <= int(status) < 400,
        "status": status,
        "elapsed_ms": elapsed_ms,
        "content_length": len(body),
        "content_sha256": sha256,
        "content_type": headers.get("Content-Type"),
        "cache_control": headers.get("Cache-Control"),
        "server": headers.get("Server"),
        **({"error": error} if error else {}),
    }


def main() -> int:
    url = os.getenv(
        "TARGET_URL",
        "https://www.gaappeals.gov/wp-content/themes/benjamin/docket/results_one_record.php?docr_case_num=A25A1577",
    ).strip()

    interval_s = _env_int("INTERVAL_SECONDS", 300)
    timeout_s = _env_int("TIMEOUT_SECONDS", 20)
    jitter_s = _env_int("JITTER_SECONDS", 2)
    run_once = os.getenv("RUN_ONCE", "").strip() in {"1", "true", "True", "yes", "YES"}
    ping_count = _env_int("PING_COUNT", 0)

    _log(
        {
            "ts": _utc_now_iso(),
            "event": "startup",
            "url": url,
            "interval_s": interval_s,
            "timeout_s": timeout_s,
            "jitter_s": jitter_s,
            "ping_count": ping_count if ping_count > 0 else None,
            "log_file": os.getenv("LOG_FILE", "").strip() or None,
        }
    )

    i = 0
    while True:
        _log(fetch_once(url, timeout_s))
        i += 1
        if run_once:
            return 0
        if ping_count > 0 and i >= ping_count:
            return 0

        sleep_s = interval_s
        if jitter_s > 0:
            sleep_s = max(0, interval_s + (int(time.time()) % (2 * jitter_s + 1) - jitter_s))
        time.sleep(sleep_s)


if __name__ == "__main__":
    raise SystemExit(main())
