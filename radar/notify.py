#!/usr/bin/env python3
"""Optional lightweight SMTP alert emailer for eBPF Radar (Scheme B).

Sends a clean HTML overview of newly fetched (not yet emailed) items from
radar/seen.json and marks them emailed ONLY after SMTP delivery succeeds.
Skips gracefully if SMTP environment variables are not configured.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import smtplib
import tomllib
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "radar" / "config.toml"
SEEN_PATH = ROOT / "radar" / "seen.json"
BJT = timezone(timedelta(hours=8))

BUCKET_LABELS = {
    "ai-ebpf": "AI × eBPF",
    "kernel-ext": "内核扩展",
    "verify-sec": "验证与安全",
    "net-obs": "网络与可观测",
    "general": "其他动态",
}


def load_seen() -> dict[str, Any]:
    if not SEEN_PATH.exists():
        return {"version": 1, "items": {}}
    return json.loads(SEEN_PATH.read_text(encoding="utf-8"))


def save_seen(seen: dict[str, Any]) -> None:
    SEEN_PATH.write_text(
        json.dumps(seen, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_html(
    items: list[dict[str, Any]],
    updates: list[dict[str, Any]],
    total_pending: int,
    today_str: str,
) -> str:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        grouped.setdefault(it.get("suggested_bucket", "general"), []).append(it)

    sections: list[str] = []
    for bucket in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs", "general"]:
        b_items = grouped.get(bucket, [])
        if not b_items:
            continue
        cards = []
        for it in b_items:
            pdf_html = (
                f' &nbsp;|&nbsp; <a href="{html.escape(it["pdf_url"])}" style="color:#0f766e;">PDF</a>'
                if it.get("pdf_url")
                else ""
            )
            snippet = html.escape((it.get("abstract") or "")[:260])
            if len(it.get("abstract") or "") > 260:
                snippet += "..."
            cards.append(
                f"""
                <div style="margin:0 0 12px 0;padding:12px 14px;border:1px solid #e5e7eb;border-radius:8px;background:#ffffff;">
                  <div style="font-size:15px;font-weight:600;line-height:1.4;">
                    <a href="{html.escape(it['url'])}" style="color:#1d4ed8;text-decoration:none;">{html.escape(it['title'])}</a>
                  </div>
                  <div style="font-size:12px;color:#6b7280;margin:4px 0 6px 0;">
                    {html.escape(it.get('published_at', ''))} &nbsp;|&nbsp; {html.escape(it.get('venue') or it.get('source') or '')}
                    &nbsp;|&nbsp; 预估分 {it.get('rule_score', 2.0)}{pdf_html}
                  </div>
                  {f'<div style="font-size:13px;color:#374151;line-height:1.55;">{snippet}</div>' if snippet else ''}
                </div>
                """
            )
        sections.append(
            f'<h3 style="margin:20px 0 10px 0;font-size:15px;color:#111827;border-left:4px solid #2563eb;padding-left:8px;">'
            f"{html.escape(BUCKET_LABELS[bucket])} ({len(b_items)})</h3>" + "".join(cards)
        )

    update_html = ""
    if updates:
        u_rows = "".join(
            f'<li style="margin-bottom:6px;"><a href="{html.escape(u["url"])}" style="color:#1d4ed8;text-decoration:none;">'
            f'{html.escape(u["title"])}</a> — 正式发表于 <strong>{html.escape(u["venue"])}</strong></li>'
            for u in updates
        )
        update_html = f"""
        <h3 style="margin:20px 0 8px 0;font-size:15px;color:#111827;border-left:4px solid #059669;padding-left:8px;">
          预印本录用 / 出处更新 ({len(updates)})
        </h3>
        <ul style="margin:0;padding-left:20px;font-size:13px;color:#374151;line-height:1.6;">{u_rows}</ul>
        """

    truncated_note = ""
    if total_pending > len(items):
        truncated_note = (
            f'<p style="font-size:12px;color:#6b7280;">注：本次共新增 {total_pending} 条，邮件仅展示评分最高的 {len(items)} 条，完整列表已存入仓库 <code>inbox/</code>。</p>'
        )

    return f"""
    <html><body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;max-width:760px;margin:auto;padding:18px;background:#f9fafb;color:#111827;">
      <div style="background:#ffffff;border:1px solid #e5e7eb;border-radius:10px;padding:18px 20px;">
        <h2 style="margin:0 0 6px 0;font-size:20px;">eBPF Radar 新原料速览（{today_str}）</h2>
        <p style="margin:0 0 14px 0;font-size:13px;color:#4b5563;line-height:1.5;">
          本次共新增 <strong>{total_pending}</strong> 条内容{f'、<strong>{len(updates)}</strong> 条录用更新' if updates else ''}，已同步保存到仓库 <code>inbox/</code>。<br/>
          本地 <code>git pull</code> 后在 AGY 中说「<strong>总结未读论文</strong>」，即可生成中文深度周报与热点分析。
        </p>
        {truncated_note}
        {update_html}
        {''.join(sections)}
      </div>
    </body></html>
    """


def send_smtp(subject: str, html_body: str) -> None:
    host = os.environ["SMTP_HOST"].strip()
    port = int(os.environ.get("SMTP_PORT", "465").strip() or "465")
    user = os.environ["SMTP_USER"].strip()
    password = os.environ["SMTP_PASS"].strip()
    mail_to = os.environ["MAIL_TO"].strip()
    recipients = [addr.strip() for addr in mail_to.split(",") if addr.strip()]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=30) as server:
            server.login(user, password)
            server.send_message(msg, to_addrs=recipients)
    else:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(user, password)
            server.send_message(msg, to_addrs=recipients)


def main() -> int:
    parser = argparse.ArgumentParser(description="Send optional HTML email alert for new eBPF Radar items.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--preview-html", type=Path, default=None, help="Write HTML preview to file instead of emailing")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    max_items = int(cfg.get("general", {}).get("max_email_items", 15))

    seen = load_seen()
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    pending_items = [rec for rec in items_map.values() if rec.get("emailed_at") is None]
    pending_items.sort(key=lambda x: (x.get("rule_score", 0), x.get("published_at", "")), reverse=True)

    pending_updates = [
        rec for rec in items_map.values()
        if rec.get("venue_updated_at") and rec.get("update_emailed_at") is None
    ]

    if not pending_items and not pending_updates:
        print("[INFO] No new un-emailed items; skipping notification.")
        return 0

    today_str = datetime.now(BJT).strftime("%Y-%m-%d")
    shown_items = pending_items[:max_items]
    html_body = build_html(shown_items, pending_updates, len(pending_items), today_str)

    if args.preview_html:
        args.preview_html.parent.mkdir(parents=True, exist_ok=True)
        args.preview_html.write_text(html_body, encoding="utf-8")
        print(f"[INFO] Wrote HTML preview ({len(shown_items)} items) to {args.preview_html}")
        return 0

    required_env = ["SMTP_HOST", "SMTP_USER", "SMTP_PASS", "MAIL_TO"]
    missing = [k for k in required_env if not os.environ.get(k, "").strip()]
    if missing:
        print(f"[INFO] SMTP not configured (missing {', '.join(missing)}); skipping email.")
        return 0

    subject = f"[eBPF Radar] {today_str} 新增 {len(pending_items)} 篇待总结"
    send_smtp(subject, html_body)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for rec in pending_items:
        rec["emailed_at"] = now_iso
    for rec in pending_updates:
        rec["update_emailed_at"] = now_iso
    save_seen(seen)
    print(f"[INFO] Sent alert email for {len(pending_items)} items and {len(pending_updates)} updates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
