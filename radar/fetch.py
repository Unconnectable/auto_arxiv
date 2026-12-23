#!/usr/bin/env python3
"""Cloud-friendly, zero-dependency eBPF paper & blog fetcher (Scheme B).

Fetches new eBPF items from arXiv, OpenAlex, and configured RSS/Atom feeds,
performs two-level deduplication (canonical UID + normalized title) with
preprint-to-venue upgrade detection, pre-buckets items into 4 eBPF tracks,
and writes raw batches into inbox/ for local Antigravity (AGY) summarization.
"""

from __future__ import annotations

import argparse
import email.utils
import html
import json
import os
import re
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "radar" / "config.toml"
SEEN_PATH = ROOT / "radar" / "seen.json"
INBOX_DIR = ROOT / "inbox"

BJT = timezone(timedelta(hours=8))
USER_AGENT = "ebpf-radar/1.0 (+https://github.com/Unconnectable/auto_arxiv)"
PREPRINT_VENUES = {"", "arxiv", "arxiv (cornell university)", "preprint", "biorxiv", "medrxiv"}

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
ARXIV_ID_RE = re.compile(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5}|[a-z\-]+/[0-9]{7})(?:v\d+)?", re.I)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_text(raw: str | None, max_len: int = 0) -> str:
    if not raw:
        return ""
    text = html.unescape(TAG_RE.sub(" ", raw))
    text = WS_RE.sub(" ", text).strip()
    if max_len > 0 and len(text) > max_len:
        return text[: max_len - 3].rstrip() + "..."
    return text


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def normalize_doi(doi: str | None) -> str:
    if not doi:
        return ""
    doi = doi.strip()
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.I)
    return doi.lower().strip()


def extract_arxiv_base(url_or_id: str | None) -> str:
    if not url_or_id:
        return ""
    m = ARXIV_ID_RE.search(url_or_id)
    return m.group(1).lower() if m else ""


def canonical_uid(doi: str, arxiv_base: str, url: str) -> str:
    if doi:
        return f"doi:{doi}"
    if arxiv_base:
        return f"arxiv:{arxiv_base}"
    norm_url = url.strip().rstrip("/")
    return f"url:{norm_url}"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    if not raw:
        return None
    # YYYY-MM-DD
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        try:
            return datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    # ISO 8601
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass
    # RFC 2822 (RSS pubDate)
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def http_get(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 1,
) -> bytes:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=req_headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as err:
            last_err = err
            if err.code not in {429, 500, 502, 503, 504} or attempt == retries:
                raise
            time.sleep(2 * (attempt + 1))
        except Exception as err:  # noqa: BLE001
            last_err = err
            if attempt == retries:
                raise
            time.sleep(2 * (attempt + 1))
    assert last_err is not None
    raise last_err


def load_seen() -> dict[str, Any]:
    if SEEN_PATH.exists():
        data = json.loads(SEEN_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("items"), dict):
            return data
    return {"version": 1, "items": {}}


def save_seen(seen: dict[str, Any]) -> None:
    SEEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    SEEN_PATH.write_text(
        json.dumps(seen, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def reconstruct_openalex_abstract(inv_index: dict[str, list[int]] | None) -> str:
    if not inv_index or not isinstance(inv_index, dict):
        return ""
    pos_to_word: dict[int, str] = {}
    for word, positions in inv_index.items():
        for pos in positions:
            pos_to_word[pos] = word
    if not pos_to_word:
        return ""
    words = [pos_to_word[i] for i in sorted(pos_to_word)]
    return clean_text(" ".join(words))


def fetch_arxiv(cfg: dict[str, Any], cutoff: datetime, max_override: int | None) -> tuple[list[dict[str, Any]], str | None]:
    if not cfg.get("enabled", True):
        return [], None
    queries = [q.strip() for q in cfg.get("queries", []) if q.strip()]
    if not queries:
        return [], None
    max_results = max_override or int(cfg.get("max_results", 40))
    timeout = int(cfg.get("timeout", 30))

    search_query = " OR ".join(queries)
    params = urllib.parse.urlencode(
        {
            "search_query": f"({search_query})",
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": max_results,
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    try:
        raw = http_get(url, timeout=timeout)
        root = ET.fromstring(raw)
    except Exception as err:  # noqa: BLE001
        return [], f"arXiv fetch failed: {err}"

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    items: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        entry_id = clean_text(entry.findtext("atom:id", "", ns))
        title = clean_text(entry.findtext("atom:title", "", ns))
        pub_dt = parse_dt(entry.findtext("atom:published", "", ns))
        if not entry_id or not title or not pub_dt or pub_dt < cutoff:
            continue

        arxiv_base = extract_arxiv_base(entry_id)
        abs_url = f"https://arxiv.org/abs/{arxiv_base}" if arxiv_base else entry_id
        pdf_url = f"https://arxiv.org/pdf/{arxiv_base}.pdf" if arxiv_base else ""
        for link in entry.findall("atom:link", ns):
            if link.attrib.get("title") == "pdf" and link.attrib.get("href"):
                pdf_url = link.attrib["href"]
                break

        doi = ""
        for child in entry:
            if local_name(child.tag) == "doi" and child.text:
                doi = normalize_doi(child.text)
                break

        authors = [
            clean_text(a.findtext("atom:name", "", ns))
            for a in entry.findall("atom:author", ns)
        ]
        authors = [a for a in authors if a]
        cats = [c.attrib.get("term", "") for c in entry.findall("atom:category", ns) if c.attrib.get("term")]
        summary = clean_text(entry.findtext("atom:summary", "", ns))

        items.append(
            {
                "uid": canonical_uid(doi, arxiv_base, abs_url),
                "doi": doi,
                "arxiv_id": arxiv_base,
                "title": title,
                "title_norm": normalize_title(title),
                "authors": authors[:8],
                "published_at": pub_dt.strftime("%Y-%m-%d"),
                "source": "arXiv",
                "venue": "arXiv",
                "kind": "paper",
                "categories": cats[:4],
                "url": abs_url,
                "pdf_url": pdf_url,
                "abstract": summary,
                "require_anchor": True,
            }
        )
    return items, None


def fetch_openalex(cfg: dict[str, Any], cutoff: datetime, max_override: int | None) -> tuple[list[dict[str, Any]], str | None]:
    if not cfg.get("enabled", True):
        return [], None
    search_terms = [s.strip() for s in cfg.get("search_terms", []) if s.strip()]
    if not search_terms:
        return [], None
    per_page = max_override or int(cfg.get("per_page", 25))
    timeout = int(cfg.get("timeout", 25))
    api_key = os.environ.get("OPENALEX_API_KEY", "").strip()
    mailto = os.environ.get("OPENALEX_MAILTO", "").strip()

    from_date = cutoff.strftime("%Y-%m-%d")
    items: list[dict[str, Any]] = []
    errors: list[str] = []

    for term in search_terms:
        params: dict[str, Any] = {
            "search": term,
            "filter": f"from_publication_date:{from_date}",
            "sort": "publication_date:desc",
            "per-page": per_page,
            "select": "id,doi,title,publication_date,primary_location,best_oa_location,open_access,authorships,abstract_inverted_index,ids",
        }
        if api_key:
            params["api_key"] = api_key
        if mailto:
            params["mailto"] = mailto
        url = f"https://api.openalex.org/works?{urllib.parse.urlencode(params)}"
        headers = {"User-Agent": f"{USER_AGENT} (mailto:{mailto})" if mailto else USER_AGENT}
        try:
            raw = http_get(url, headers=headers, timeout=timeout)
            payload = json.loads(raw.decode("utf-8"))
        except Exception as err:  # noqa: BLE001
            errors.append(f"OpenAlex({term}) failed: {err}")
            continue

        for work in payload.get("results", []):
            title = clean_text(work.get("title"))
            pub_str = work.get("publication_date") or ""
            pub_dt = parse_dt(pub_str)
            if not title or not pub_dt or pub_dt < cutoff:
                continue

            doi = normalize_doi(work.get("doi"))
            prim = work.get("primary_location") or {}
            source_obj = prim.get("source") or {}
            venue = clean_text(source_obj.get("display_name")) or "OpenAlex"
            landing = prim.get("landing_page_url") or ""
            oa_best = work.get("best_oa_location") or {}
            pdf_url = oa_best.get("pdf_url") or (work.get("open_access") or {}).get("oa_url") or ""
            arxiv_base = extract_arxiv_base(landing) or extract_arxiv_base(pdf_url)
            work_url = (f"https://doi.org/{doi}" if doi else "") or landing or work.get("id", "")

            authors = []
            for auth in (work.get("authorships") or [])[:8]:
                name = clean_text((auth.get("author") or {}).get("display_name"))
                if name:
                    authors.append(name)

            abstract = reconstruct_openalex_abstract(work.get("abstract_inverted_index"))
            items.append(
                {
                    "uid": canonical_uid(doi, arxiv_base, work_url),
                    "doi": doi,
                    "arxiv_id": arxiv_base,
                    "title": title,
                    "title_norm": normalize_title(title),
                    "authors": authors,
                    "published_at": pub_dt.strftime("%Y-%m-%d"),
                    "source": "OpenAlex",
                    "venue": venue,
                    "kind": "paper",
                    "categories": [],
                    "url": work_url,
                    "pdf_url": pdf_url,
                    "abstract": abstract,
                    "require_anchor": True,
                }
            )

    err_msg = "; ".join(errors) if errors else None
    return items, err_msg


def fetch_rss_feed(feed_cfg: dict[str, Any], cutoff: datetime, max_override: int | None) -> tuple[list[dict[str, Any]], str | None]:
    name = feed_cfg.get("name", "RSS")
    url = feed_cfg.get("url", "").strip()
    if not feed_cfg.get("enabled", True) or not url:
        return [], None
    timeout = int(feed_cfg.get("timeout", 20))
    max_items = max_override or int(feed_cfg.get("max_items", 20))
    require_anchor = bool(feed_cfg.get("require_anchor", True))
    kind = feed_cfg.get("kind", "blog")

    try:
        raw = http_get(url, timeout=timeout)
        root = ET.fromstring(raw)
    except Exception as err:  # noqa: BLE001
        return [], f"RSS({name}) failed: {err}"

    root_tag = local_name(root.tag).lower()
    entries: list[ET.Element] = []
    if root_tag == "rss":
        channel = next((c for c in root if local_name(c.tag) == "channel"), None)
        if channel is not None:
            entries = [c for c in channel if local_name(c.tag) == "item"]
    elif root_tag == "feed":
        entries = [c for c in root if local_name(c.tag) == "entry"]
    else:
        entries = [el for el in root.iter() if local_name(el.tag) in {"item", "entry"}]

    items: list[dict[str, Any]] = []
    for entry in entries[:max_items]:
        title = ""
        link = ""
        pub_raw = ""
        summary = ""
        authors: list[str] = []

        for child in entry:
            tag = local_name(child.tag).lower()
            if tag == "title" and not title:
                title = clean_text(child.text)
            elif tag == "link":
                href = child.attrib.get("href", "").strip()
                rel = child.attrib.get("rel", "alternate")
                if href and (rel == "alternate" or not link):
                    link = href
                elif child.text and not link:
                    link = child.text.strip()
            elif tag in {"pubdate", "published", "date", "updated"} and not pub_raw:
                pub_raw = (child.text or "").strip()
            elif tag in {"description", "summary", "encoded", "content"} and len(clean_text(child.text)) > len(summary):
                summary = clean_text(child.text, max_len=1200)
            elif tag in {"author", "creator"}:
                if child.text and child.text.strip():
                    authors.append(clean_text(child.text))
                else:
                    for sub in child:
                        if local_name(sub.tag).lower() == "name" and sub.text:
                            authors.append(clean_text(sub.text))

        pub_dt = parse_dt(pub_raw)
        if not title or not link or not pub_dt or pub_dt < cutoff:
            continue

        items.append(
            {
                "uid": canonical_uid("", "", link),
                "doi": "",
                "arxiv_id": "",
                "title": title,
                "title_norm": normalize_title(title),
                "authors": authors[:5],
                "published_at": pub_dt.strftime("%Y-%m-%d"),
                "source": name,
                "venue": name,
                "kind": kind,
                "categories": [],
                "url": link,
                "pdf_url": "",
                "abstract": summary,
                "require_anchor": require_anchor,
            }
        )
    return items, None


def compile_term_pattern(terms: list[str]) -> re.Pattern[str] | None:
    cleaned = [t.strip() for t in terms if t.strip()]
    if not cleaned:
        return None
    parts = [r"\b" + re.escape(t) + r"\b" for t in cleaned]
    return re.compile("|".join(parts), re.I)


def matches_filters(
    item: dict[str, Any],
    anchor_re: re.Pattern[str] | None,
    exclude_re: re.Pattern[str] | None,
) -> bool:
    haystack = f"{item['title']} {item['abstract']}"
    if exclude_re and exclude_re.search(haystack):
        return False
    if item.get("require_anchor", True):
        if not anchor_re or not anchor_re.search(haystack):
            return False
    return True


def pre_bucket_and_score(
    item: dict[str, Any],
    buckets: dict[str, list[str]],
    top_venues: list[str],
) -> None:
    haystack = f"{item['title']} {item['abstract']}".lower()
    best_bucket = "general"
    best_hits: list[str] = []
    priority = ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]

    for bucket_name in priority:
        kws = buckets.get(bucket_name, [])
        hits = []
        for kw in kws:
            if re.search(r"\b" + re.escape(kw.lower()) + r"\b", haystack):
                hits.append(kw)
        if len(hits) > len(best_hits):
            best_bucket = bucket_name
            best_hits = hits

    score = 2.0
    venue_lower = (item.get("venue") or "").lower()
    if any(v.lower() in venue_lower for v in top_venues):
        score += 1.5
    if best_bucket in {"ai-ebpf", "kernel-ext"}:
        score += 0.5
    if len(best_hits) >= 2:
        score += 0.5
    if item.get("pdf_url") or len(item.get("abstract", "")) >= 150:
        score += 0.5

    item["suggested_bucket"] = best_bucket
    item["matched_keywords"] = best_hits[:6]
    item["rule_score"] = min(5.0, round(score, 1))


def is_formal_venue(venue: str | None) -> bool:
    if not venue:
        return False
    low = venue.strip().lower()
    if low in PREPRINT_VENUES:
        return False
    if "arxiv" in low or "preprint" in low or "openalex" == low:
        return False
    return True


def merge_in_batch(existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    """Merge metadata when two sources return the same paper in one run."""
    merged = dict(existing)
    if not merged.get("doi") and incoming.get("doi"):
        merged["doi"] = incoming["doi"]
        merged["uid"] = canonical_uid(merged["doi"], merged.get("arxiv_id", ""), merged["url"])
    if not merged.get("arxiv_id") and incoming.get("arxiv_id"):
        merged["arxiv_id"] = incoming["arxiv_id"]
    if not merged.get("pdf_url") and incoming.get("pdf_url"):
        merged["pdf_url"] = incoming["pdf_url"]
    if len(incoming.get("abstract", "")) > len(merged.get("abstract", "")):
        merged["abstract"] = incoming["abstract"]
    if not merged.get("authors") and incoming.get("authors"):
        merged["authors"] = incoming["authors"]
    if is_formal_venue(incoming.get("venue")) and not is_formal_venue(merged.get("venue")):
        merged["venue"] = incoming["venue"]
    return merged


def render_inbox_markdown(batch: dict[str, Any]) -> str:
    bucket_titles = {
        "ai-ebpf": "AI × eBPF（AI Infra / Agent 安全 / AI for eBPF）",
        "kernel-ext": "内核扩展（sched_ext / cache_ext / bpf_fault / 存储）",
        "verify-sec": "验证与安全（Verifier / JIT / 混沌 / TEE）",
        "net-obs": "网络与可观测（XDP / Profiling / OTel / DPU / 边缘）",
        "general": "其他 eBPF 动态",
    }
    lines = [
        f"# eBPF Radar Raw Inbox — {batch['batch_id']}",
        "",
        f"- 抓取时间（UTC）：`{batch['fetched_at']}`",
        f"- 回溯窗口：`{batch['days']} 天`",
        f"- 状态：`{batch['status']}`",
        f"- 新增条目：**{len(batch['items'])}** | 正式发表/出处更新：**{len(batch['updates'])}**",
        "",
        "> 提示：这是 GitHub Actions 抓取的原始原料，直接用 AGY 对本目录说「总结未读论文」即可生成中文精炼周报。",
        "",
    ]

    if batch.get("source_errors"):
        lines.append("## 抓取告警")
        for err in batch["source_errors"]:
            lines.append(f"- {err}")
        lines.append("")

    if batch.get("updates"):
        lines.append("## 预印本正式发表 / 出处更新")
        for upd in batch["updates"]:
            lines.append(
                f"- [{upd['title']}]({upd['url']}) — `{upd['old_venue']}` → **{upd['new_venue']}** ({upd['updated_at']})"
            )
        lines.append("")

    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in batch["items"]:
        grouped.setdefault(item.get("suggested_bucket", "general"), []).append(item)

    for bucket_key in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs", "general"]:
        bucket_items = grouped.get(bucket_key, [])
        if not bucket_items:
            continue
        lines.append(f"## {bucket_titles[bucket_key]} ({len(bucket_items)})")
        lines.append("")
        for idx, it in enumerate(bucket_items, 1):
            authors = ", ".join(it.get("authors", [])[:5])
            if len(it.get("authors", [])) > 5:
                authors += " et al."
            pdf_part = f" | [PDF]({it['pdf_url']})" if it.get("pdf_url") else ""
            kws = ", ".join(it.get("matched_keywords", []))
            kw_part = f" | 命中词: `{kws}`" if kws else ""
            lines.append(f"### {idx}. [{it['title']}]({it['url']})")
            lines.append(
                f"- **出处**: {it.get('venue') or it.get('source')} | **日期**: {it['published_at']} | **规则分**: {it.get('rule_score', 2.0)}{pdf_part}{kw_part}"
            )
            if authors:
                lines.append(f"- **作者**: {authors}")
            if it.get("abstract"):
                lines.append(f"- **摘要**: {clean_text(it['abstract'], max_len=900)}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_inbox_batch(
    batch_id: str,
    days: int,
    new_items: list[dict[str, Any]],
    updates: list[dict[str, Any]],
    source_errors: list[str],
) -> tuple[Path, Path]:
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    json_path = INBOX_DIR / f"{batch_id}.json"
    md_path = INBOX_DIR / f"{batch_id}.md"

    existing_items: list[dict[str, Any]] = []
    existing_updates: list[dict[str, Any]] = []
    if json_path.exists():
        old = json.loads(json_path.read_text(encoding="utf-8"))
        existing_items = old.get("items", [])
        existing_updates = old.get("updates", [])

    seen_uids = {it["uid"] for it in existing_items}
    merged_items = list(existing_items)
    for it in new_items:
        if it["uid"] not in seen_uids:
            merged_items.append(it)
            seen_uids.add(it["uid"])

    merged_items.sort(key=lambda x: (x.get("rule_score", 0), x.get("published_at", "")), reverse=True)

    seen_upd = {(u["uid"], u["new_venue"]) for u in existing_updates}
    merged_updates = list(existing_updates)
    for u in updates:
        key = (u["uid"], u["new_venue"])
        if key not in seen_upd:
            merged_updates.append(u)
            seen_upd.add(key)

    batch = {
        "batch_id": batch_id,
        "fetched_at": iso_utc(utc_now()),
        "days": days,
        "status": "unread",
        "items": merged_items,
        "updates": merged_updates,
        "source_errors": source_errors,
    }
    json_path.write_text(json.dumps(batch, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_inbox_markdown(batch), encoding="utf-8")
    return json_path, md_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch latest eBPF papers and engineering articles.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to config.toml")
    parser.add_argument("--days", type=int, default=None, help="Lookback window in days")
    parser.add_argument("--max-per-source", type=int, default=None, help="Override max items per source")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and print stats without writing files")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    general = cfg.get("general", {})
    days = args.days if args.days is not None else int(general.get("default_days", 8))
    cutoff = utc_now() - timedelta(days=days)

    anchor_re = compile_term_pattern(general.get("anchor_terms", []))
    exclude_re = compile_term_pattern(general.get("exclude_terms", []))
    buckets: dict[str, list[str]] = cfg.get("buckets", {})
    top_venues: list[str] = general.get("top_venues", [])

    raw_items: list[dict[str, Any]] = []
    source_errors: list[str] = []

    tasks: list[tuple[str, Any]] = [
        ("arXiv", lambda: fetch_arxiv(cfg.get("arxiv", {}), cutoff, args.max_per_source)),
        ("OpenAlex", lambda: fetch_openalex(cfg.get("openalex", {}), cutoff, args.max_per_source)),
    ]
    for feed_cfg in cfg.get("rss", []):
        feed_name = f"RSS({feed_cfg.get('name', 'unnamed')})"
        tasks.append((feed_name, lambda fc=feed_cfg: fetch_rss_feed(fc, cutoff, args.max_per_source)))

    with ThreadPoolExecutor(max_workers=min(8, len(tasks))) as pool:
        future_map = {pool.submit(fn): name for name, fn in tasks}
        for future in as_completed(future_map):
            name = future_map[future]
            try:
                items, err = future.result()
            except Exception as exc:  # noqa: BLE001
                items, err = [], f"{name} unexpected error: {exc}"
            raw_items.extend(items)
            if err:
                source_errors.append(err)
                print(f"[WARN] {err}", file=sys.stderr, flush=True)
            else:
                print(f"[INFO] {name}: {len(items)} raw items", flush=True)

    # Filter & merge duplicates within this batch
    batch_by_uid: dict[str, dict[str, Any]] = {}
    batch_title_to_uid: dict[str, str] = {}
    for it in raw_items:
        if not matches_filters(it, anchor_re, exclude_re):
            continue
        it.pop("require_anchor", None)
        uid = it["uid"]
        tnorm = it["title_norm"]
        target_uid = uid if uid in batch_by_uid else batch_title_to_uid.get(tnorm)
        if target_uid:
            merged = merge_in_batch(batch_by_uid[target_uid], it)
            if merged["uid"] != target_uid:
                del batch_by_uid[target_uid]
                target_uid = merged["uid"]
            batch_by_uid[target_uid] = merged
            batch_title_to_uid[tnorm] = target_uid
        else:
            batch_by_uid[uid] = it
            if tnorm:
                batch_title_to_uid[tnorm] = uid

    # Two-level dedup against seen.json + venue upgrade detection
    seen = load_seen()
    seen_items: dict[str, dict[str, Any]] = seen["items"]
    seen_title_to_uid = {
        rec.get("title_norm", ""): uid
        for uid, rec in seen_items.items()
        if rec.get("title_norm")
    }

    now_iso = iso_utc(utc_now())
    new_items: list[dict[str, Any]] = []
    updates: list[dict[str, Any]] = []

    for it in batch_by_uid.values():
        pre_bucket_and_score(it, buckets, top_venues)
        existing_uid = it["uid"] if it["uid"] in seen_items else seen_title_to_uid.get(it["title_norm"])
        if existing_uid:
            old_rec = seen_items[existing_uid]
            if is_formal_venue(it.get("venue")) and not is_formal_venue(old_rec.get("venue")):
                old_venue = old_rec.get("venue") or old_rec.get("source") or "preprint"
                old_rec["venue"] = it["venue"]
                if it.get("doi") and not old_rec.get("doi"):
                    old_rec["doi"] = it["doi"]
                old_rec["venue_updated_at"] = now_iso
                old_rec["update_emailed_at"] = None
                updates.append(
                    {
                        "uid": existing_uid,
                        "title": old_rec["title"],
                        "url": it["url"] or old_rec["url"],
                        "old_venue": old_venue,
                        "new_venue": it["venue"],
                        "updated_at": now_iso[:10],
                    }
                )
            continue

        it["ingested_at"] = now_iso
        new_items.append(it)
        seen_items[it["uid"]] = {
            "uid": it["uid"],
            "doi": it["doi"],
            "arxiv_id": it["arxiv_id"],
            "title": it["title"],
            "title_norm": it["title_norm"],
            "authors": it["authors"],
            "published_at": it["published_at"],
            "ingested_at": now_iso,
            "source": it["source"],
            "venue": it["venue"],
            "kind": it["kind"],
            "url": it["url"],
            "pdf_url": it["pdf_url"],
            "abstract": clean_text(it["abstract"], max_len=600),
            "suggested_bucket": it["suggested_bucket"],
            "matched_keywords": it["matched_keywords"],
            "rule_score": it["rule_score"],
            "emailed_at": None,
        }
        if it["title_norm"]:
            seen_title_to_uid[it["title_norm"]] = it["uid"]

    new_items.sort(key=lambda x: (x.get("rule_score", 0), x.get("published_at", "")), reverse=True)
    print(f"[INFO] Filtered unique: {len(batch_by_uid)} | New: {len(new_items)} | Venue updates: {len(updates)}")

    if args.dry_run:
        for i, it in enumerate(new_items[:15], 1):
            print(f"  {i:2d}. [{it['suggested_bucket']}] ({it['rule_score']}) {it['published_at']} | {it['venue']} | {it['title']}")
        return 0

    if not new_items and not updates:
        print("[INFO] Nothing new to write.")
        return 0

    batch_id = datetime.now(BJT).strftime("%Y-%m-%d")
    json_path, md_path = write_inbox_batch(batch_id, days, new_items, updates, source_errors)
    save_seen(seen)
    print(f"[INFO] Saved inbox batch: {json_path.relative_to(ROOT)} & {md_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
