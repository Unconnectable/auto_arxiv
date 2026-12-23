# eBPF Paper Daily

自动追踪 **eBPF** 领域学术论文、顶会录用与工程技术文章的开源日报（仅保留轻文本元数据、链接与中文简介，不存放 PDF 原文件）。

> 最后更新（北京时间）：**2026年12月23日 星期三 14:38:59 (UTC+8)** | [阅读最新一期日报（LATEST.md）](./LATEST.md)

## 往期日报

| 期号 / 日期 | 收录篇数 | 更新时间（北京时间） | 本期关键词 | 链接 |
| :--- | :---: | :--- | :--- | :---: |
| **2026-12-23** | 19 | 2026年12月23日 星期三 14:00:54 (UTC+8) | `gpu_ext` / `BPF arenas` / `Vero` / `VEX` / `ePass` | [查看日报](./daily/2026-12-23.md) |
| **2026-03** | 15 | 2026年12月23日 星期三 14:37:09 (UTC+8) | - | [查看日报](./daily/2026-03.md) |
| **2026-02** | 9 | 2026年12月23日 星期三 14:35:34 (UTC+8) | `Fastable` / `Yaksha-Prashna` / `AARM` / `AgentCgroup` / `DMart` | [查看日报](./daily/2026-02.md) |
| **2026-01** | 8 | 2026年12月23日 星期三 14:33:03 (UTC+8) | `ProfInfer` / `Modular Intelligence Spaces (MIS)` / `UFS` / `sched_ext` / `eBPF LSM` | [查看日报](./daily/2026-01.md) |

## 追踪方向

- **AI × eBPF**：GPU / `gpu_ext` / LLM 推理、AI Agent 安全沙箱与策略搜索、LLM 生成与验证 eBPF
- **内核扩展**：`sched_ext`、`cache_ext`、`autonuma_ext`、`bpf_fault`、`io_uring`、内核存储与数据库
- **验证与安全**：Verifier 形式化验证、JIT 安全、溯源安全、混沌故障注入、TEE 机密计算
- **网络与可观测**：XDP / TC、持续 Profiling、OpenTelemetry、DPU、5G / 边缘 / Windows / Wasm

## 自部署与历史回溯测试

- **GitHub Secrets**（全部可选）：`GEMINI_API_KEY`（中文简介与分类）、`OPENALEX_API_KEY`（提升 OpenAlex 配额）、`GITEE_TOKEN` + `GITEE_REPO`（镜像同步）。
- **按时间段批量回溯**：在 `radar/config.toml` 的 `[schedule]` 中填写 `months`（如 `["2026-01", "2026-02", "2026-03"]`）或 `ranges`，推送一次即可在单次 CI 中全部抓完，已抓期号自动跳过。
