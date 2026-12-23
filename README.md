# eBPF Paper Daily

自动追踪 **eBPF** 领域学术论文, 顶会录用与工程技术文章的开源日报 (仅保留轻文本元数据, 链接与中文简介, 不存放 PDF 原文件).

> 最后更新 (北京时间): **2026年12月23日 星期三 22:15:40 (UTC+8)** | 本月 CI 统计: 运行 **7** 次, 耗时 **622s** (计费约 **15 分钟**) | [级别与领域分类说明 (GUIDE.md)](./GUIDE.md)

## 往期日报

| 期号 / 日期 | 收录篇数 | CI 耗时 | 更新时间 (北京时间) | 本期关键词 | 链接 |
| :--- | :---: | :---: | :--- | :--- | :---: |
| **2026-12-23** | 20 | 16s | 2026年12月23日 星期三 22:15:25 (UTC+8) | `gpu_ext` / `ePass` / `VEX` / `TC-BPF` / `autonuma_ext` | [查看日报](./daily/2026-12-23.md) |
| **2026-08** | 42 | 130s | 2026年12月23日 星期三 22:05:35 (UTC+8) | `eBPF` / `XDP` / `sched_ext` / `Cilium` / `IntentOS` | [查看日报](./daily/2026-08.md) |
| **2026-07** | 31 | 8s | 2026年12月23日 星期三 22:05:26 (UTC+8) | `fabric_ext` / `eBPF Governors` / `bpfix` / `KernelScript` / `CXLMemSim` | [查看日报](./daily/2026-07.md) |
| **2026-06** | 42 | 71s | 2026年12月23日 星期三 17:15:59 (UTC+8) | `BPFComposer` / `cache_ext` / `Tetragon` / `uringscope` / `ChainScope` | [查看日报](./daily/2026-06.md) |
| **2026-05** | 53 | 100s | 2026年12月23日 星期三 15:48:06 (UTC+8) | `Beeline` / `Heimdall` / `DBdoctor` / `LearnedCache` / `DirectQUIC` | [查看日报](./daily/2026-05.md) |
| **2026-04** | 32 | 68s | 2026年12月23日 星期三 15:42:08 (UTC+8) | `Libra` / `Crab` / `Chamelio` / `BeeQoS` / `TierBPF` | [查看日报](./daily/2026-04.md) |
| **2026-03** | 9 | 13s | 2026年12月23日 星期三 15:17:06 (UTC+8) | `SysOM-AI` / `NCCLbpf` / `RESYSTANCE` / `SPARK` / `eBeeMetrics` | [查看日报](./daily/2026-03.md) |
| **2026-02** | 8 | - | 2026年12月23日 星期三 14:35:34 (UTC+8) | `Fastable` / `Yaksha-Prashna` / `AARM` / `AgentCgroup` / `XLB` | [查看日报](./daily/2026-02.md) |
| **2026-01** | 7 | - | 2026年12月23日 星期三 14:33:03 (UTC+8) | `ProfInfer` / `Modular Intelligence Spaces (MIS)` / `UFS` / `sched_ext` / `eBPF LSM` | [查看日报](./daily/2026-01.md) |

## 追踪方向与收录等级

- **AI × eBPF**: GPU / `gpu_ext` / LLM 推理, AI Agent 安全沙箱与策略搜索, LLM 生成与验证 eBPF
- **内核扩展**: `sched_ext`, `cache_ext`, `autonuma_ext`, `bpf_fault`, `io_uring`, 内核存储与数据库
- **验证与安全**: Verifier 形式化验证, JIT 安全, 溯源安全, 混沌故障注入, TEE 机密计算
- **网络与可观测**: XDP / TC, 持续 Profiling, OpenTelemetry, DPU, 5G / 边缘 / Windows / Wasm

- **级别与评分**: 自动标识 `CCF-A / B / C`, `IEEE 期刊/会议`, `ACM 会议`, `USENIX 会议`, `已发表`, `已录用`, `arXiv 预印本`, `工程博客` 及 `1/5 ~ 5/5` 推荐分. 完整说明见 [GUIDE.md](./GUIDE.md), CCF 匹配清单可在 [radar/config.toml](./radar/config.toml) 中增删.

## 自部署与按时间段回溯

- **GitHub Secrets** (全部可选): `GEMINI_API_KEY` (中文简介与分类), `OPENALEX_API_KEY` (提升 OpenAlex 配额), `GITEE_TOKEN` + `GITEE_REPO` (镜像同步).
- **定时与历史回溯**: 推荐每 7 天通过 `workflow_dispatch` (或启用 `.github/workflows/radar.yml` 中的 `schedule`) 定时更新一次, 默认回溯 14 天并自动去重; 如需回溯历史月份, 在 `radar/config.toml` 的 `[schedule]` 填入 `months` 或 `ranges`, 推上去后点一次 `Run workflow` 即可自动补齐 (已抓期号自动跳过).
