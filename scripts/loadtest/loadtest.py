# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.27"]
# ///
"""Closed-loop load test for the API gateway.

Ramps the number of concurrent virtual users, keeps each level running for a fixed
duration, and records per-request latency. Writes a CSV of every level and an optional
latency/throughput chart.

    uv run scripts/loadtest/loadtest.py --token-file e2e/.auth/token.json \
        --levels 1,5,10,25,50,100 --duration 20 --label 1-worker --out docs/perf

Endpoints exercised (all authenticated, read-only): GET /accounts, GET /emails/?page=1,
GET /emails/{id}/thread for the first listed email.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import random
import statistics
import time
from pathlib import Path

try:
    import httpx
except ImportError:  # service images ship the httpx2 fork with the same API
    import httpx2 as httpx


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct / 100
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


async def discover_paths(client: httpx.AsyncClient) -> list[str]:
    paths = ["/accounts", "/emails/?page=1&page_size=25"]
    r = await client.get("/emails/?page=1&page_size=1")
    r.raise_for_status()
    items = r.json().get("items") or []
    if items:
        paths.append(f"/emails/{items[0]['email_id']}/thread")
    return paths


async def run_level(client: httpx.AsyncClient, paths: list[str], users: int, duration: float):
    latencies: list[float] = []
    errors = 0
    deadline = time.perf_counter() + duration

    async def user() -> None:
        nonlocal errors
        while time.perf_counter() < deadline:
            path = random.choice(paths)
            start = time.perf_counter()
            try:
                r = await client.get(path)
                ok = r.status_code < 400
            except httpx.HTTPError:
                ok = False
            elapsed = (time.perf_counter() - start) * 1000
            if ok:
                latencies.append(elapsed)
            else:
                errors += 1

    started = time.perf_counter()
    await asyncio.gather(*(user() for _ in range(users)))
    wall = time.perf_counter() - started
    total = len(latencies) + errors
    return {
        "users": users,
        "requests": total,
        "errors": errors,
        "error_rate": errors / total if total else 0.0,
        "throughput_rps": total / wall,
        "mean_ms": statistics.fmean(latencies) if latencies else float("nan"),
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "p99_ms": percentile(latencies, 99),
        "max_ms": max(latencies) if latencies else float("nan"),
    }


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://localhost:8080")
    ap.add_argument("--token", help="Auth0 access token (or use --token-file)")
    ap.add_argument("--token-file", help="JSON file with an access_token field")
    ap.add_argument("--levels", default="1,5,10,25,50,100")
    ap.add_argument("--duration", type=float, default=20.0, help="seconds per level")
    ap.add_argument("--label", default="run")
    ap.add_argument("--out", default="docs/perf")
    args = ap.parse_args()

    token = args.token or json.loads(Path(args.token_file).read_text())["access_token"]
    levels = [int(x) for x in args.levels.split(",")]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    limits = httpx.Limits(max_connections=max(levels) + 10, max_keepalive_connections=max(levels) + 10)
    async with httpx.AsyncClient(
        base_url=args.base_url,
        headers={"Authorization": f"Bearer {token}"},
        timeout=30.0,
        limits=limits,
    ) as client:
        paths = await discover_paths(client)
        print(f"[{args.label}] endpoints: {paths}")
        await run_level(client, paths, 2, 3)  # warm-up, discarded
        rows = []
        for users in levels:
            row = await run_level(client, paths, users, args.duration)
            row["label"] = args.label
            rows.append(row)
            print(
                f"[{args.label}] users={users:>4} rps={row['throughput_rps']:7.1f} "
                f"p50={row['p50_ms']:7.1f}ms p95={row['p95_ms']:7.1f}ms "
                f"p99={row['p99_ms']:7.1f}ms errors={row['errors']}"
            )

    csv_path = out / f"loadtest-{args.label}.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {csv_path}")


if __name__ == "__main__":
    asyncio.run(main())
