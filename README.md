# eBPF Paper Radar

自动追踪 **eBPF** 领域最新学术论文、顶会录用与工程技术文章的开源索引仓库。

- **查看总目录**：[CATALOG.md](./CATALOG.md)
- **按期归档**：[`archive/`](./archive/)

---

## 收录方向

| 方向 | 覆盖主题 |
| :--- | :--- |
| **AI × eBPF** | AI 基础设施（GPU / `gpu_ext` / 推理 / RDMA）、LLM Agent 沙箱与安全观测、AI 辅助生成与验证 eBPF |
| **内核扩展** | `sched_ext`、`cache_ext`、`autonuma_ext`、`bpf_fault`、`io_uring`、内核存储与数据库 |
| **验证与安全** | Verifier 形式化验证、JIT 安全审计、混沌故障注入、TEE 机密计算隔离 |
| **网络与可观测** | XDP / TC、持续 Profiling、OpenTelemetry、SmartNIC / DPU、5G / 边缘 / Windows / Wasm |

## 数据来源与特性

- **多源聚合**：arXiv + OpenAlex（含作者机构信息）+ 主流 eBPF 工程博客 RSS。
- **纯轻文本索引**：仅保留结构化元数据（标题、作者与机构、期刊/会议出处、发布与收录北京时间、原文/PDF/代码仓库链接、中文简介与分类），**不存放 PDF 等大体积原文件**。
- **两级去重与状态升级**：基于 DOI / arXiv ID / URL 与标题指纹去重，并在预印本正式发表时自动更新会议或期刊出处。
- **零第三方依赖**：纯 Python 3.12 标准库实现，通过 GitHub Actions 定时运行。

## 自部署配置

Fork 本仓库后，在 `Settings -> Actions -> General -> Workflow permissions` 开启 **Read and write permissions**，并按需在 `Settings -> Secrets and variables -> Actions` 配置：

| Secret | 必填 | 说明 |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | 可选 | Google AI Studio API Key，用于生成中文简介、评分与分类（未配置时自动降级为规则元数据） |
| `OPENALEX_API_KEY` | 可选 | OpenAlex 免费 Key，用于提升共享 Runner IP 下的请求稳定性 |
| `GITEE_TOKEN` | 可选 | 镜像仓库私人令牌（需与 `GITEE_REPO` 同时配置） |
| `GITEE_REPO` | 可选 | 镜像仓库 HTTPS 地址（如 `https://gitee.com/<owner>/<repo>.git`） |

关键词、数据源和模型列表可在 [`radar/config.toml`](./radar/config.toml) 中调整；定时周期可在 [`.github/workflows/radar.yml`](./.github/workflows/radar.yml) 中调整。
