---
name: ebpf-radar
description: >-
  Summarize unread eBPF research batches from inbox/ into structured Chinese
  digests, run periodic (monthly/custom) trend reviews, deep-read eBPF PDFs
  into materials/notes/, or trigger a local fetch via radar/fetch.py.
---

# eBPF Radar — AGY Summarization & Study Skill

Use this skill for all eBPF paper/article summarization, trend review, and PDF deep-reading tasks in this repository.

## The 4 Topic Buckets

Classify every relevant item into **one primary bucket**:

- `ai-ebpf` — **AI × eBPF**: AI Infra (GPU / `gpu_ext` / CUDA tracing / LLM inference / RDMA & RoCE), LLM Agent security & sandboxing (BPF-LSM, provenance, semantic observability), AI for eBPF (LLM synthesis / verifier repair).
- `kernel-ext` — **内核扩展**: `sched_ext`, `cache_ext`, `bpf_fault`, `io_uring`, storage compaction, in-kernel databases (`BPF-DB`), Rust/cross-OS kernels.
- `net-obs` — **网络与可观测**: XDP / `uXDP` / TC, continuous profiling, OpenTelemetry (OTel), SmartNIC / DPU offload, 5G / edge / automotive, eBPF for Windows, Wasm / Serverless.
- `verify-sec` — **验证与安全**: Verifier, Proof-Carrying BPF, formal semantics, JIT & security audits, fault injection / chaos engineering, TEE / confidential computing.

Drop obvious false positives (e.g., non-systems domains where "BPF" means band-pass filter or biology terms).

---

## Workflow 1: Summarize Unread Batches (`inbox/` -> `digests/`)

Trigger: User asks to summarize latest/unread papers, generate a weekly digest, or catch up after `git pull`.

1. **Sync (optional)**: If the user asks to pull latest cloud fetches (or before scanning), check `git status` and run `git pull --rebase` if clean.
2. **Find unread batches**: Read all `inbox/*.json` files where `"status": "unread"` (or the specific date files the user named). If none are unread, tell the user and offer to run `python3 radar/fetch.py --days 7` locally.
3. **Evaluate every candidate item** (combine all unread batches cleanly and deduplicate by `uid`):
   - Drop false positives (briefly list how many were filtered out).
   - Assign `bucket` (`ai-ebpf`, `kernel-ext`, `net-obs`, `verify-sec`).
   - Score `1–5` based on novelty, technical depth, systems/engineering impact, and relevance to eBPF:
     - `5`: Major breakthrough, top venue (OSDI/SOSP/SIGCOMM/NSDI/EuroSys/USENIX Security/SIGMOD/eBPF Workshop), or notable AI × eBPF / kernel subsystem milestone.
     - `4`: Solid, worth reading carefully or downloading PDF.
     - `3`: Useful incremental work or good engineering blog.
     - `1–2`: Marginal / tangential (keep brief or skip from highlights).
   - Extract 1–3 concise emerging terms/system names (`terms`, e.g., `gpu_ext`, `bpf_fault`, `AgentSight`).
   - Write crisp Chinese takeaways grounded strictly in the provided title, venue, and abstract (never fabricate experimental numbers not in the abstract):
     - **一句话核心**：解决了什么痛点、核心方法是什么。
     - **阅读建议**：`精读` / `速读` / `了解` + 半句话理由。
4. **Write the Digest Markdown** to `digests/YYYY-Www.md` (ISO week, e.g., `digests/2026-W52.md`; if that file already exists and covers a different batch, append a dated section or write `digests/YYYY-MM-DD-digest.md`):
   - **标题与统计**：覆盖时间段、来源批次、原始条数 / 去噪后保留条数。
   - **本期热点综述（3–5 句）**：跨篇归纳本期集中讨论的 2–3 个问题与动向。
   - **本期新词 / 值得关注的系统**：用列表列出首次或高频出现的术语/项目名。
   - **Top 3 必读推荐**：最高分的 3 篇，展开一点说明亮点与推荐理由。
   - **分方向清单**（按 `ai-ebpf` / `kernel-ext` / `net-obs` / `verify-sec` 四个小节，每节内按分数降序；空桶省略）：
     - 每条包含：`[标题](url)` | 出处/日期 | 评分 (`★4/5`) | PDF 链接（如有）
     - 一句话核心 + 阅读建议
   - **状态更新（如有）**：列出 `updates` 中预印本正式录用/升级出处的条目。
5. **Update state files**:
   - Update each processed `inbox/YYYY-MM-DD.json`: set `"status": "summarized"`, `"digest_file": "digests/..."`, and `"summarized_at": "<UTC ISO>"`.
   - Backfill `ai_bucket`, `ai_score`, `ai_terms`, `summary_zh` into matching entries in `radar/seen.json` (preserving all existing fields) so monthly trend analysis is accurate.
   - Prepend the new digest entry to `digests/index.md` (create `digests/index.md` if missing).
6. **Reply concisely** in chat with the Top 3 highlights, emerging terms, and a clickable link to the saved digest file.

---

## Workflow 2: Periodic Trend Review (Monthly / Custom Window)

Trigger: User asks for a monthly review, "最近一个月/三个月有什么热点", or trend analysis.

1. Read `radar/seen.json` (filtering by `published_at` or `ingested_at` in the requested range) and relevant files under `digests/`.
2. Aggregate:
   - Count per bucket (`ai-ebpf`, `kernel-ext`, `net-obs`, `verify-sec`) and compare with the previous period if available.
   - Top recurring `ai_terms` / system names / venues.
   - Top 5 highest-value items in the period.
3. Write `digests/YYYY-MM-monthly.md` (or `digests/trend-YYYY-MM-DD.md` for custom ranges) containing:
   - 方向热度统计表（数量 + 占比 + 趋势简评）
   - 本周期 3 个核心演进观察
   - 高频新词与代表项目图谱
   - Top 5 必读 + 一条“3 篇串联补课路径”
4. Add an entry to `digests/index.md`.

---

## Workflow 3: PDF Deep-Reading Note (`materials/pdf/` -> `materials/notes/`)

Trigger: User drags a PDF into chat, points to a file in `materials/pdf/`, or asks to deep-read a paper.

1. Read the PDF thoroughly using `read_file` (or attached context).
2. Create a clean slug `YYYY-MM-DD_<short-english-slug>` matching the PDF filename if present (e.g., `2026-12-23_gpu-ext.md`).
3. Write `materials/notes/<slug>.md` with this exact structure:
   ```markdown
   ---
   title: "<Paper Title>"
   date: YYYY-MM-DD
   venue: "<Conference / arXiv>"
   bucket: ai-ebpf | kernel-ext | net-obs | verify-sec
   score: 4
   url: "<Original URL>"
   pdf: "../pdf/<relative-pdf-path-if-local>"
   ---

   # <Paper Title>

   ## 1. 一句话定位
   ## 2. 背景痛点与动机
   ## 3. 核心架构与技术设计（合适时附 Mermaid 架构/流程图）
   ## 4. 关键权衡与局限（Trade-offs & Limitations）
   ## 5. 核心实验结果与指标（仅写论文明确给出的数据）
   ## 6. 个人笔记与可复用思路
   - （留白供后续补充）
   ```
4. Never commit PDFs from `materials/pdf/` to Git.

---

## Workflow 4: On-Demand Local Fetch

Trigger: User asks to fetch latest papers immediately without waiting for GitHub Actions.

1. Run `python3 radar/fetch.py --days <N>` (default `N=7`).
2. Report how many new items and venue updates were fetched into `inbox/`.
3. If the user also wants them summarized right away, proceed directly to **Workflow 1**.
