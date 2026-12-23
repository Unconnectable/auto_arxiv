#!/usr/bin/env python3
"""Generate AI-Daily style Chinese eBPF reports (daily/<batch>.md) and update README index.

- Pure Python 3.11+ standard library (zero pip dependencies).
- Automatically tries configured Gemini Free-Tier model IDs with fallback discovery.
- Gracefully falls back to rule-based metadata if GEMINI_API_KEY is unset or unavailable.
"""

from __future__ import annotations

import argparse
import json
import math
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

RADAR_DIR = Path(__file__).resolve().parent
if str(RADAR_DIR) not in sys.path:
    sys.path.insert(0, str(RADAR_DIR))

import fetch as fetch_mod  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "radar" / "config.toml"
SEEN_PATH = ROOT / "radar" / "seen.json"
DAILY_DIR = ROOT / "daily"
GUIDE_PATH = ROOT / "GUIDE.md"
README_PATH = ROOT / "README.md"

BJT = timezone(timedelta(hours=8))
CN_WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
VALID_TOPICS = {"ai-ebpf", "kernel-ext", "verify-sec", "net-obs"}

TOPIC_META = {
    "ai-ebpf": ("AI × eBPF", "AI 基础设施 (GPU / 推理 / RDMA), LLM Agent 安全沙箱与 AI 生成/验证 eBPF"),
    "kernel-ext": ("内核扩展", "sched_ext, cache_ext, autonuma_ext, bpf_fault, io_uring 与内核存储/数据库"),
    "verify-sec": ("验证与安全", "Verifier 形式化验证, JIT 安全, 混沌故障注入与 TEE 机密计算隔离"),
    "net-obs": ("网络与可观测", "XDP / TC, 持续 Profiling, OpenTelemetry, DPU 卸载, 5G / 边缘 / Windows / Wasm"),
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
    return {"version": 2, "items": {}, "batches": {}}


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
    skip_tokens = ("image", "audio", "omni", "live", "tts", "embedding", "vision")
    discovered: list[str] = []
    for m in data.get("models", []):
        methods = m.get("supportedGenerationMethods") or []
        name = (m.get("name") or "").removeprefix("models/")
        low = name.lower()
        if "generateContent" in methods and "flash" in low and not any(tok in low for tok in skip_tokens):
            discovered.append(name)
    discovered.sort(reverse=True)
    return discovered[:4]


ITEM_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "uid": {"type": "STRING"},
        "relevant": {"type": "BOOLEAN"},
        "topic": {"type": "STRING", "enum": ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]},
        "score": {"type": "INTEGER"},
        "tags": {"type": "ARRAY", "items": {"type": "STRING"}},
        "one_liner": {"type": "STRING"},
        "method_summary": {"type": "STRING"},
    },
    "required": ["uid", "relevant", "topic", "score", "tags", "one_liner", "method_summary"],
}

ITEMS_ARRAY_SCHEMA: dict[str, Any] = {
    "type": "ARRAY",
    "items": ITEM_SCHEMA,
}

OVERVIEW_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "overview": {"type": "STRING"},
        "highlights": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": ["overview", "highlights"],
}

_PREFERRED_MODEL: str = ""


def compact_abstract_for_llm(abstract: str, max_len: int = 1600) -> str:
    """Keep both opening motivation and closing implementation/evaluation details."""
    text = (abstract or "").strip()
    if len(text) <= max_len:
        return text
    head = max_len * 2 // 3
    tail = max_len - head - 5
    return f"{text[:head].rstrip()} ... {text[-tail:].lstrip()}"


def call_gemini_json(
    prompt: str,
    api_key: str,
    models: list[str],
    timeout: int = 45,
    response_schema: dict[str, Any] | None = None,
) -> tuple[Any | None, str, dict[str, int]]:
    global _PREFERRED_MODEL
    gen_cfg: dict[str, Any] = {
        "temperature": 0.2,
        "responseMimeType": "application/json",
    }
    if response_schema is not None:
        gen_cfg["responseSchema"] = response_schema

    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        }
    ).encode("utf-8")

    candidate_models = ([_PREFERRED_MODEL] if _PREFERRED_MODEL else []) + list(models)
    tried: set[str] = set()
    discovered_once = False
    usage_total = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

    idx = 0
    while idx < len(candidate_models):
        model = candidate_models[idx]
        idx += 1
        if not model or model in tried:
            continue
        tried.add(model)

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(3):
            usage_total["calls"] += 1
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
                um = body.get("usageMetadata") or {}
                usage_total["input_tokens"] += int(um.get("promptTokenCount") or 0)
                usage_total["output_tokens"] += int(um.get("candidatesTokenCount") or 0)
                parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S).strip()
                parsed = json.loads(text)
                _PREFERRED_MODEL = model
                return parsed, model, usage_total
            except urllib.error.HTTPError as err:
                err_body = err.read().decode("utf-8", "replace")[:240]
                if err.code == 404:
                    print(f"[WARN] Model {model} not available (404), skipping.", file=sys.stderr, flush=True)
                    if not discovered_once and idx >= len(candidate_models):
                        discovered_once = True
                        candidate_models.extend(discover_flash_models(api_key, timeout=15))
                    break
                if err.code == 429:
                    print(f"[WARN] Model {model} HTTP 429 (quota/rate limit), switching model.", file=sys.stderr, flush=True)
                    break
                if err.code in {500, 503} and attempt < 2:
                    wait = 5 * (attempt + 1)
                    print(f"[WARN] Model {model} HTTP {err.code}, retrying in {wait}s...", file=sys.stderr, flush=True)
                    time.sleep(wait)
                    continue
                print(f"[WARN] Model {model} failed HTTP {err.code}: {err_body}", file=sys.stderr, flush=True)
                break
            except Exception as err:  # noqa: BLE001
                if attempt == 0 and isinstance(err, json.JSONDecodeError):
                    print(f"[WARN] Model {model} JSON parse error ({err}), retrying once...", file=sys.stderr, flush=True)
                    time.sleep(2)
                    continue
                print(f"[WARN] Model {model} error: {err}", file=sys.stderr, flush=True)
                break

    return None, "", usage_total


def summarize_batch_with_gemini(
    items: list[dict[str, Any]],
    all_batch_items: list[dict[str, Any]],
    api_key: str,
    models: list[str],
    batch_size: int,
    timeout: int,
) -> tuple[str, str, list[str], dict[str, int]]:
    """Enrich pending items in-place via Gemini API and build batch overview strictly from displayable items."""
    model_used = ""
    overview = ""
    keywords: list[str] = []
    usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

    item_spec = (
        '- "uid": 原样返回输入中的 uid\n'
        '- "relevant": 布尔值. 输入条目已通过 eBPF/内核扩展关键词初筛; 凡将 eBPF / XDP / sched_ext / BPF-LSM 等作为核心机制, 底层实现组件或评测对象的系统, AI/GPU, 智能体沙箱, 网络, 安全, 存储或移动端论文一律标 true; 仅当明显属于非计算机缩写碰撞 (如带通滤波器/生物化学) 或与系统技术完全无关时才标 false\n'
        '- "topic": 严格按以下定义四选一:\n'
        '  * "ai-ebpf": 凡涉及 AI / LLM / GPU / CUDA / NCCL / AI Agent 沙箱与资源管控 / MCP 审计 / 智能体策略搜索 / 用 LLM 生成或验证 eBPF / 内核机器学习推理与协同的工作, 优先归此类\n'
        '  * "kernel-ext": 非 AI 主导的内核子系统扩展 (sched_ext / cache_ext / autonuma_ext / bpf_fault / 分层内存 / io_uring / 可编程 Socket I/O / 内核存储与数据库)\n'
        '  * "verify-sec": eBPF Verifier / 形式化验证 / JIT 安全 / BPF-LSM 访问控制 / 容器安全 / 入侵检测 / 溯源安全 / 恶意软件检测 / 故障注入 / TEE 隔离\n'
        '  * "net-obs": 网络 (XDP / TC / 5G / DDoS / 报文调度 / 负载均衡 / 云网络栈), 可观测与插桩 (Profiling / OTel / TLS 与系统追踪), DPU / Windows / Wasm\n'
        '- "score": 1 到 5 的整数 (5=顶会重磅/里程碑, 4=高价值值得精读, 3=有参考价值, 1-2=边缘)\n'
        '- "tags": 2 到 4 个简洁技术标签或新系统名 (如 ["gpu_ext", "GPU", "struct_ops"])\n'
        '- "one_liner": 不超过 45 字的一句话中文定位 (说明解决什么问题; 如摘要为空仅依据标题客观概括, 不要编造原文未给出的数字)\n'
        '- "method_summary": 2 句以内的客观中文简介 (说明核心方法与原文提到的主要结果; 如摘要为空可留空字符串)\n'
    )

    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        compact_input = [
            {
                "uid": it["uid"],
                "title": it["title"],
                "venue": it.get("venue") or it.get("source"),
                "kind": it.get("kind", "paper"),
                "published_at": it.get("published_at", ""),
                "abstract": compact_abstract_for_llm(it.get("abstract") or "", max_len=1600),
            }
            for it in chunk
        ]
        prompt = (
            "你是系统软件与 eBPF 领域的技术编辑. 请严格依据提供的标题, 出处和摘要, 不要编造原文未给出的数字.\n"
            f"返回一个 JSON 数组, 每个元素必须包含:\n{item_spec}\n"
            f"输入数据:\n{json.dumps(compact_input, ensure_ascii=False)}"
        )

        entries, used, u = call_gemini_json(
            prompt, api_key, models, timeout=timeout, response_schema=ITEMS_ARRAY_SCHEMA
        )
        for k in usage:
            usage[k] += u[k]

        if not isinstance(entries, list):
            continue
        model_used = used or model_used
        by_uid = {entry.get("uid"): entry for entry in entries if isinstance(entry, dict)}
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
            time.sleep(1.0)

    displayable = [it for it in all_batch_items if is_displayable_item(it)]
    if model_used and displayable:
        displayable.sort(key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
        brief_list = [
            {
                "title": it["title"],
                "topic": it["topic"],
                "venue": it.get("venue"),
                "one_liner": it.get("one_liner") or it.get("title"),
                "tags": it.get("tags", []),
            }
            for it in displayable[:30]
        ]
        ov_prompt = (
            "根据以下本期最终收录的 eBPF 相关论文与文章列表, 返回一个 JSON 对象: "
            '{"overview": "3 到 4 句客观简洁的中文导读, 仅概括列表中的代表方向与系统, 不要提及列表外的条目", '
            '"highlights": ["3 到 6 个列表中出现的核心系统名或技术术语"]}.\n'
            f"列表:\n{json.dumps(brief_list, ensure_ascii=False)}"
        )
        ov_res, _, u = call_gemini_json(
            ov_prompt, api_key, [model_used, *models], timeout=timeout, response_schema=OVERVIEW_SCHEMA
        )
        for k in usage:
            usage[k] += u[k]
        if isinstance(ov_res, dict):
            overview = str(ov_res.get("overview", "")).strip()
            keywords = [str(x).strip() for x in (ov_res.get("highlights") or []) if str(x).strip()][:6]

    return model_used, overview, keywords, usage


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


def format_level_badges(it: dict[str, Any]) -> str:
    """Build clean publication-level badges (CCF rank, publisher/carrier, status, score)."""
    badges: list[str] = []
    ccf = it.get("ccf_rank") or ""
    vtype = it.get("venue_type") or ""
    status = it.get("pub_status") or ""
    score = it.get("score", 3)

    if ccf:
        badges.append(f"`{ccf}`")
    if vtype:
        badges.append(f"`{vtype}`")
    if status and status not in vtype:
        badges.append(f"`{status}`")
    badges.append(f"`{score}/5`")
    return " · ".join(badges)


def format_duration(seconds: float | None) -> str:
    if seconds is None or seconds < 0:
        return "-"
    sec = max(1, int(round(seconds)))
    billed_min = max(1, math.ceil(sec / 60))
    if sec < 60:
        return f"{sec} 秒 (CI 计费约 {billed_min} 分钟)"
    m, s = divmod(sec, 60)
    return f"{m} 分 {s} 秒 (CI 计费约 {billed_min} 分钟)"


def is_excluded_item(it: dict[str, Any]) -> bool:
    if it.get("kind") == "artifact":
        return True
    return fetch_mod.is_excluded_artifact(
        title=it.get("title") or "",
        venue=it.get("venue") or "",
        doi=it.get("doi") or "",
        work_type=it.get("kind") or "",
    )


def is_displayable_item(it: dict[str, Any]) -> bool:
    if not it.get("relevant", True):
        return False
    if is_excluded_item(it):
        return False
    return True


def render_daily_page(
    batch_id: str,
    now_bjt: str,
    items: list[dict[str, Any]],
    updates: list[dict[str, Any]],
    model_used: str,
    overview: str,
    keywords: list[str],
    errors: list[str],
    is_latest: bool = False,
    ci_seconds: float | None = None,
    usage: dict[str, int] | None = None,
    include_abstract: bool = False,
) -> str:
    relevant = [it for it in items if is_displayable_item(it)]
    ccf_order = {"CCF-A": 3, "CCF-B": 2, "CCF-C": 1}
    relevant.sort(
        key=lambda x: (x.get("score", 0), ccf_order.get(x.get("ccf_rank", ""), 0), x.get("published_at", "")),
        reverse=True,
    )

    readme_link = "../README.md"
    guide_link = "../GUIDE.md"
    heading = "eBPF 领域研究与工程动态"

    meta_parts = [
        f"期次: `{batch_id}`",
        f"更新: {now_bjt}",
        f"收录 **{len(relevant)}** 篇",
        f"模型: `{model_used}`" if model_used else "模型: `规则元数据`",
    ]
    if ci_seconds is not None:
        meta_parts.append(f"耗时: {format_duration(ci_seconds)}")
    if usage and usage.get("calls"):
        meta_parts.append(
            f"Token: {usage.get('input_tokens', 0):,} 入 / {usage.get('output_tokens', 0):,} 出 ({usage['calls']} 次请求)"
        )

    nav_line = f"[返回日报主页]({readme_link}) · [级别与领域分类说明]({guide_link})"

    lines = [
        f"# {heading}",
        "",
        f"> {' · '.join(meta_parts)}",
        f"> {nav_line}",
        "",
    ]

    if overview:
        lines.extend(["## 本期导读", "", overview, ""])
        if keywords:
            lines.extend(["**关键词**: " + " / ".join(f"`{k}`" for k in keywords), ""])

    if updates:
        lines.extend(["## 往期初稿已正式发表", ""])
        for u in updates:
            ccf_tag = f" `{u['ccf_rank']}`" if u.get("ccf_rank") else ""
            orig_batch = u.get("batch_date") or ""
            prev_v = u.get("previous_venue") or "预印本"
            if orig_batch and orig_batch != batch_id:
                origin_note = f"之前在 [{orig_batch}](./{orig_batch}.md) 收录时还是 {prev_v} 初稿, 现已正式发表在 **{u['venue']}**{ccf_tag}."
            else:
                origin_note = f"原为 {prev_v} 初稿, 现已正式发表在 **{u['venue']}**{ccf_tag}."
            lines.append(f"- [{u['title']}]({u['url']}): {origin_note}")
        lines.append("")

    grouped: dict[str, list[dict[str, Any]]] = {}
    for it in relevant:
        grouped.setdefault(it.get("topic", "net-obs"), []).append(it)

    for topic_key in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]:
        t_items = grouped.get(topic_key, [])
        if not t_items:
            continue
        title_zh, desc_zh = TOPIC_META[topic_key]
        lines.extend(
            [
                "---",
                "",
                f"## {title_zh} ({len(t_items)})",
                "",
                f"*{desc_zh}*",
                "",
            ]
        )
        for idx, it in enumerate(t_items, 1):
            badges = format_level_badges(it)
            venue = it.get("venue") or it.get("source") or "-"
            cats = ", ".join(it.get("categories") or [])
            cat_part = f" (`{cats}`)" if cats else ""
            tags = " ".join(f"`{t}`" for t in (it.get("tags") or [])[:5])
            insts = [x for x in (it.get("institutions") or []) if x.strip().lower() != venue.strip().lower()]
            inst_part = f" · **机构**: {' / '.join(insts[:3])}" if insts else ""

            lines.append(f"### {idx}. [{it['title']}]({it['url']})")
            lines.append(f"- **级别**: {badges}")
            lines.append(f"- **出处**: {venue}{cat_part}{inst_part} · **发布**: {it.get('published_at', '-')}")
            authors = it.get("authors") or []
            if authors:
                author_str = ", ".join(authors[:5]) + (" et al." if len(authors) > 5 else "")
                lines.append(f"- **作者**: {author_str}")
            if it.get("comment"):
                lines.append(f"- **作者备注**: {it['comment']}")

            summary_text = ""
            ol = (it.get("one_liner") or "").strip()
            ms = (it.get("method_summary") or "").strip()
            if ol and ms:
                sep = " " if ol[-1] in ".。!！?？" else ". "
                summary_text = f"{ol}{sep}{ms}"
            elif ol:
                summary_text = ol
            elif it.get("abstract"):
                summary_text = f"{it['abstract'][:360]}{'...' if len(it['abstract']) > 360 else ''}"
            if summary_text:
                lines.append(f"- **简介**: {summary_text}")

            lines.append(f"- **链接**: {format_links(it)}" + (f" · **标签**: {tags}" if tags else ""))

            if include_abstract and it.get("one_liner") and it.get("abstract"):
                lines.extend(
                    [
                        "",
                        "<details><summary>展开英文原摘要</summary>",
                        "",
                        it["abstract"],
                        "",
                        "</details>",
                    ]
                )
            lines.append("")

    if errors:
        lines.extend(["---", "", "## 本次数据源告警", ""])
        for err in errors:
            lines.append(f"- {err}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_readme(seen: dict[str, Any], now_bjt: str, cfg: dict[str, Any] | None = None) -> str:
    batches_meta: dict[str, dict[str, Any]] = seen.get("batches", {})
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    ci_stats: dict[str, Any] = seen.get("ci_stats", {})
    cur_month = datetime.now(BJT).strftime("%Y-%m")
    month_stat = ci_stats.get(cur_month, {})
    daily_files = sorted(DAILY_DIR.glob("*.md"), reverse=True)

    ci_note = ""
    if month_stat:
        runs = month_stat.get("runs", 0)
        billed_min = month_stat.get("billed_minutes", 0)
        total_sec = month_stat.get("total_seconds", 0)
        ci_note = f" | 本月 CI 统计: 运行 **{runs}** 次, 耗时 **{total_sec}s** (计费约 **{billed_min} 分钟**)"

    lines = [
        "# eBPF Paper Daily",
        "",
        "自动追踪 **eBPF** 领域学术论文, 顶会录用与工程技术文章的开源日报 (仅保留轻文本元数据, 链接与中文简介, 不存放 PDF 原文件).",
        "",
        f"> 最后更新 (北京时间): **{now_bjt}**{ci_note} | [级别与领域分类说明 (GUIDE.md)](./GUIDE.md)",
        "",
        "## 往期日报",
        "",
        "| 期号 / 日期 | 收录篇数 | CI 耗时 | 更新时间 (北京时间) | 本期关键词 | 链接 |",
        "| :--- | :---: | :---: | :--- | :--- | :---: |",
    ]
    if daily_files:
        for f in daily_files:
            bid = f.stem
            day_rel = [
                it for it in items_map.values()
                if it.get("batch_date") == bid and is_displayable_item(it)
            ]
            meta = batches_meta.get(bid, {})
            ts = meta.get("updated_bjt") or next((it.get("ingested_at_bjt", "-") for it in day_rel if it.get("ingested_at_bjt")), "-")
            kws = meta.get("keywords") or []
            kw_str = " / ".join(f"`{k}`" for k in kws[:5]) if kws else "-"
            ci_s = meta.get("ci_seconds")
            ci_col = f"{int(round(ci_s))}s" if isinstance(ci_s, (int, float)) else "-"
            lines.append(f"| **{bid}** | {len(day_rel)} | {ci_col} | {ts} | {kw_str} | [查看日报](./daily/{f.name}) |")
    else:
        lines.append("| - | 0 | - | 等待首次运行 | - | - |")

    lines.extend(
        [
            "",
            "## 追踪方向与收录等级",
            "",
            "- **AI × eBPF**: GPU / `gpu_ext` / LLM 推理, AI Agent 安全沙箱与策略搜索, LLM 生成与验证 eBPF",
            "- **内核扩展**: `sched_ext`, `cache_ext`, `autonuma_ext`, `bpf_fault`, `io_uring`, 内核存储与数据库",
            "- **验证与安全**: Verifier 形式化验证, JIT 安全, 溯源安全, 混沌故障注入, TEE 机密计算",
            "- **网络与可观测**: XDP / TC, 持续 Profiling, OpenTelemetry, DPU, 5G / 边缘 / Windows / Wasm",
            "",
            "- **级别与评分**: 自动标识 `CCF-A / B / C`, `IEEE 期刊/会议`, `ACM 会议`, `USENIX 会议`, `已发表`, `已录用`, `arXiv 预印本`, `工程博客` 及 `1/5 ~ 5/5` 推荐分. 完整说明见 [GUIDE.md](./GUIDE.md), CCF 匹配清单可在 [radar/config.toml](./radar/config.toml) 中增删.",
            "",
            "## 自部署与按时间段回溯",
            "",
            "- **GitHub Secrets** (全部可选): `GEMINI_API_KEY` (中文简介与分类), `OPENALEX_API_KEY` (提升 OpenAlex 配额), `GITEE_TOKEN` + `GITEE_REPO` (镜像同步).",
            "- **定时与历史回溯**: 推荐每 7 天通过 `workflow_dispatch` (或启用 `.github/workflows/radar.yml` 中的 `schedule`) 定时更新一次, 默认回溯 14 天并自动去重; 如需回溯历史月份, 在 `radar/config.toml` 的 `[schedule]` 填入 `months` 或 `ranges`, 推上去后点一次 `Run workflow` 即可自动补齐 (已抓期号自动跳过).",
            "",
        ]
    )
    return "\n".join(lines)


def backfill_ccf_and_status(seen: dict[str, Any], cfg: dict[str, Any]) -> None:
    ccf_cfg = cfg.get("ccf", {})
    for it in seen.get("items", {}).values():
        if it.get("venue"):
            it["venue"] = fetch_mod.normalize_venue_name(it["venue"])
        if it.get("kind") == "paper" and not fetch_mod.is_formal_venue(it.get("venue")):
            it["kind"] = "preprint"
        existing_codes = [u for u in (it.get("code_urls") or []) if "zenodo.org" not in u.lower()]
        extra_codes = fetch_mod.extract_code_urls(it.get("comment", ""))
        merged_codes = list(dict.fromkeys([*existing_codes, *extra_codes]))[:3]
        it["code_urls"] = merged_codes
        if is_excluded_item(it):
            it["relevant"] = False
            it["summarized"] = True
        status, ccf, vtype = fetch_mod.classify_pub_status_and_ccf(it, ccf_cfg)
        it["pub_status"] = status
        it["ccf_rank"] = ccf
        it["venue_type"] = vtype


def rewrite_batch_file(
    seen: dict[str, Any],
    batch_id: str,
    fallback_bjt: str,
    include_abstract: bool = False,
) -> None:
    """Re-render a single existing daily/<batch_id>.md from seen.json."""
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    batches_meta: dict[str, dict[str, Any]] = seen.get("batches", {})
    day_items = [it for it in items_map.values() if it.get("batch_date") == batch_id]
    meta = batches_meta.get(batch_id, {})
    model_used = meta.get("model") or next((it.get("summary_model", "") for it in day_items if it.get("summary_model")), "")
    bjt_ts = meta.get("updated_bjt") or next((it.get("ingested_at_bjt", fallback_bjt) for it in day_items if it.get("ingested_at_bjt")), fallback_bjt)
    saved_updates = meta.get("venue_upgrades") or []
    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    (DAILY_DIR / f"{batch_id}.md").write_text(
        render_daily_page(
            batch_id=batch_id,
            now_bjt=bjt_ts,
            items=day_items,
            updates=saved_updates,
            model_used=model_used,
            overview=meta.get("overview", ""),
            keywords=meta.get("keywords", []),
            errors=[],
            is_latest=False,
            ci_seconds=meta.get("ci_seconds"),
            usage=meta.get("usage"),
            include_abstract=include_abstract,
        ),
        encoding="utf-8",
    )


def process_pending_batch(
    cfg: dict[str, Any],
    seen: dict[str, Any],
    batch_id: str,
    errors: list[str] | None = None,
    batch_start_ts: float | None = None,
) -> bool:
    """Summarize unsummarized items for a single batch_id and write daily/<batch_id>.md."""
    t0 = batch_start_ts if batch_start_ts is not None else time.time()
    gem_cfg = cfg.get("gemini", {})
    include_abstract = bool(cfg.get("general", {}).get("include_abstract", False))
    models = gem_cfg.get("models", ["gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.8-flash"])
    batch_size = int(gem_cfg.get("batch_size", 8))
    timeout = int(gem_cfg.get("timeout", 45))

    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    batches_meta: dict[str, dict[str, Any]] = seen.setdefault("batches", {})
    now_bjt = format_bjt(utc_now())

    backfill_ccf_and_status(seen, cfg)

    batch_items = [it for it in items_map.values() if it.get("batch_date") == batch_id]
    pending = [
        it for it in batch_items
        if not it.get("summarized", False) and not is_excluded_item(it)
    ]
    pending.sort(key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
    updates = [it for it in items_map.values() if it.get("venue_update_batch") == batch_id]

    if not pending and not updates:
        return False

    prev_meta = batches_meta.get(batch_id, {})
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model_used = prev_meta.get("model", "")
    overview = prev_meta.get("overview", "")
    keywords: list[str] = list(prev_meta.get("keywords") or [])
    usage: dict[str, int] = dict(prev_meta.get("usage") or {"calls": 0, "input_tokens": 0, "output_tokens": 0})

    if api_key and pending:
        print(f"[INFO] [{batch_id}] Calling Gemini API for {len(pending)} items...", flush=True)
        m_used, new_ov, new_kw, new_usage = summarize_batch_with_gemini(
            pending, batch_items, api_key, models, batch_size, timeout
        )
        if m_used:
            model_used = m_used
            overview = new_ov
            keywords = new_kw
            usage = new_usage
            print(
                f"[INFO] [{batch_id}] Gemini done ({model_used}) | calls={usage['calls']} in={usage['input_tokens']} out={usage['output_tokens']}",
                flush=True,
            )
            for it in pending:
                if it.get("summary_model"):
                    it["summarized"] = True
        else:
            print(f"[WARN] [{batch_id}] Gemini unavailable; using rule metadata fallback.", file=sys.stderr, flush=True)
            for it in pending:
                it["summarized"] = True
    elif pending:
        print(f"[INFO] [{batch_id}] GEMINI_API_KEY not set; using rule metadata fallback.", flush=True)
        for it in pending:
            it["summarized"] = True

    affected_old_batches: set[str] = set()
    upgrade_records: list[dict[str, Any]] = list(prev_meta.get("venue_upgrades") or [])
    seen_upg_urls = {r.get("url") for r in upgrade_records}
    for it in updates:
        old_bid = it.get("batch_date")
        if old_bid and old_bid != batch_id:
            affected_old_batches.add(old_bid)
        if it.get("url") not in seen_upg_urls:
            upgrade_records.append(
                {
                    "title": it["title"],
                    "url": it["url"],
                    "batch_date": old_bid or "",
                    "previous_venue": it.get("previous_venue") or "预印本",
                    "venue": it.get("venue") or "",
                    "ccf_rank": it.get("ccf_rank") or "",
                }
            )
            seen_upg_urls.add(it.get("url"))
        it.pop("venue_update_batch", None)

    elapsed = round(time.time() - t0, 1)
    batches_meta[batch_id] = {
        "updated_bjt": now_bjt,
        "model": model_used,
        "overview": overview,
        "keywords": keywords,
        "ci_seconds": elapsed,
        "usage": usage,
        "venue_upgrades": upgrade_records,
    }

    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    daily_file = DAILY_DIR / f"{batch_id}.md"
    daily_file.write_text(
        render_daily_page(
            batch_id=batch_id,
            now_bjt=now_bjt,
            items=batch_items,
            updates=upgrade_records,
            model_used=model_used,
            overview=overview,
            keywords=keywords,
            errors=errors if errors is not None else seen.get("last_fetch_errors", []),
            is_latest=False,
            ci_seconds=elapsed,
            usage=usage,
            include_abstract=include_abstract,
        ),
        encoding="utf-8",
    )

    for old_bid in sorted(affected_old_batches):
        rewrite_batch_file(seen, old_bid, now_bjt, include_abstract=include_abstract)
        print(f"[INFO] [{batch_id}] Refreshed upgraded venue in daily/{old_bid}.md", flush=True)

    print(f"[INFO] [{batch_id}] Wrote {daily_file.relative_to(ROOT)} ({elapsed}s)", flush=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize pending eBPF items into AI-daily reports.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--rebuild-only", action="store_true")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    include_abstract = bool(cfg.get("general", {}).get("include_abstract", False))
    seen = load_seen()
    backfill_ccf_and_status(seen, cfg)
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    batches_meta: dict[str, dict[str, Any]] = seen.setdefault("batches", {})
    now_bjt = format_bjt(utc_now())
    DAILY_DIR.mkdir(parents=True, exist_ok=True)

    if args.rebuild_only:
        batch_ids = sorted({it.get("batch_date") for it in items_map.values() if it.get("batch_date")})
        for bid in batch_ids:
            rewrite_batch_file(seen, bid, now_bjt, include_abstract=include_abstract)
        save_seen(seen)
        README_PATH.write_text(render_readme(seen, now_bjt, cfg=cfg), encoding="utf-8")
        print(f"[INFO] Rebuilt daily/ ({len(batch_ids)} reports) and README.md", flush=True)
        return 0

    pending_batches = sorted({
        it.get("batch_date") for it in items_map.values()
        if it.get("batch_date") and not it.get("summarized", False)
    })
    changed = False
    for bid in pending_batches:
        if process_pending_batch(cfg, seen, bid):
            changed = True
    if changed:
        save_seen(seen)
        README_PATH.write_text(render_readme(seen, now_bjt, cfg=cfg), encoding="utf-8")
        print(f"[INFO] Updated {README_PATH.name}", flush=True)
    else:
        print("[INFO] No pending items to summarize.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
