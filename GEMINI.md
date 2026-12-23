# eBPF Radar (方案 B: GitHub Actions 抓取 + AGY 总结精读)

This repository is a personal **eBPF research & engineering radar** using a clean two-stage workflow:

1. **Cloud (GitHub Actions)**: Periodically runs `radar/fetch.py` (zero LLM, zero API cost) to collect new eBPF items from arXiv, OpenAlex, and RSS/Atom feeds, deduplicate them against `radar/seen.json`, save raw batches to `inbox/`, and optionally send a lightweight alert email via `radar/notify.py`.
2. **Local (Antigravity / AGY)**: Reads unread batches in `inbox/`, produces high-quality Chinese summaries, topic categorization, hotspot/trend analyses in `digests/`, and deep-reads downloaded PDFs from `materials/pdf/` into `materials/notes/`.

## Directory Conventions

- `radar/`: Fetcher (`fetch.py`), optional SMTP notifier (`notify.py`), config (`config.toml`), and dedup ledger (`seen.json`). Pure Python 3.11+ stdlib — no third-party dependencies required.
- `inbox/`: Raw fetched batches (`YYYY-MM-DD.json` + `YYYY-MM-DD.md`) waiting for AGY summarization.
- `digests/`: AGY-generated Chinese weekly/batch digests, monthly trend reviews, and `index.md`.
- `materials/pdf/`: Downloaded PDFs for deep reading (**gitignored** — never force-add PDFs to Git).
- `materials/slides/`: Conference slides and offline attachments (**gitignored**).
- `materials/notes/`: AGY PDF deep-reading notes and personal study notes (**tracked in Git**).

## The 4 eBPF Topic Buckets

1. `ai-ebpf`: AI Infra (GPU/`gpu_ext`, LLM inference, RDMA/RoCE), LLM Agent sandboxing & semantic observability (`AgentSight`, `Agent-Warden`, `Grimlock`), and AI-assisted eBPF generation/verification (`Kgent`).
2. `kernel-ext`: Kernel subsystem extensibility beyond networking (`sched_ext`, `cache_ext`, `bpf_fault`, `io_uring`, storage engines, in-kernel DBs like `BPF-DB`).
3. `net-obs`: Networking (XDP, `uXDP`, TC, Cilium), continuous profiling, zero-instrumentation OpenTelemetry (OTel), SmartNIC/DPU offload, 5G/edge/SDV, eBPF for Windows, Wasm/Serverless.
4. `verify-sec`: Verifier & formal verification (`Proof-Carrying BPF`), JIT compiler & attack-surface audits, chaos engineering / fault injection, TEE / confidential computing isolation.

## Agent Instructions

- Whenever the user asks to summarize unread papers, write a weekly/monthly eBPF review, deep-read a PDF, or run a local fetch, read and follow `.agents/skills/ebpf-radar/SKILL.md`.
- Never commit PDFs or binary files into Git; keep all generated reports and notes in concise, clean Chinese Markdown.
