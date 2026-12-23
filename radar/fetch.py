#!/usr/bin/env python3
"""Zero-dependency eBPF paper and engineering article fetcher.

Supports both rolling lookback (--days N) and exact historical windows
(--month YYYY-MM or --from YYYY-MM-DD --to YYYY-MM-DD) for backtesting and
periodic AI-daily style digests. Never downloads PDF binaries.
"""

from __future__ import annotations

import argparse
import calendar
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

BJT = timezone(timedelta(hours=8))
CN_WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
USER_AGENT = "ebpf-paper-radar/1.0"
PREPRINT_VENUES = {
    "",
    "arxiv",
    "arxiv (cornell university)",
    "preprint",
    "preprints.org",
    "osf preprints",
    "biorxiv",
    "medrxiv",
    "techrxiv",
    "ssrn",
    "research square",
    "hal",
    "hal (le centre pour la communication scientifique directe)",
}

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
ARXIV_ID_RE = re.compile(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5}|[a-z\-]+/[0-9]{7})(?:v\d+)?", re.I)
CODE_URL_RE = re.compile(
    r"https?://(?:github\.com|gitlab\.com|codeberg\.org|bitbucket\.org)/[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-/]+",
    re.I,
)
ARTIFACT_TITLE_RE = re.compile(
    r"^(?:artifact\s+(?:for|appendix)|replications?\s+for|replication\s+package|experimental\s+dataset|supplementary\s+material)\b|\bartifact\s+(?:for\s+paper|appendix\s+for)\b",
    re.I,
)
EXCLUDED_WORK_TYPES = {"dataset", "software", "dissertation", "paratext", "erratum", "retraction"}


def normalize_venue_name(venue: str) -> str:
    v = clean_text(venue)
    if not v:
        return ""
    m = re.match(r"^(.+?)\s*\(([^()]+)\)$", v)
    if m and m.group(1).strip().lower() == m.group(2).strip().lower():
        return m.group(1).strip()
    return v


def is_excluded_artifact(title: str = "", venue: str = "", doi: str = "", work_type: str = "") -> bool:
    wt = (work_type or "").lower().strip()
    if wt in EXCLUDED_WORK_TYPES:
        return True
    vlow = (venue or "").lower()
    dlow = (doi or "").lower()
    if "zenodo" in vlow or dlow.startswith("10.5281/zenodo."):
        return True
    if "figshare" in vlow or dlow.startswith("10.6084/"):
        return True
    if title and ARTIFACT_TITLE_RE.search(title):
        return True
    return False


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def format_bjt(dt: datetime) -> str:
    bjt_dt = dt.astimezone(BJT)
    wd = CN_WEEKDAYS[bjt_dt.weekday()]
    return bjt_dt.strftime(f"%Y年%m月%d日 {wd} %H:%M:%S (UTC+8)")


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
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi.strip(), flags=re.I)
    return doi.lower().strip()


def extract_arxiv_base(url_or_id: str | None) -> str:
    if not url_or_id:
        return ""
    m = ARXIV_ID_RE.search(url_or_id)
    return m.group(1).lower() if m else ""


def extract_code_urls(*texts: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for text in texts:
        if not text:
            continue
        for match in CODE_URL_RE.findall(text):
            cleaned = match.rstrip(".,;:)]}>'\"")
            low = cleaned.lower()
            if low not in seen:
                seen.add(low)
                found.append(cleaned)
    return found[:3]


def canonical_uid(doi: str, arxiv_base: str, url: str) -> str:
    if doi:
        return f"doi:{doi}"
    if arxiv_base:
        return f"arxiv:{arxiv_base}"
    return f"url:{url.strip().rstrip('/')}"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_dt(raw: str | None) -> datetime | None:
    if not raw or not raw.strip():
        return None
    s = raw.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        try:
            return datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass
    try:
        dt = email.utils.parsedate_to_datetime(s)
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
    max_attempts = max(retries + 1, 3)
    for attempt in range(max_attempts):
        try:
            req = urllib.request.Request(url, headers=req_headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as err:
            last_err = err
            if err.code == 429 and attempt < max_attempts - 1:
                retry_after = 0
                hdr_ra = err.headers.get("Retry-After") if err.headers else None
                if hdr_ra and hdr_ra.strip().isdigit():
                    retry_after = int(hdr_ra.strip())
                else:
                    try:
                        body_txt = err.read().decode("utf-8", "replace")
                        parsed_err = json.loads(body_txt)
                        if isinstance(parsed_err, dict) and parsed_err.get("retryAfter"):
                            retry_after = int(parsed_err["retryAfter"])
                    except Exception:  # noqa: BLE001
                        pass
                wait = min(22, max(5 * (attempt + 1), retry_after + 1 if retry_after > 0 else 0))
                host = urllib.parse.urlparse(url).netloc
                print(f"[WARN] HTTP 429 on {host}, retrying in {wait}s...", file=sys.stderr, flush=True)
                time.sleep(wait)
                continue
            if err.code in {500, 502, 503, 504} and attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except Exception as err:  # noqa: BLE001
            last_err = err
            if attempt >= retries:
                raise
            time.sleep(2 * (attempt + 1))
    assert last_err is not None
    raise last_err


def load_seen() -> dict[str, Any]:
    if SEEN_PATH.exists():
        data = json.loads(SEEN_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("items"), dict):
            return data
    return {"version": 2, "items": {}, "batches": {}}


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
    return clean_text(" ".join(pos_to_word[i] for i in sorted(pos_to_word)))


UNDER_REVIEW_RE = re.compile(
    r"\b(?:under\s+review|submitted\s+to|in\s+submission|in\s+review)\b",
    re.I,
)
ACCEPTED_RE = re.compile(
    r"\b(?:accepted(?:\s+(?:at|by|for|to|in))?|to\s+appear(?:\s+in|\s+at)?|will\s+appear(?:\s+in|\s+at)?|appears?\s+in|published\s+(?:in|at)|in\s+proceedings\s+of|camera[\s\-]?ready)\b",
    re.I,
)
YEAR_TOKEN_RE = re.compile(r"(?:\b20[2-3]\d\b|'\d{2}\b)")


WORKSHOP_OR_COMPANION_RE = re.compile(
    r"\b(?:workshops?|co[\-\s]?located\s+with|companion(?:\s+proceedings)?|poster\s+session|doctoral\s+symposium|wcncw|ccgridw)\b",
    re.I,
)


def detect_ccf_rank(text: str, ccf_cfg: dict[str, list[str]]) -> str:
    if not text or not ccf_cfg:
        return ""
    # Do not award main-track CCF rank to co-located workshops or companion/poster proceedings
    if WORKSHOP_OR_COMPANION_RE.search(text):
        return ""
    for rank in ("A", "B", "C"):
        for venue_pat in ccf_cfg.get(rank, []) or []:
            pat = venue_pat.strip()
            if not pat:
                continue
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(pat) + r"(?![A-Za-z0-9])", text, re.I):
                return f"CCF-{rank}"
    return ""


def detect_publisher_venue_type(item: dict[str, Any]) -> str:
    """Identify publisher & publication carrier (e.g., IEEE 期刊, ACM 会议, USENIX 会议, arXiv 预印本)."""
    kind = item.get("kind", "paper")
    venue = item.get("venue") or ""
    doi = (item.get("doi") or "").lower()
    vlow = venue.lower()

    if kind == "blog":
        return "工程博客"
    if kind == "news":
        return "内核动态"
    if kind == "preprint" or not is_formal_venue(venue):
        if "arxiv" in vlow or item.get("arxiv_id"):
            return "arXiv 预印本"
        return "预印本"

    # Publisher detection via venue name or standard DOI prefix
    pub = ""
    if "acm/ieee" in vlow:
        pub = "ACM/IEEE"
    elif "ieee/acm" in vlow:
        pub = "IEEE/ACM"
    elif "ieee" in vlow or doi.startswith("10.1109/") or any(k in vlow for k in ("ispass", "infocom", "wcnc", "rtss", "ccnc", "globecom", "ccgrid")):
        pub = "IEEE"
    elif "usenix" in vlow or any(k in vlow for k in ("osdi", "nsdi", "fast", "usenix")):
        pub = "USENIX"
    elif "acm" in vlow or doi.startswith("10.1145/") or any(
        k in vlow for k in ("sosp", "asplos", "sigcomm", "eurosys", "sigmod", "ccs", "conext", "icdcn", "world wide web", "oopsla", "pldi", "popl", "issta", "cheops", "cug")
    ):
        pub = "ACM"
    elif "springer" in vlow or doi.startswith("10.1007/") or "lecture notes in computer science" in vlow or "communications in computer and information science" in vlow:
        pub = "Springer"
    elif "elsevier" in vlow or doi.startswith("10.1016/") or vlow == "computer networks":
        pub = "Elsevier"

    if WORKSHOP_OR_COMPANION_RE.search(venue):
        if "companion" in vlow:
            return f"{pub} 会议 (Companion)".strip() if pub else "学术会议 (Companion)"
        return f"{pub} Workshop".strip() if pub else "学术研讨会"

    # Conference vs Journal distinction
    is_conf = any(
        w in vlow
        for w in (
            "conference", "symposium", "proceedings", "convention",
            "sosp", "osdi", "asplos", "eurosys", "sigcomm", "nsdi",
            "infocom", "ccs", "ndss", "sigmod", "vldb", "icde",
            "conext", "icdcn", "imc", "icnp", "socc", "middleware",
            "atc", "fast", "raid", "acsac", "dsn", "icdcs", "ipdps",
            "ispass", "wcnc", "icse", "fse", "ase", "oopsla", "www",
            "issta", "hpdc", "pact", "rtss", "dac", "cheops", "cug",
            "cnml", "hotnets", "hotos", "hotstorage", "apnet", "systor",
            "vee", "lctes", "cgo", "srds", "esorics", "ccnc",
            "globecom", "ifip networking", "icst", "ccgrid",
            "lecture notes in computer science",
            "communications in computer and information science",
        )
    )
    is_journal = any(
        w in vlow
        for w in (
            "transactions", "journal", "jurnal", "letters", "magazine", "review",
            "學刊", "논문지", "computer networks", "ieee internet computing",
            "smart cities", "vestnik", "herald", "ingegneria sismica",
        )
    )

    if is_conf:
        return f"{pub} 会议".strip() if pub else "学术会议"
    if is_journal:
        return f"{pub} 期刊".strip() if pub else "学术期刊"
    return f"{pub} 论文".strip() if pub else "学术论文"


def classify_pub_status_and_ccf(item: dict[str, Any], ccf_cfg: dict[str, list[str]]) -> tuple[str, str, str]:
    """Return (pub_status, ccf_rank, venue_type)."""
    kind = item.get("kind", "paper")
    venue = item.get("venue") or ""
    comment = item.get("comment") or ""
    venue_type = detect_publisher_venue_type(item)

    if kind == "blog":
        return "工程博客", "", venue_type
    if kind == "news":
        return "内核动态", "", venue_type
    if kind == "artifact":
        return "数据集", "", "Zenodo"

    if is_formal_venue(venue):
        return "已发表", detect_ccf_rank(venue, ccf_cfg), venue_type

    if comment and not UNDER_REVIEW_RE.search(comment):
        comment_ccf = detect_ccf_rank(comment, ccf_cfg)
        if ACCEPTED_RE.search(comment) or (comment_ccf and YEAR_TOKEN_RE.search(comment)):
            return "已录用", comment_ccf, venue_type

    return "预印本", "", venue_type


def is_formal_venue(venue: str | None) -> bool:
    if not venue:
        return False
    low = venue.strip().lower()
    if low in PREPRINT_VENUES:
        return False
    if any(tok in low for tok in ("arxiv", "preprint", "research square", "techrxiv", "ssrn")) or low == "openalex" or low.startswith("hal "):
        return False
    return True


def resolve_window(
    now_dt: datetime,
    default_days: int,
    days: int | None,
    month: str | None,
    from_date: str | None,
    to_date: str | None,
) -> tuple[datetime, datetime, str, bool]:
    """Return (start_dt_utc, end_dt_utc, batch_id, is_historical_range)."""
    if month:
        m = re.fullmatch(r"(\d{4})-(\d{2})", month.strip())
        if not m:
            raise ValueError("--month must be in YYYY-MM format (e.g. 2026-01)")
        y, mo = int(m.group(1)), int(m.group(2))
        last_day = calendar.monthrange(y, mo)[1]
        start_dt = datetime(y, mo, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_dt = datetime(y, mo, last_day, 23, 59, 59, tzinfo=timezone.utc)
        return start_dt, end_dt, f"{y:04d}-{mo:02d}", True

    if from_date or to_date:
        if not from_date:
            raise ValueError("--from is required when --to is specified")
        start_dt = datetime.strptime(from_date.strip(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        if to_date:
            end_dt = datetime.strptime(to_date.strip(), "%Y-%m-%d").replace(
                hour=23, minute=59, second=59, tzinfo=timezone.utc
            )
            batch_id = f"{from_date.strip()}_to_{to_date.strip()}"
        else:
            end_dt = now_dt
            batch_id = f"{from_date.strip()}_to_{now_dt.astimezone(BJT).strftime('%Y-%m-%d')}"
        if end_dt < start_dt:
            raise ValueError("--to must not be earlier than --from")
        return start_dt, end_dt, batch_id, True

    win_days = days if days is not None else default_days
    start_dt = now_dt - timedelta(days=win_days)
    # Allow slight future venue publication dates on live rolling runs
    end_dt = now_dt + timedelta(days=365)
    batch_id = now_dt.astimezone(BJT).strftime("%Y-%m-%d")
    return start_dt, end_dt, batch_id, False


def fetch_arxiv(
    cfg: dict[str, Any],
    start_dt: datetime,
    end_dt: datetime,
    is_historical: bool,
    max_override: int | None,
) -> tuple[list[dict[str, Any]], str | None]:
    if not cfg.get("enabled", True):
        return [], None
    queries = [q.strip() for q in cfg.get("queries", []) if q.strip()]
    if not queries:
        return [], None
    max_results = max_override or int(cfg.get("max_results", 40))
    timeout = int(cfg.get("timeout", 20))

    base_q = f"({' OR '.join(queries)})"
    if is_historical:
        d1 = start_dt.strftime("%Y%m%d0000")
        d2 = end_dt.strftime("%Y%m%d2359")
        full_q = f"{base_q} AND submittedDate:[{d1} TO {d2}]"
    else:
        full_q = base_q

    params = urllib.parse.urlencode(
        {
            "search_query": full_q,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": max_results,
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    try:
        root = ET.fromstring(http_get(url, timeout=timeout))
    except Exception as err:  # noqa: BLE001
        return [], f"arXiv fetch failed: {err}"

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    items: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        entry_id = clean_text(entry.findtext("atom:id", "", ns))
        title = clean_text(entry.findtext("atom:title", "", ns))
        pub_dt = parse_dt(entry.findtext("atom:published", "", ns))
        if not entry_id or not title or not pub_dt or pub_dt < start_dt or pub_dt > end_dt:
            continue

        arxiv_base = extract_arxiv_base(entry_id)
        abs_url = f"https://arxiv.org/abs/{arxiv_base}" if arxiv_base else entry_id
        pdf_url = f"https://arxiv.org/pdf/{arxiv_base}.pdf" if arxiv_base else ""
        for link in entry.findall("atom:link", ns):
            if link.attrib.get("title") == "pdf" and link.attrib.get("href"):
                pdf_url = link.attrib["href"]
                break

        doi = ""
        comment = ""
        for child in entry:
            lname = local_name(child.tag)
            if lname == "doi" and child.text:
                doi = normalize_doi(child.text)
            elif lname == "comment" and child.text:
                comment = clean_text(child.text, max_len=240)

        authors = [
            clean_text(a.findtext("atom:name", "", ns))
            for a in entry.findall("atom:author", ns)
            if clean_text(a.findtext("atom:name", "", ns))
        ]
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
                "institutions": [],
                "published_at": pub_dt.strftime("%Y-%m-%d"),
                "source": "arXiv",
                "venue": "arXiv",
                "kind": "preprint",
                "categories": cats[:4],
                "url": abs_url,
                "pdf_url": pdf_url,
                "code_urls": extract_code_urls(summary, comment),
                "comment": comment,
                "abstract": summary,
                "require_anchor": True,
            }
        )
    return items, None


def fetch_openalex(
    cfg: dict[str, Any],
    start_dt: datetime,
    end_dt: datetime,
    is_historical: bool,
    max_override: int | None,
) -> tuple[list[dict[str, Any]], str | None]:
    if not cfg.get("enabled", True):
        return [], None
    search_terms = [s.strip() for s in cfg.get("search_terms", []) if s.strip()]
    if not search_terms:
        return [], None
    per_page = max_override or int(cfg.get("per_page", 100))
    timeout = int(cfg.get("timeout", 25))
    search_field = str(cfg.get("search_field", "title_and_abstract")).strip()
    allowed_types = [str(t).strip() for t in (cfg.get("types") or []) if str(t).strip()]
    api_key = os.environ.get("OPENALEX_API_KEY", "").strip()

    from_str = start_dt.strftime("%Y-%m-%d")
    to_str = end_dt.strftime("%Y-%m-%d")
    base_filters = [f"from_publication_date:{from_str}"]
    if is_historical:
        base_filters.append(f"to_publication_date:{to_str}")
    if allowed_types:
        base_filters.append(f"type:{'|'.join(allowed_types)}")
    else:
        base_filters.append("type:!dataset")

    items: list[dict[str, Any]] = []
    errors: list[str] = []

    for idx, term in enumerate(search_terms):
        if idx > 0 and not api_key:
            time.sleep(2.0)
        params: dict[str, Any] = {
            "sort": "publication_date:desc",
            "per-page": per_page,
            "select": "id,doi,title,publication_date,type,primary_location,best_oa_location,open_access,authorships,abstract_inverted_index",
        }
        if search_field == "title_and_abstract":
            params["filter"] = ",".join([f"title_and_abstract.search:{term}", *base_filters])
        else:
            params["search"] = term
            params["filter"] = ",".join(base_filters)
        if api_key:
            params["api_key"] = api_key
        url = f"https://api.openalex.org/works?{urllib.parse.urlencode(params)}"
        try:
            payload = json.loads(http_get(url, timeout=timeout).decode("utf-8"))
        except Exception as err:  # noqa: BLE001
            errors.append(f"OpenAlex({term}) failed: {err}")
            continue

        for work in payload.get("results", []):
            title = clean_text(work.get("title"))
            pub_dt = parse_dt(work.get("publication_date") or "")
            if not title or not pub_dt or pub_dt < start_dt or pub_dt > end_dt:
                continue

            doi = normalize_doi(work.get("doi"))
            prim = work.get("primary_location") or {}
            source_obj = prim.get("source") or {}
            venue = normalize_venue_name(source_obj.get("display_name") or "") or "OpenAlex"
            landing = prim.get("landing_page_url") or ""
            oa_best = work.get("best_oa_location") or {}
            pdf_url = oa_best.get("pdf_url") or (work.get("open_access") or {}).get("oa_url") or ""
            arxiv_base = extract_arxiv_base(landing) or extract_arxiv_base(pdf_url)
            work_url = (f"https://doi.org/{doi}" if doi else "") or landing or work.get("id", "")

            authors: list[str] = []
            institutions: list[str] = []
            seen_inst: set[str] = set()
            for auth in (work.get("authorships") or [])[:8]:
                name = clean_text((auth.get("author") or {}).get("display_name"))
                if name:
                    authors.append(name)
                for inst in auth.get("institutions") or []:
                    inst_name = clean_text(inst.get("display_name"))
                    if inst_name and inst_name.lower() not in seen_inst:
                        seen_inst.add(inst_name.lower())
                        institutions.append(inst_name)

            abstract = reconstruct_openalex_abstract(work.get("abstract_inverted_index"))
            work_type = (work.get("type") or "").lower()
            if is_excluded_artifact(title=title, venue=venue, doi=doi, work_type=work_type):
                continue
            kind = "paper" if is_formal_venue(venue) else "preprint"

            items.append(
                {
                    "uid": canonical_uid(doi, arxiv_base, work_url),
                    "doi": doi,
                    "arxiv_id": arxiv_base,
                    "title": title,
                    "title_norm": normalize_title(title),
                    "authors": authors,
                    "institutions": institutions[:5],
                    "published_at": pub_dt.strftime("%Y-%m-%d"),
                    "source": "OpenAlex",
                    "venue": venue,
                    "kind": kind,
                    "categories": [],
                    "url": work_url,
                    "pdf_url": pdf_url,
                    "code_urls": extract_code_urls(abstract, landing),
                    "abstract": abstract,
                    "require_anchor": True,
                }
            )

    return items, ("; ".join(errors) if errors else None)


def fetch_rss_feed(
    feed_cfg: dict[str, Any],
    start_dt: datetime,
    end_dt: datetime,
    max_override: int | None,
) -> tuple[list[dict[str, Any]], str | None]:
    name = feed_cfg.get("name", "RSS")
    url = feed_cfg.get("url", "").strip()
    if not feed_cfg.get("enabled", True) or not url:
        return [], None
    timeout = int(feed_cfg.get("timeout", 15))
    max_items = max_override or int(feed_cfg.get("max_items", 20))
    require_anchor = bool(feed_cfg.get("require_anchor", True))
    kind = feed_cfg.get("kind", "blog")

    try:
        root = ET.fromstring(http_get(url, timeout=timeout))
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
        if not title or not link or not pub_dt or pub_dt < start_dt or pub_dt > end_dt:
            continue

        items.append(
            {
                "uid": canonical_uid("", "", link),
                "doi": "",
                "arxiv_id": "",
                "title": title,
                "title_norm": normalize_title(title),
                "authors": authors[:5],
                "institutions": [name],
                "published_at": pub_dt.strftime("%Y-%m-%d"),
                "source": name,
                "venue": name,
                "kind": kind,
                "categories": [],
                "url": link,
                "pdf_url": "",
                "code_urls": extract_code_urls(summary),
                "abstract": summary,
                "require_anchor": require_anchor,
            }
        )
    return items, None


def compile_term_pattern(terms: list[str]) -> re.Pattern[str] | None:
    cleaned = [t.strip() for t in terms if t.strip()]
    if not cleaned:
        return None
    return re.compile("|".join(r"\b" + re.escape(t) + r"\b" for t in cleaned), re.I)


def matches_filters(
    item: dict[str, Any],
    anchor_re: re.Pattern[str] | None,
    exclude_re: re.Pattern[str] | None,
) -> bool:
    haystack = f"{item['title']} {item['abstract']}"
    if exclude_re and exclude_re.search(haystack):
        return False
    if item.get("require_anchor", True) and (not anchor_re or not anchor_re.search(haystack)):
        return False
    return True


def pre_bucket_and_score(
    item: dict[str, Any],
    buckets: dict[str, list[str]],
    top_venues: list[str],
) -> None:
    haystack = f"{item['title']} {item['abstract']}".lower()
    best_bucket = "net-obs"
    best_hits: list[str] = []
    for bucket_name in ["ai-ebpf", "kernel-ext", "verify-sec", "net-obs"]:
        hits = [
            kw for kw in buckets.get(bucket_name, [])
            if re.search(r"\b" + re.escape(kw.lower()) + r"\b", haystack)
        ]
        if len(hits) > len(best_hits):
            best_bucket = bucket_name
            best_hits = hits

    score = 2
    venue_lower = (item.get("venue") or "").lower()
    if any(v.lower() in venue_lower for v in top_venues):
        score += 2
    elif best_bucket in {"ai-ebpf", "kernel-ext"}:
        score += 1
    if len(best_hits) >= 2:
        score += 1

    item["topic"] = best_bucket if best_hits else "net-obs"
    item["tags"] = best_hits[:5]
    item["rule_score"] = min(5, score)


def merge_in_batch(existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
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
    if incoming.get("institutions") and not merged.get("institutions"):
        merged["institutions"] = incoming["institutions"]
    if incoming.get("categories") and not merged.get("categories"):
        merged["categories"] = incoming["categories"]
    if incoming.get("code_urls"):
        merged["code_urls"] = list(dict.fromkeys([*merged.get("code_urls", []), *incoming["code_urls"]]))[:3]
    if not merged.get("comment") and incoming.get("comment"):
        merged["comment"] = incoming["comment"]
    if is_formal_venue(incoming.get("venue")) and not is_formal_venue(merged.get("venue")):
        merged["venue"] = incoming["venue"]
        merged["kind"] = "paper"
    return merged


def run_fetch_window(
    cfg: dict[str, Any],
    seen: dict[str, Any],
    days: int | None = None,
    month: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    max_per_source: int | None = None,
    dry_run: bool = False,
) -> tuple[str, int, int, list[str]]:
    """Fetch a single window into seen (in-memory) and return (batch_id, new_count, update_count, errors)."""
    general = cfg.get("general", {})
    sched = cfg.get("schedule", {})
    default_days = int(sched.get("default_days", general.get("default_days", 14)))

    now_dt = utc_now()
    start_dt, end_dt, batch_id, is_historical = resolve_window(
        now_dt=now_dt,
        default_days=default_days,
        days=days,
        month=month,
        from_date=from_date,
        to_date=to_date,
    )
    now_bjt = format_bjt(now_dt)
    now_iso = iso_utc(now_dt)

    win_desc = f"{start_dt.strftime('%Y-%m-%d')} ~ {end_dt.strftime('%Y-%m-%d')}" if is_historical else f"近 {days or default_days} 天"
    print(f"[INFO] 抓取启动（北京时间）: {now_bjt} | 窗口: {win_desc} | 期号: {batch_id}", flush=True)

    anchor_re = compile_term_pattern(general.get("anchor_terms", []))
    exclude_re = compile_term_pattern(general.get("exclude_terms", []))
    buckets: dict[str, list[str]] = cfg.get("buckets", {})
    top_venues: list[str] = general.get("top_venues", [])
    ccf_cfg: dict[str, list[str]] = cfg.get("ccf", {})

    tasks: list[tuple[str, Any]] = [
        ("arXiv", lambda: fetch_arxiv(cfg.get("arxiv", {}), start_dt, end_dt, is_historical, max_per_source)),
        ("OpenAlex", lambda: fetch_openalex(cfg.get("openalex", {}), start_dt, end_dt, is_historical, max_per_source)),
    ]
    if not is_historical or (now_dt - end_dt).days <= 45:
        for feed_cfg in cfg.get("rss", []):
            feed_name = f"RSS({feed_cfg.get('name', 'unnamed')})"
            tasks.append((feed_name, lambda fc=feed_cfg: fetch_rss_feed(fc, start_dt, end_dt, max_per_source)))

    raw_items: list[dict[str, Any]] = []
    source_errors: list[str] = []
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

    seen_items: dict[str, dict[str, Any]] = seen.setdefault("items", {})
    seen_title_to_uid = {
        rec.get("title_norm", ""): uid
        for uid, rec in seen_items.items()
        if rec.get("title_norm")
    }

    new_items: list[dict[str, Any]] = []
    update_count = 0
    for it in batch_by_uid.values():
        pre_bucket_and_score(it, buckets, top_venues)
        existing_uid = it["uid"] if it["uid"] in seen_items else seen_title_to_uid.get(it["title_norm"])
        if existing_uid:
            old = seen_items[existing_uid]
            if it.get("institutions") and not old.get("institutions"):
                old["institutions"] = it["institutions"]
            if it.get("comment") and not old.get("comment"):
                old["comment"] = it["comment"]
            if len(it.get("abstract", "")) > len(old.get("abstract", "")):
                old["abstract"] = clean_text(it["abstract"], max_len=2400)
            extra_codes = extract_code_urls(it.get("comment", ""))
            merged_codes = [*old.get("code_urls", []), *it.get("code_urls", []), *extra_codes]
            if merged_codes:
                old["code_urls"] = list(dict.fromkeys(merged_codes))[:3]
            if is_formal_venue(it.get("venue")) and not is_formal_venue(old.get("venue")):
                old["previous_venue"] = old.get("venue") or old.get("source") or "preprint"
                old["venue"] = it["venue"]
                old["kind"] = "paper"
                if it.get("doi") and not old.get("doi"):
                    old["doi"] = it["doi"]
                old["pub_status"], old["ccf_rank"], old["venue_type"] = classify_pub_status_and_ccf(old, ccf_cfg)
                old["venue_updated_at"] = now_bjt
                old["venue_update_batch"] = batch_id
                update_count += 1
            else:
                old["pub_status"], old["ccf_rank"], old["venue_type"] = classify_pub_status_and_ccf(old, ccf_cfg)
            continue

        pub_status, ccf_rank, venue_type = classify_pub_status_and_ccf(it, ccf_cfg)
        rec = {
            "uid": it["uid"],
            "doi": it["doi"],
            "arxiv_id": it["arxiv_id"],
            "title": it["title"],
            "title_norm": it["title_norm"],
            "authors": it["authors"],
            "institutions": it["institutions"],
            "published_at": it["published_at"],
            "ingested_at": now_iso,
            "ingested_at_bjt": now_bjt,
            "batch_date": batch_id,
            "source": it["source"],
            "venue": it["venue"],
            "kind": it["kind"],
            "pub_status": pub_status,
            "ccf_rank": ccf_rank,
            "venue_type": venue_type,
            "comment": it.get("comment", ""),
            "categories": it["categories"],
            "url": it["url"],
            "pdf_url": it["pdf_url"],
            "code_urls": it["code_urls"],
            "abstract": clean_text(it["abstract"], max_len=2400),
            "topic": it["topic"],
            "tags": it["tags"],
            "score": it["rule_score"],
            "relevant": True,
            "summarized": False,
            "one_liner": "",
            "method_summary": "",
            "summary_model": "",
        }
        new_items.append(rec)
        if not dry_run:
            seen_items[it["uid"]] = rec
            if it["title_norm"]:
                seen_title_to_uid[it["title_norm"]] = it["uid"]

    print(f"[INFO] 期号 {batch_id} | 过滤后唯一: {len(batch_by_uid)} | 新增: {len(new_items)} | 录用更新: {update_count}", flush=True)
    if dry_run:
        new_items.sort(key=lambda x: (x["score"], x["published_at"]), reverse=True)
        for idx, rec in enumerate(new_items[:10], 1):
            inst = f" ({rec['institutions'][0]})" if rec["institutions"] else ""
            print(f"  {idx:2d}. [{rec['topic']}] {rec['published_at']} | {rec['venue']}{inst} | {rec['title']}", flush=True)
    else:
        seen["last_fetch_bjt"] = now_bjt
        seen["last_fetch_errors"] = source_errors
        seen["last_batch_id"] = batch_id
    return batch_id, len(new_items), update_count, source_errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch eBPF papers and articles by rolling window or exact date range.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--days", type=int, default=None, help="Rolling lookback days")
    parser.add_argument("--month", type=str, default=None, help="Historical month in YYYY-MM (e.g. 2026-01)")
    parser.add_argument("--from", dest="from_date", type=str, default=None, help="Start date YYYY-MM-DD")
    parser.add_argument("--to", dest="to_date", type=str, default=None, help="End date YYYY-MM-DD")
    parser.add_argument("--max-per-source", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cfg = tomllib.loads(args.config.read_text(encoding="utf-8"))
    seen = load_seen()
    batch_id, new_count, update_count, _ = run_fetch_window(
        cfg=cfg,
        seen=seen,
        days=args.days,
        month=args.month,
        from_date=args.from_date,
        to_date=args.to_date,
        max_per_source=args.max_per_source,
        dry_run=args.dry_run,
    )
    if args.dry_run:
        return 0
    if new_count > 0 or update_count > 0:
        save_seen(seen)
        print(f"[INFO] 已写入 {SEEN_PATH.relative_to(ROOT)}（期号 {batch_id}）", flush=True)
    else:
        print("[INFO] 无新增内容，跳过写入。", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
