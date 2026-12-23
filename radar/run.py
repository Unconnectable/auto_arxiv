#!/usr/bin/env python3
"""Single-process orchestrator driven by radar/config.toml [schedule].

- Runs configured months / ranges in one CI job (auto-skipping completed ones).
- Auto-retries previous fallback batches that lacked Gemini summaries once GEMINI_API_KEY is available.
- Records per-batch and cumulative monthly CI runtime statistics in seen.json.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
import tomllib
from datetime import datetime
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
    max_per_run = int(sched.get("max_batches_per_run", 0) or 0)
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

    if jobs and max_per_run > 0:
        return jobs[:max_per_run]

    event = os.environ.get("GITHUB_EVENT_NAME", "")
    if not jobs or (event == "schedule" and max_per_run == 0):
        jobs.append({"days": int(sched.get("default_days", 14)), "label": "rolling"})
    return jobs


def retry_fallback_batches(cfg: dict[str, Any], seen: dict[str, Any]) -> bool:
    """Re-summarize batches that previously fell back to rule metadata or had unsummarized chunks."""
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        return False
    batches_meta: dict[str, dict[str, Any]] = seen.get("batches", {})
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    changed = False

    all_bids = sorted(set(batches_meta.keys()) | {it.get("batch_date") for it in items_map.values() if it.get("batch_date")})
    for bid in all_bids:
        meta = batches_meta.get(bid, {})
        batch_items = [
            it for it in items_map.values()
            if it.get("batch_date") == bid and not digest.is_excluded_item(it)
        ]
        if not batch_items:
            continue
        unsummarized = [it for it in batch_items if not it.get("summarized", False)]
        needs_full_retry = not meta.get("model")
        if not needs_full_retry and not unsummarized:
            continue
        if needs_full_retry:
            print(f"[INFO] 检测到 {bid} 上次降级未出 AI 摘要, 自动补跑 Gemini 摘要...", flush=True)
            for it in batch_items:
                it["summarized"] = False
        else:
            print(f"[INFO] 检测到 {bid} 存在 {len(unsummarized)} 条未完成摘要条目, 自动续跑 Gemini 摘要...", flush=True)
        b_start = time.time()
        if digest.process_pending_batch(cfg, seen, bid, batch_start_ts=b_start):
            changed = True
            fetch.save_seen(seen)
    return changed


def record_ci_stats(seen: dict[str, Any], total_sec: float) -> None:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    month_key = datetime.now(fetch.BJT).strftime("%Y-%m")
    stats = seen.setdefault("ci_stats", {})
    m = stats.setdefault(month_key, {"runs": 0, "total_seconds": 0, "billed_minutes": 0})
    sec_int = max(1, int(round(total_sec)))
    m["runs"] = int(m.get("runs", 0)) + 1
    m["total_seconds"] = int(m.get("total_seconds", 0)) + sec_int
    m["billed_minutes"] = int(m.get("billed_minutes", 0)) + max(1, math.ceil(sec_int / 60))
    print(
        f"[INFO] 本次 CI 耗时: {sec_int}s（计费约 {max(1, math.ceil(sec_int / 60))} 分钟）| "
        f"{month_key} 累计: {m['runs']} 次 / 约 {m['billed_minutes']} 分钟",
        flush=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run configured eBPF Paper Daily batches in one pass.")
    parser.add_argument("--config", type=Path, default=fetch.DEFAULT_CONFIG)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ci_start = float(os.environ.get("CI_START_EPOCH") or time.time())
    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    seen = fetch.load_seen()
    digest.backfill_ccf_and_status(seen, cfg)

    changed = False
    if not args.dry_run:
        changed = retry_fallback_batches(cfg, seen) or changed

    jobs = build_jobs(cfg, seen, force=args.force)
    print(f"[INFO] 计划执行 {len(jobs)} 个抓取窗口: {[j['label'] for j in jobs]}", flush=True)

    for idx, job in enumerate(jobs):
        if idx > 0:
            time.sleep(3.2)
        b_start = time.time()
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
            if digest.process_pending_batch(cfg, seen, batch_id, errors=errs, batch_start_ts=b_start):
                changed = True
                fetch.save_seen(seen)
        elif (job.get("month") or job.get("from_date")) and not errs:
            seen.setdefault("batches", {}).setdefault(
                batch_id,
                {"updated_bjt": fetch.format_bjt(fetch.utc_now()), "model": "empty", "overview": "", "keywords": []},
            )
            fetch.save_seen(seen)

    if not args.dry_run:
        record_ci_stats(seen, time.time() - ci_start)
        if changed:
            fetch.save_seen(seen)
            digest.README_PATH.write_text(
                digest.render_readme(seen, fetch.format_bjt(fetch.utc_now()), cfg=cfg),
                encoding="utf-8",
            )
            print(f"[INFO] 已更新 {digest.README_PATH.name}", flush=True)
        else:
            print("[INFO] 本次无新增内容需要生成日报。", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
