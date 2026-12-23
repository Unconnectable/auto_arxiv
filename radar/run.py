#!/usr/bin/env python3
"""Single-process orchestrator driven by radar/config.toml [schedule].

- Reads configured months / ranges in [schedule] and runs all un-fetched ones
  in ONE CI job (auto-skipping already-generated batches to save time & quota).
- On scheduled cron runs (or when no un-fetched historical batches remain),
  runs the rolling default_days window.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

RADAR_DIR = Path(__file__).resolve().parent
if str(RADAR_DIR) not in sys.path:
    sys.path.insert(0, str(RADAR_DIR))

import digest  # noqa: E402
import fetch  # noqa: E402


def build_jobs(cfg: dict[str, Any], seen: dict[str, Any], force: bool) -> list[dict[str, Any]]:
    sched = cfg.get("schedule", {})
    done_batches = set(seen.get("batches", {}).keys())
    jobs: list[dict[str, Any]] = []

    for month in sched.get("months", []) or []:
        m = str(month).strip()
        if m and (force or m not in done_batches):
            jobs.append({"month": m, "label": m})

    for rng in sched.get("ranges", []) or []:
        if isinstance(rng, list) and len(rng) >= 1 and str(rng[0]).strip():
            f_d = str(rng[0]).strip()
            t_d = str(rng[1]).strip() if len(rng) >= 2 and str(rng[1]).strip() else None
            bid = f"{f_d}_to_{t_d}" if t_d else f_d
            if force or bid not in done_batches:
                jobs.append({"from_date": f_d, "to_date": t_d, "label": bid})

    event = os.environ.get("GITHUB_EVENT_NAME", "")
    # On daily cron runs or when all configured historical batches are already done, run rolling window
    if event == "schedule" or not jobs:
        jobs.append({"days": int(sched.get("default_days", 14)), "label": "rolling"})
    return jobs


def main() -> int:
    parser = argparse.ArgumentParser(description="Run configured eBPF Paper Daily batches in one pass.")
    parser.add_argument("--config", type=Path, default=fetch.DEFAULT_CONFIG)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Re-run months/ranges even if already in seen.json")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    seen = fetch.load_seen()
    jobs = build_jobs(cfg, seen, force=args.force)

    print(f"[INFO] 计划执行 {len(jobs)} 个抓取窗口: {[j['label'] for j in jobs]}", flush=True)
    changed = False

    for idx, job in enumerate(jobs):
        if idx > 0:
            # Polite 3.2s gap between arXiv requests to avoid HTTP 429 retries
            time.sleep(3.2)
        batch_id, new_cnt, upd_cnt, errs = fetch.run_fetch_window(
            cfg=cfg,
            seen=seen,
            days=job.get("days"),
            month=job.get("month"),
            from_date=job.get("from_date"),
            to_date=job.get("to_date"),
            dry_run=args.dry_run,
        )
        if args.dry_run:
            continue
        if new_cnt > 0 or upd_cnt > 0:
            if digest.process_pending_batch(cfg, seen, batch_id, errors=errs):
                changed = True
                fetch.save_seen(seen)
        else:
            # Record empty historical batch so it is not re-queried on future pushes
            if job.get("month") or job.get("from_date"):
                seen.setdefault("batches", {}).setdefault(
                    batch_id,
                    {"updated_bjt": fetch.format_bjt(fetch.utc_now()), "model": "", "overview": "", "keywords": []},
                )
                fetch.save_seen(seen)

    if changed and not args.dry_run:
        digest.README_PATH.write_text(
            digest.render_readme(seen, fetch.format_bjt(fetch.utc_now())),
            encoding="utf-8",
        )
        print(f"[INFO] 已更新 {digest.README_PATH.name}", flush=True)
    elif not args.dry_run:
        print("[INFO] 本次无新增内容需要生成日报。", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
