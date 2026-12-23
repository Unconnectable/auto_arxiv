#!/usr/bin/env python3
"""Generate concise Chinese summaries via Gemini API and build archive/ + CATALOG.md.

- Pure Python 3.11+ standard library (zero pip dependencies).
- Automatically tries configured Gemini Free-Tier model IDs with fallback discovery.
- Gracefully falls back to rule-based categorization + cleaned abstract if GEMINI_API_KEY
  is not configured or temporarily unavailable.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "radar" / "config.toml"
SEEN_PATH = ROOT / "radar" / "seen.json"
ARCHIVE_DIR = ROOT / "archive"
CATALOG_PATH = ROOT / "CATALOG.md"

BJT = timezone(timedelta(hours=8))
CN_WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
VALID_TOPICS = {"ai-ebpf", "kernel-ext", "verify-sec", "net-obs"}

TOPIC_META = {
    "ai-ebpf": ("AI × eBPF", "AI 基础设施（GPU / 推理 / RDMA）、LLM Agent 安全沙箱与 AI 生成/验证 eBPF"),
    "kernel-ext": ("内核扩展", "sched_ext、cache_ext、autonuma_ext、bpf_fault、io_uring 与内核存储/数据库"),
    "verify-sec": ("验证与安全", "Verifier 形式化验证、JIT 安全、混沌故障注入与 TEE 机密计算隔离"),
    "net-obs": ("网络与可观测", "XDP / TC、持续 Profiling、OpenTelemetry、DPU 卸载、5G / 边缘 / Windows / Wasm"),
}

KIND_LABELS = {
    "paper": "论文",
    "preprint": "预印本",
    "blog": "工程文章",
    "news": "动态",
    "artifact": "代码/数据集",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_bjt(dt: datetime) -> str:
    bjt_dt = dt.astimezone(BJT)
    wd = CN_WEEKDAYS[bjt_dt.weekday()]
    return bjt_dt.strftime(f"%Y年%m月%d日 {wd} %H:%M:%S (UTC+8)")


def load_seen() -> dict[str, Any]:
    if SEEN_PATH.exists():
        return json.loads(SEEN_PATH.read_text(encoding="utf-8"))
    return {"version": 2, "items": {}}


def save_seen(seen: dict[str, Any]) -> None:
    SEEN_PATH.write_text(
        json.dumps(seen, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def discover_flash_models(api_key: str, timeout: int) -> list[str]:
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    req = urllib.request.Request(url, headers={"x-goog-api-key": api_key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return []
    discovered: list[str] = []
    for m in data.get("models", []):
        methods = m.get("supportedGenerationMethods") or []
        name = (m.get("name") or "").removeprefix("models/")
        if "generateContent" in methods and "flash" in name.lower() and "image" not in name.lower() and "audio" not in name.lower():
            discovered.append(name)
    # Prefer newer versions first
    discovered.sort(reverse=True)
    return discovered[:5]


def call_gemini_json(
    prompt: str,
    api_key: str,
    models: list[str],
    timeout: int = 60,
) -> tuple[Any | None, str]:
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
    ).encode("utf-8")

    candidate_models = list(models)
    tried: set[str] = set()
    discovered_once = False

    idx = 0
    while idx < len(candidate_models):
        model = candidate_models[idx]
        idx += 1
        if model in tried:
            continue
        tried.add(model)

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(2):
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S).strip()
                return json.loads(text), model
            except urllib.error.HTTPError as err:
                err_body = err.read().decode("utf-8", "replace")[:240]
                if err.code == 404:
                    print(f"[WARN] Model {model} not available (404), trying fallback...", file=sys.stderr, flush=True)
                    if not discovered_once and idx >= len(candidate_models):
                        discovered_once = True
                        candidate_models.extend(discover_flash_models(api_key, timeout=15))
                    break
                if err.code in {429, 500, 503} and attempt == 0:
                    print(f"[WARN] Model {model} HTTP {err.code}, retrying in 5s...", file=sys.stderr, flush=True)
                    time.sleep(5)
                    continue
                print(f"[WARN] Model {model} failed HTTP {err.code}: {err_body}", file=sys.stderr, flush=True)
                break
            except Exception as err:  # noqa: BLE001
                print(f"[WARN] Model {model} error: {err}", file=sys.stderr, flush=True)
                break

    return None, ""


def summarize_batch_with_gemini(
    items: list[dict[str, Any]],
    api_key: str,
    models: list[str],
    batch_size: int,
    timeout: int,
) -> tuple[str, str]:
    """Enrich items in-place via Gemini API; returns (model_used, batch_overview_zh)."""
    model_used = ""
    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        compact_input = [
            {
                "uid": it["uid"],
                "title": it["title"],
                "venue": it.get("venue") or it.get("source"),
                "kind": it.get("kind", "paper"),
                "published_at": it.get("published_at", ""),
                "abstract": (it.get("abstract") or "")[:900],
            }
            for it in chunk
        ]
        prompt = (
            "你是系统软件与 eBPF 领域的技术编辑。请严格依据提供的标题、出处和摘要，"
            "为每条条目输出客观、简洁的中文元数据与简介，不要编造原文未给出的数字或结论。\n"
            "返回一个 JSON 数组，每个元素必须包含以下字段：\n"
            '- "uid": 原样返回输入中的 uid\n'
            '- "relevant": 布尔值，是否真正与 eBPF / XDP / 内核扩展 / 相关系统安全观测有关（排除无关缩写碰撞）\n'
            '- "topic": 四选一："ai-ebpf" | "kernel-ext" | "verify-sec" | "net-obs"\n'
            '- "score": 1 到 5 的整数（5=顶会重磅/里程碑，4=高价值值得精读，3=有参考价值，1-2=边缘）\n'
            '- "tags": 2 到 4 个简洁英文/中英文技术标签或新系统名（如 ["gpu_ext", "GPU", "struct_ops"]）\n'
            '- "one_liner": 不超过 45 字的一句话中文定位（说明解决什么问题）\n'
            '- "method_summary": 2 句以内的客观中文简介（说明核心方法与原文提到的主要结果）\n\n'
            f"输入数据：\n{json.dumps(compact_input, ensure_ascii=False)}"
        )
        result, used = call_gemini_json(prompt, api_key, models, timeout=timeout)
        if not isinstance(result, list):
            continue
        model_used = used or model_used
        by_uid = {entry.get("uid"): entry for entry in result if isinstance(entry, dict)}
        for it in chunk:
            ai = by_uid.get(it["uid"])
            if not ai:
                continue
            it["relevant"] = bool(ai.get("relevant", True))
            topic = str(ai.get("topic", "")).strip()
            if topic in VALID_TOPICS:
                it["topic"] = topic
            try:
                it["score"] = max(1, min(5, int(ai.get("score", it.get("score", 3)))))
            except (TypeError, ValueError):
                pass
            tags = ai.get("tags")
            if isinstance(tags, list) and tags:
                it["tags"] = [str(t).strip() for t in tags if str(t).strip()][:5]
            it["one_liner"] = str(ai.get("one_liner", "")).strip()
            it["method_summary"] = str(ai.get("method_summary", "")).strip()
            it["summary_model"] = used
        if start + batch_size < len(items):
            time.sleep(1.5)

    # Generate concise batch hotspot overview (1 lightweight call)
    relevant_items = [it for it in items if it.get("relevant", True)]
    overview = ""
    if model_used and relevant_items:
        brief_list = [
            {
                "title": it["title"],
                "topic": it["topic"],
                "venue": it.get("venue"),
                "one_liner": it.get("one_liner") or it.get("title"),
                "tags": it.get("tags", []),
            }
            for it in relevant_items[:25]
        ]
        ov_prompt = (
            "根据以下本期收录的 eBPF 相关论文与文章列表，返回一个 JSON 对象："
            '{"overview": "3 到 4 句客观简洁的中文导读，概括本期主要聚焦的技术方向与代表系统", '
            '"highlights": ["3 到 6 个本期高频或新出现的关键系统名/术语"]}。\n'
            f"列表：\n{json.dumps(brief_list, ensure_ascii=False)}"
        )
        ov_res, _ = call_gemini_json(ov_prompt, api_key, [model_used, *models], timeout=timeout)
        if isinstance(ov_res, dict):
            ov_text = str(ov_res.get("overview", "")).strip()
            hl = [str(x).strip() for x in (ov_res.get("highlights") or []) if str(x).strip()]
            if ov_text:
                overview = ov_text
                if hl:
                    overview += "\n\n**本期关键词**：" + " / ".join(f"`{h}`" for h in hl[:6])

    return model_used, overview


def format_links(it: dict[str, Any]) -> str:
    links = [f"[原文]({it['url']})"]
    if it.get("pdf_url") and it["pdf_url"] != it["url"]:
        links.append(f"[PDF]({it['pdf_url']})")
    for i, curl in enumerate(it.get("code_urls") or [], 1):
        label = "代码" if i == 1 else f"代码{i}"
        links.append(f"[{label}]({curl})")
    return " · ".join(links)


def format_authors_inst(it: dict[str, Any]) -> str:
    authors = it.get("authors") or []
    author_str = ", ".join(authors[:5]) + (" et al." if len(authors) > 5 else "")
    insts = it.get("institutions") or []
    inst_str = " / ".join(insts[:3])
    parts = []
    if author_str:
        parts.append(f"**作者**：{author_str}")
    if inst_str:
        parts.append(f"**机构**：{inst_str}")
    return " | ".join(parts)


def render_archive_page(
    batch_date: str,
    now_bjt: str,
    items: list[dict[str, Any]],
    updates: list[dict[str, Any]],
    model_used: str,
    overview: str,
    errors: list[str],
) -> str:
    relevant = [it for it in items if it.get("relevant", True)]
    relevant.sort(key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
    filtered_out = len(items) - len(relevant)

    lines = [
        f"# eBPF 论文与技术动态 — {batch_date}",
        "",
        f"- **收录时间（北京时间）**：{now_bjt}",
        f"- **本期收录**：{len(relevant)} 篇" + (f"（已过滤无关条目 {filtered_out} 条）" if filtered_out else ""),
        f"- **正式发表更新**：{len(updates)} 篇",
        f"- **摘要模式**：`{model_used}`" if model_used else "- **摘要模式**：`规则元数据（未启用 AI 摘要）`",
        "- [返回总目录](../../CATALOG.md)",
        "",
    ]

    if overview:
        lines.extend(["## 本期概览", "", overview, ""])

    if updates:
        lines.extend(["## 预印本正式发表更新", ""])
        for u in updates:
            lines.append(
                f"- [{u['title']}]({u['url']})：`{u.get('previous_venue', 'preprint')}` → **{u['venue']}**（{u.get('venue_updated_at', '')}）"
            )
        lines.append("")

    grouped: dict[str, list[dict[str, Any]]] = {}
    for it in relevant:
        grouped.setdefault(it.get("topic", "net-obs"), []).append(it)

    for topic_key in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]:
        t_items = grouped.get(topic_key, [])
        if not t_items:
            continue
        title_zh, _ = TOPIC_META[topic_key]
        lines.extend([f"## {title_zh}（{len(t_items)}）", ""])
        for idx, it in enumerate(t_items, 1):
            kind_zh = KIND_LABELS.get(it.get("kind", "paper"), "文章")
            venue = it.get("venue") or it.get("source") or "-"
            cats = ", ".join(it.get("categories") or [])
            cat_part = f" (`{cats}`)" if cats else ""
            tags = " ".join(f"`{t}`" for t in (it.get("tags") or [])[:5])
            score = it.get("score", 3)

            lines.append(f"### {idx}. [{it['title']}]({it['url']})")
            lines.append(
                f"- **类型**：{kind_zh} | **出处**：{venue}{cat_part} | **发布**：{it.get('published_at', '-')} | **收录**：{it.get('ingested_at_bjt', now_bjt)} | **评分**：`{score}/5`"
            )
            auth_inst = format_authors_inst(it)
            if auth_inst:
                lines.append(f"- {auth_inst}")
            lines.append(f"- **链接**：{format_links(it)}" + (f" | **标签**：{tags}" if tags else ""))

            if it.get("one_liner"):
                lines.append(f"- **一句话简介**：{it['one_liner']}")
            if it.get("method_summary"):
                lines.append(f"- **内容概要**：{it['method_summary']}")
            elif it.get("abstract"):
                lines.append(f"- **原文摘要**：{it['abstract'][:450]}{'...' if len(it['abstract']) > 450 else ''}")

            if it.get("one_liner") and it.get("abstract"):
                lines.extend(
                    [
                        "",
                        "<details><summary>展开原文摘要</summary>",
                        "",
                        it["abstract"],
                        "",
                        "</details>",
                    ]
                )
            lines.append("")

    if errors:
        lines.extend(["## 本次数据源告警", ""])
        for err in errors:
            lines.append(f"- {err}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def render_catalog(seen: dict[str, Any], now_bjt: str) -> str:
    all_items = [
        it for it in seen.get("items", {}).values()
        if it.get("relevant", True) and it.get("summarized", False)
    ]
    all_items.sort(key=lambda x: (x.get("published_at", ""), x.get("score", 0)), reverse=True)

    counts = {k: 0 for k in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]}
    for it in all_items:
        t = it.get("topic", "net-obs")
        counts[t if t in counts else "net-obs"] += 1

    # Discover archive pages
    archive_pages = sorted(ARCHIVE_DIR.glob("*/*.md"), reverse=True)

    lines = [
        "# eBPF 论文与技术动态总目录",
        "",
        f"> 最后更新（北京时间）：**{now_bjt}** | 累计收录：**{len(all_items)}** 篇",
        "",
        "## 方向概览",
        "",
        "| 方向 | 收录数 | 覆盖范围 | 快速跳转 |",
        "| :--- | :---: | :--- | :--- |",
    ]
    for key in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]:
        name, desc = TOPIC_META[key]
        lines.append(f"| **{name}** | {counts[key]} | {desc} | [查看](#{key}) |")

    lines.extend(["", "## 按期归档", ""])
    if archive_pages:
        for p in archive_pages[:24]:
            rel = p.relative_to(ROOT).as_posix()
            lines.append(f"- [{p.stem}]({rel})")
    else:
        lines.append("- 暂无归档，等待首次定时抓取自动生成。")

    lines.extend(
        [
            "",
            "## 最新收录（Top 20）",
            "",
            "| 发布日期 | 标题与链接 | 方向 | 机构 / 出处 | 评分 | 简介 |",
            "| :---: | :--- | :---: | :--- | :---: | :--- |",
        ]
    )
    for it in all_items[:20]:
        t_name = TOPIC_META.get(it.get("topic", "net-obs"), ("其他", ""))[0]
        venue = it.get("venue") or it.get("source") or "-"
        insts = it.get("institutions") or []
        origin_str = f"{insts[0]} / {venue}" if (insts and insts[0] != venue) else venue
        brief = it.get("one_liner") or (it.get("abstract") or "")[:90]
        title_cell = f"[{escape_cell(it['title'])}]({it['url']})<br/>{format_links(it)}"
        lines.append(
            f"| {it.get('published_at', '-')} | {title_cell} | {t_name} | {escape_cell(origin_str)} | {it.get('score', 3)}/5 | {escape_cell(brief)} |"
        )

    for key in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]:
        name, desc = TOPIC_META[key]
        t_items = [it for it in all_items if it.get("topic", "net-obs") == key]
        lines.extend(
            [
                "",
                f"<a id=\"{key}\"></a>",
                f"## {name}（{len(t_items)}）",
                "",
                f"*{desc}*",
                "",
            ]
        )
        if not t_items:
            lines.append("- 暂无条目")
            continue
        lines.extend(
            [
                "| 发布日期 | 标题与链接 | 机构 / 出处 | 标签 | 简介 |",
                "| :---: | :--- | :--- | :--- | :--- |",
            ]
        )
        for it in t_items:
            venue = it.get("venue") or it.get("source") or "-"
            insts = it.get("institutions") or []
            origin_str = f"{insts[0]} / {venue}" if (insts and insts[0] != venue) else venue
            tags = " ".join(f"`{t}`" for t in (it.get("tags") or [])[:3])
            brief = it.get("one_liner") or (it.get("abstract") or "")[:90]
            title_cell = f"[{escape_cell(it['title'])}]({it['url']})<br/>{format_links(it)}"
            lines.append(
                f"| {it.get('published_at', '-')} | {title_cell} | {escape_cell(origin_str)} | {escape_cell(tags)} | {escape_cell(brief)} |"
            )

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize pending eBPF items and update archive/ + CATALOG.md.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--rebuild-catalog-only", action="store_true")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    gem_cfg = cfg.get("gemini", {})
    models = gem_cfg.get("models", ["gemini-3.8-flash", "gemini-3.5-flash-lite"])
    batch_size = int(gem_cfg.get("batch_size", 10))
    timeout = int(gem_cfg.get("timeout", 60))

    seen = load_seen()
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    now_dt = utc_now()
    now_bjt = format_bjt(now_dt)
    today_bjt = now_dt.astimezone(BJT).strftime("%Y-%m-%d")

    if args.rebuild_catalog_only:
        CATALOG_PATH.write_text(render_catalog(seen, now_bjt), encoding="utf-8")
        print(f"[INFO] Rebuilt {CATALOG_PATH.name}", flush=True)
        return 0

    pending = [it for it in items_map.values() if not it.get("summarized", False)]
    pending.sort(key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
    updates = [it for it in items_map.values() if it.get("venue_update_batch") == today_bjt]

    if not pending and not updates:
        if not CATALOG_PATH.exists():
            CATALOG_PATH.write_text(render_catalog(seen, now_bjt), encoding="utf-8")
        print("[INFO] No pending items to summarize.", flush=True)
        return 0

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model_used = ""
    overview = ""
    if api_key and pending:
        print(f"[INFO] Calling Gemini API for {len(pending)} items...", flush=True)
        model_used, overview = summarize_batch_with_gemini(pending, api_key, models, batch_size, timeout)
        if model_used:
            print(f"[INFO] Gemini summary completed with model: {model_used}", flush=True)
        else:
            print("[WARN] Gemini unavailable; falling back to rule metadata.", file=sys.stderr, flush=True)
    elif pending:
        print("[INFO] GEMINI_API_KEY not set; using rule metadata fallback.", flush=True)

    for it in pending:
        it["summarized"] = True
    for it in updates:
        it.pop("venue_update_batch", None)

    batch_date = pending[0].get("batch_date", today_bjt) if pending else today_bjt
    month_dir = ARCHIVE_DIR / batch_date[:7]
    month_dir.mkdir(parents=True, exist_ok=True)
    archive_file = month_dir / f"{batch_date}.md"

    # Include all items from the same batch_date so re-runs on the same day stay complete
    same_day_items = [it for it in items_map.values() if it.get("batch_date") == batch_date]
    page_md = render_archive_page(
        batch_date=batch_date,
        now_bjt=now_bjt,
        items=same_day_items,
        updates=updates,
        model_used=model_used,
        overview=overview,
        errors=seen.get("last_fetch_errors", []),
    )
    archive_file.write_text(page_md, encoding="utf-8")
    save_seen(seen)

    CATALOG_PATH.write_text(render_catalog(seen, now_bjt), encoding="utf-8")
    print(f"[INFO] Wrote {archive_file.relative_to(ROOT)} and updated {CATALOG_PATH.name}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
