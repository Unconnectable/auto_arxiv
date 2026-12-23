#!/usr/bin/env python3
"""Generate AI-Daily style Chinese eBPF reports (daily/<batch>.md + LATEST.md) and update README index.

- Pure Python 3.11+ standard library (zero pip dependencies).
- Automatically tries configured Gemini Free-Tier model IDs with fallback discovery.
- Gracefully falls back to rule-based metadata if GEMINI_API_KEY is unset or unavailable.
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
DAILY_DIR = ROOT / "daily"
LATEST_PATH = ROOT / "LATEST.md"
README_PATH = ROOT / "README.md"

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
    discovered: list[str] = []
    for m in data.get("models", []):
        methods = m.get("supportedGenerationMethods") or []
        name = (m.get("name") or "").removeprefix("models/")
        if "generateContent" in methods and "flash" in name.lower() and "image" not in name.lower() and "audio" not in name.lower():
            discovered.append(name)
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
) -> tuple[str, str, list[str]]:
    """Enrich items in-place via Gemini API; single-call fast path when len(items) <= batch_size."""
    model_used = ""
    overview = ""
    keywords: list[str] = []
    single_call = len(items) <= batch_size

    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        compact_input = [
            {
                "uid": it["uid"],
                "title": it["title"],
                "venue": it.get("venue") or it.get("source"),
                "kind": it.get("kind", "paper"),
                "published_at": it.get("published_at", ""),
                "abstract": (it.get("abstract") or "")[:750],
            }
            for it in chunk
        ]
        item_spec = (
            '- "uid": 原样返回输入中的 uid\n'
            '- "relevant": 布尔值，是否真正与 eBPF / XDP / 内核扩展 / 相关系统安全观测有关（排除无关缩写碰撞）\n'
            '- "topic": 严格按以下定义四选一：\n'
            '  * "ai-ebpf": 凡涉及 AI / LLM / GPU / CUDA / AI Agent 沙箱安全 / 智能体策略搜索 / 用 LLM 生成或验证 eBPF 的工作，优先归此类\n'
            '  * "kernel-ext": 非 AI 主导的内核子系统扩展（sched_ext / cache_ext / autonuma_ext / bpf_fault / io_uring / 内核存储与数据库）\n'
            '  * "verify-sec": eBPF Verifier / 形式化验证 / JIT 安全 / 溯源安全 / 恶意软件检测 / 故障注入 / TEE 隔离\n'
            '  * "net-obs": 网络（XDP / TC / 5G / DDoS / 报文调度）、可观测与插桩（Profiling / OTel / TLS 追踪）、DPU / Windows / Wasm\n'
            '- "score": 1 到 5 的整数（5=顶会重磅/里程碑，4=高价值值得精读，3=有参考价值，1-2=边缘）\n'
            '- "tags": 2 到 4 个简洁技术标签或新系统名（如 ["gpu_ext", "GPU", "struct_ops"]）\n'
            '- "one_liner": 不超过 45 字的一句话中文定位（说明解决什么问题）\n'
            '- "method_summary": 2 句以内的客观中文简介（说明核心方法与原文提到的主要结果）\n'
        )
        if single_call:
            prompt = (
                "你是系统软件与 eBPF 领域的技术编辑。请严格依据提供的标题、出处和摘要，不要编造原文未给出的数字。\n"
                "返回一个 JSON 对象，格式为：\n"
                '{"overview": "3 到 4 句客观简洁的中文导读，概括本期主要技术方向与代表系统", '
                '"highlights": ["3 到 6 个本期核心系统名或技术关键词"], '
                '"items": [ ...每条输入对应的对象... ]}\n'
                f"items 中每个对象必须包含：\n{item_spec}\n"
                f"输入数据：\n{json.dumps(compact_input, ensure_ascii=False)}"
            )
        else:
            prompt = (
                "你是系统软件与 eBPF 领域的技术编辑。请严格依据提供的标题、出处和摘要，不要编造原文未给出的数字。\n"
                f"返回一个 JSON 数组，每个元素必须包含：\n{item_spec}\n"
                f"输入数据：\n{json.dumps(compact_input, ensure_ascii=False)}"
            )

        result, used = call_gemini_json(prompt, api_key, models, timeout=timeout)
        if single_call and isinstance(result, dict):
            overview = str(result.get("overview", "")).strip()
            keywords = [str(x).strip() for x in (result.get("highlights") or []) if str(x).strip()][:6]
            entries = result.get("items")
        else:
            entries = result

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

    relevant_items = [it for it in items if it.get("relevant", True)]
    if model_used and relevant_items and not overview:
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
            overview = str(ov_res.get("overview", "")).strip()
            keywords = [str(x).strip() for x in (ov_res.get("highlights") or []) if str(x).strip()][:6]

    return model_used, overview, keywords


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
) -> str:
    relevant = [it for it in items if it.get("relevant", True)]
    relevant.sort(key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
    filtered_out = len(items) - len(relevant)

    readme_link = "./README.md" if is_latest else "../README.md"
    daily_link = f"./daily/{batch_id}.md" if is_latest else f"./{batch_id}.md"
    title = f"最新一期 eBPF 日报（{batch_id}）" if is_latest else f"eBPF 日报 — {batch_id}"

    lines = [
        f"# {title}",
        "",
        f"- **更新时间（北京时间）**：{now_bjt}",
        f"- **本期收录**：{len(relevant)} 篇" + (f"（已过滤无关条目 {filtered_out} 条）" if filtered_out else ""),
        f"- **正式发表更新**：{len(updates)} 篇",
        f"- **摘要模型**：`{model_used}`" if model_used else "- **摘要模型**：`规则元数据（未启用 AI 摘要）`",
        f"- **导航**：[返回日报主页]({readme_link})" + (f" · [本期永久归档]({daily_link})" if is_latest else " · [查看最新一期](../LATEST.md)"),
        "",
    ]

    if overview:
        lines.extend(["## 本期导读", "", overview, ""])
        if keywords:
            lines.extend(["**本期关键词**：" + " / ".join(f"`{k}`" for k in keywords), ""])

    if updates:
        lines.extend(["## 预印本正式发表更新", ""])
        for u in updates:
            lines.append(
                f"- [{u['title']}]({u['url']})：`{u.get('previous_venue', 'preprint')}` → **{u['venue']}**（{u.get('venue_updated_at', '')}）"
            )
        lines.append("")

    # Quick Top highlights table for fast scanning
    if relevant:
        lines.extend(
            [
                "## 本期速览",
                "",
                "| 评分 | 方向 | 标题 | 出处 / 机构 | 一句话简介 |",
                "| :---: | :---: | :--- | :--- | :--- |",
            ]
        )
        for it in relevant:
            t_name = TOPIC_META.get(it.get("topic", "net-obs"), ("其他", ""))[0]
            venue = it.get("venue") or it.get("source") or "-"
            insts = it.get("institutions") or []
            org = f"{insts[0]} / {venue}" if (insts and insts[0] != venue) else venue
            brief = (it.get("one_liner") or (it.get("abstract") or "")[:80]).replace("|", "\\|")
            t_esc = it["title"].replace("|", "\\|")
            lines.append(f"| `{it.get('score', 3)}/5` | {t_name} | [{t_esc}]({it['url']}) | {org.replace('|', '/')} | {brief} |")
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


def render_readme(seen: dict[str, Any], now_bjt: str) -> str:
    batches_meta: dict[str, dict[str, Any]] = seen.get("batches", {})
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    daily_files = sorted(DAILY_DIR.glob("*.md"), reverse=True)

    lines = [
        "# eBPF Paper Daily",
        "",
        "自动追踪 **eBPF** 领域学术论文、顶会录用与工程技术文章的开源日报（仅保留轻文本元数据、链接与中文简介，不存放 PDF 原文件）。",
        "",
        f"> 最后更新（北京时间）：**{now_bjt}** | [阅读最新一期日报（LATEST.md）](./LATEST.md)",
        "",
        "## 往期日报",
        "",
        "| 期号 / 日期 | 收录篇数 | 更新时间（北京时间） | 本期关键词 | 链接 |",
        "| :--- | :---: | :--- | :--- | :---: |",
    ]
    if daily_files:
        for f in daily_files:
            bid = f.stem
            day_rel = [
                it for it in items_map.values()
                if it.get("batch_date") == bid and it.get("relevant", True)
            ]
            meta = batches_meta.get(bid, {})
            ts = meta.get("updated_bjt") or next((it.get("ingested_at_bjt", "-") for it in day_rel if it.get("ingested_at_bjt")), "-")
            kws = meta.get("keywords") or []
            kw_str = " / ".join(f"`{k}`" for k in kws[:5]) if kws else "-"
            lines.append(f"| **{bid}** | {len(day_rel)} | {ts} | {kw_str} | [查看日报](./daily/{f.name}) |")
    else:
        lines.append("| - | 0 | 等待首次运行 | - | - |")

    lines.extend(
        [
            "",
            "## 追踪方向",
            "",
            "- **AI × eBPF**：GPU / `gpu_ext` / LLM 推理、AI Agent 安全沙箱与策略搜索、LLM 生成与验证 eBPF",
            "- **内核扩展**：`sched_ext`、`cache_ext`、`autonuma_ext`、`bpf_fault`、`io_uring`、内核存储与数据库",
            "- **验证与安全**：Verifier 形式化验证、JIT 安全、溯源安全、混沌故障注入、TEE 机密计算",
            "- **网络与可观测**：XDP / TC、持续 Profiling、OpenTelemetry、DPU、5G / 边缘 / Windows / Wasm",
            "",
            "## 自部署与历史回溯测试",
            "",
            "- **GitHub Secrets**（全部可选）：`GEMINI_API_KEY`（中文简介与分类）、`OPENALEX_API_KEY`（提升 OpenAlex 配额）、`GITEE_TOKEN` + `GITEE_REPO`（镜像同步）。",
            "- **按时间段批量回溯**：在 `radar/config.toml` 的 `[schedule]` 中填写 `months`（如 `[\"2026-01\", \"2026-02\", \"2026-03\"]`）或 `ranges`，推送一次即可在单次 CI 中全部抓完，已抓期号自动跳过。",
            "",
        ]
    )
    return "\n".join(lines)


def process_pending_batch(
    cfg: dict[str, Any],
    seen: dict[str, Any],
    batch_id: str,
    errors: list[str] | None = None,
) -> bool:
    """Summarize unsummarized items for a single batch_id and write daily/<batch_id>.md."""
    gem_cfg = cfg.get("gemini", {})
    models = gem_cfg.get("models", ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"])
    batch_size = int(gem_cfg.get("batch_size", 15))
    timeout = int(gem_cfg.get("timeout", 45))

    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    batches_meta: dict[str, dict[str, Any]] = seen.setdefault("batches", {})
    now_bjt = format_bjt(utc_now())

    pending = [
        it for it in items_map.values()
        if it.get("batch_date") == batch_id and not it.get("summarized", False)
    ]
    pending.sort(key=lambda x: (x.get("score", 0), x.get("published_at", "")), reverse=True)
    updates = [it for it in items_map.values() if it.get("venue_update_batch") == batch_id]

    if not pending and not updates:
        return False

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model_used = ""
    overview = ""
    keywords: list[str] = []
    if api_key and pending:
        print(f"[INFO] [{batch_id}] Calling Gemini API for {len(pending)} items...", flush=True)
        model_used, overview, keywords = summarize_batch_with_gemini(pending, api_key, models, batch_size, timeout)
        if model_used:
            print(f"[INFO] [{batch_id}] Gemini done with model: {model_used}", flush=True)
        else:
            print(f"[WARN] [{batch_id}] Gemini unavailable; using rule metadata fallback.", file=sys.stderr, flush=True)
    elif pending:
        print(f"[INFO] [{batch_id}] GEMINI_API_KEY not set; using rule metadata fallback.", flush=True)

    for it in pending:
        it["summarized"] = True
    for it in updates:
        it.pop("venue_update_batch", None)

    batches_meta[batch_id] = {
        "updated_bjt": now_bjt,
        "model": model_used,
        "overview": overview,
        "keywords": keywords,
    }

    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    batch_items = [it for it in items_map.values() if it.get("batch_date") == batch_id]
    daily_file = DAILY_DIR / f"{batch_id}.md"
    daily_file.write_text(
        render_daily_page(
            batch_id=batch_id,
            now_bjt=now_bjt,
            items=batch_items,
            updates=updates,
            model_used=model_used,
            overview=overview,
            keywords=keywords,
            errors=errors if errors is not None else seen.get("last_fetch_errors", []),
            is_latest=False,
        ),
        encoding="utf-8",
    )

    all_batch_ids = sorted({it.get("batch_date") for it in items_map.values() if it.get("batch_date")})
    latest_bid = all_batch_ids[-1] if all_batch_ids else batch_id
    if latest_bid == batch_id or not LATEST_PATH.exists():
        l_items = [it for it in items_map.values() if it.get("batch_date") == latest_bid]
        l_meta = batches_meta.get(latest_bid, {})
        LATEST_PATH.write_text(
            render_daily_page(
                batch_id=latest_bid,
                now_bjt=l_meta.get("updated_bjt", now_bjt),
                items=l_items,
                updates=updates if latest_bid == batch_id else [],
                model_used=l_meta.get("model", ""),
                overview=l_meta.get("overview", ""),
                keywords=l_meta.get("keywords", []),
                errors=(errors if errors is not None else seen.get("last_fetch_errors", [])) if latest_bid == batch_id else [],
                is_latest=True,
            ),
            encoding="utf-8",
        )
    print(f"[INFO] [{batch_id}] Wrote {daily_file.relative_to(ROOT)}", flush=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize pending eBPF items into AI-daily reports.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--rebuild-only", action="store_true")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    seen = load_seen()
    items_map: dict[str, dict[str, Any]] = seen.get("items", {})
    batches_meta: dict[str, dict[str, Any]] = seen.setdefault("batches", {})
    now_bjt = format_bjt(utc_now())
    DAILY_DIR.mkdir(parents=True, exist_ok=True)

    if args.rebuild_only:
        batch_ids = sorted({it.get("batch_date") for it in items_map.values() if it.get("batch_date")})
        for bid in batch_ids:
            day_items = [it for it in items_map.values() if it.get("batch_date") == bid]
            meta = batches_meta.get(bid, {})
            model_used = meta.get("model") or next((it.get("summary_model", "") for it in day_items if it.get("summary_model")), "")
            bjt_ts = meta.get("updated_bjt") or next((it.get("ingested_at_bjt", now_bjt) for it in day_items if it.get("ingested_at_bjt")), now_bjt)
            (DAILY_DIR / f"{bid}.md").write_text(
                render_daily_page(bid, bjt_ts, day_items, [], model_used, meta.get("overview", ""), meta.get("keywords", []), [], is_latest=False),
                encoding="utf-8",
            )
        if batch_ids:
            latest_bid = batch_ids[-1]
            day_items = [it for it in items_map.values() if it.get("batch_date") == latest_bid]
            meta = batches_meta.get(latest_bid, {})
            model_used = meta.get("model") or next((it.get("summary_model", "") for it in day_items if it.get("summary_model")), "")
            bjt_ts = meta.get("updated_bjt") or next((it.get("ingested_at_bjt", now_bjt) for it in day_items if it.get("ingested_at_bjt")), now_bjt)
            LATEST_PATH.write_text(
                render_daily_page(latest_bid, bjt_ts, day_items, [], model_used, meta.get("overview", ""), meta.get("keywords", []), [], is_latest=True),
                encoding="utf-8",
            )
        README_PATH.write_text(render_readme(seen, now_bjt), encoding="utf-8")
        print(f"[INFO] Rebuilt daily/ ({len(batch_ids)} reports), LATEST.md, and README.md", flush=True)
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
        README_PATH.write_text(render_readme(seen, now_bjt), encoding="utf-8")
        print(f"[INFO] Updated {README_PATH.name}", flush=True)
    else:
        print("[INFO] No pending items to summarize.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
