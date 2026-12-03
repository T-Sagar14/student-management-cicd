import sys
import time
import urllib.request


def wait_for_health(url: str = "http://127.0.0.1:5000/health", attempts: int = 15, delay: int = 3) -> int:
    """Poll the Flask /health endpoint until it returns HTTP 200 or times out."""
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                body = response.read().decode("utf-8", errors="replace")
                if response.status == 200:
                    print(f"Health check passed on attempt {attempt}: {body}")
                    return 0
        except Exception as exc:
            print(f"Waiting for application ({attempt}/{attempts}): {exc}")
        time.sleep(delay)

    print(f"Application failed health check at {url} after {attempts} attempts.")
    return 1


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000/health"
    raise SystemExit(wait_for_health(target_url))
