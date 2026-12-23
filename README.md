# eBPF Paper Daily

自动追踪 **eBPF** 领域学术论文, 顶会录用与工程技术文章的开源日报 (仅保留轻文本元数据, 链接与中文简介, 不存放 PDF 原文件).

> 最后更新 (北京时间): **2026年12月23日 星期三 15:49:34 (UTC+8)** | 本月 CI 统计: 运行 **3** 次, 耗时 **232s** (计费约 **6 分钟**) | [级别与领域分类说明 (GUIDE.md)](./GUIDE.md)

## 往期日报

| 期号 / 日期 | 收录篇数 | CI 耗时 | 更新时间 (北京时间) | 本期关键词 | 链接 |
| :--- | :---: | :---: | :--- | :--- | :---: |
| **2026-12-23** | 16 | - | 2026年12月23日 星期三 14:00:54 (UTC+8) | `gpu_ext` / `BPF arenas` / `Vero` / `VEX` / `ePass` | [查看日报](./daily/2026-12-23.md) |
| **2026-05** | 54 | 100s | 2026年12月23日 星期三 15:48:06 (UTC+8) | `Beeline` / `Heimdall` / `DBdoctor` / `LearnedCache` / `DirectQUIC` | [查看日报](./daily/2026-05.md) |
| **2026-04** | 32 | 68s | 2026年12月23日 星期三 15:42:08 (UTC+8) | `Libra` / `Crab` / `Chamelio` / `BeeQoS` / `TierBPF` | [查看日报](./daily/2026-04.md) |
| **2026-03** | 9 | 13s | 2026年12月23日 星期三 15:17:06 (UTC+8) | `SysOM-AI` / `NCCLbpf` / `RESYSTANCE` / `SPARK` / `eBeeMetrics` | [查看日报](./daily/2026-03.md) |
| **2026-02** | 8 | - | 2026年12月23日 星期三 14:35:34 (UTC+8) | `Fastable` / `Yaksha-Prashna` / `AARM` / `AgentCgroup` / `XLB` | [查看日报](./daily/2026-02.md) |
| **2026-01** | 7 | - | 2026年12月23日 星期三 14:33:03 (UTC+8) | `ProfInfer` / `Modular Intelligence Spaces (MIS)` / `UFS` / `sched_ext` / `eBPF LSM` | [查看日报](./daily/2026-01.md) |

## 追踪方向与收录等级

- **AI × eBPF**: GPU / `gpu_ext` / LLM 推理, AI Agent 安全沙箱与策略搜索, LLM 生成与验证 eBPF
- **内核扩展**: `sched_ext`, `cache_ext`, `autonuma_ext`, `bpf_fault`, `io_uring`, 内核存储与数据库
- **验证与安全**: Verifier 形式化验证, JIT 安全, 溯源安全, 混沌故障注入, TEE 机密计算
- **网络与可观测**: XDP / TC, 持续 Profiling, OpenTelemetry, DPU, 5G / 边缘 / Windows / Wasm

- **级别标识**: `CCF-A / B / C`, `IEEE 期刊/会议`, `ACM 会议`, `USENIX 会议`, `已发表`, `已录用` (arXiv 作者备注), `arXiv 预印本`, `工程博客`.

<details><summary>展开 CCF-A / B / C 自动匹配清单 (可在 radar/config.toml 中增删)</summary>

- **CCF-A**: `SOSP`, `Symposium on Operating Systems Principles`, `OSDI`, `Operating Systems Design and Implementation`, `ASPLOS`, `Architectural Support for Programming Languages and Operating Systems`, `EuroSys`, `USENIX ATC`, `USENIX Annual Technical Conference`, `USENIX FAST`, `File and Storage Technologies`, `SIGCOMM`, `NSDI`, `Networked Systems Design and Implementation`, `INFOCOM`, `WWW`, `International World Wide Web Conference`, `The Web Conference`, `CCS`, `Computer and Communications Security`, `IEEE Symposium on Security and Privacy`, `USENIX Security`, `NDSS`, `Network and Distributed System Security`, `SIGMOD`, `VLDB`, `PVLDB`, `ICDE`, `PLDI`, `POPL`, `OOPSLA`, `Object-Oriented Programming Systems, Languages, and Applications`, `ICSE`, `International Conference on Software Engineering`, `FSE`, `Foundations of Software Engineering`, `ASE`, `Automated Software Engineering`, `ISSTA`, `International Symposium on Software Testing and Analysis`, `ISCA`, `MICRO`, `HPCA`, `PPoPP`, `RTSS`, `Real-Time Systems Symposium`, `Design Automation Conference`, `International Conference for High Performance Computing, Networking, Storage, and Analysis`, `IEEE/ACM Transactions on Networking`, `IEEE Journal on Selected Areas in Communications`, `ACM Transactions on Computer Systems`, `ACM Transactions on Storage`, `ACM Transactions on Architecture and Code Optimization`, `IEEE Transactions on Dependable and Secure Computing`, `IEEE Transactions on Information Forensics and Security`, `IEEE Transactions on Computers`, `IEEE Transactions on Parallel and Distributed Systems`, `IEEE Transactions on Software Engineering`, `ACM Transactions on Programming Languages and Systems`
- **CCF-B**: `CoNEXT`, `IMC`, `Internet Measurement Conference`, `ICNP`, `SoCC`, `Symposium on Cloud Computing`, `Middleware`, `VEE`, `SYSTOR`, `HPDC`, `International Conference on Supercomputing`, `PACT`, `Parallel Architectures and Compilation Techniques`, `RAID`, `ACSAC`, `ESORICS`, `EuroS&P`, `IEEE European Symposium on Security and Privacy`, `DSN`, `LCTES`, `CGO`, `ICDCS`, `IPDPS`, `SRDS`, `IEEE Transactions on Cloud Computing`, `Computer Networks`, `Computers & Security`, `IEEE Transactions on Mobile Computing`, `ACM Transactions on Embedded Computing Systems`, `ACM Transactions on Internet Technology`
- **CCF-C**: `ICDCN`, `Distributed Computing and Networking`, `ISPASS`, `IEEE International Symposium on Performance Analysis of Systems and Software`, `WCNC`, `IEEE Wireless Communications and Networking Conference`, `IEEE Transactions on Network and Service Management`, `TNSM`, `APNet`, `HotNets`, `HotOS`, `HotStorage`, `NOMS`, `LCN`, `Journal of Network and Computer Applications`

</details>

## 自部署与按时间段回溯

- **GitHub Secrets** (全部可选): `GEMINI_API_KEY` (中文简介与分类), `OPENALEX_API_KEY` (提升 OpenAlex 配额), `GITEE_TOKEN` + `GITEE_REPO` (镜像同步).
- **定时与历史回溯**: 默认按 `.github/workflows/radar.yml` 中的定时计划自动更新; 如需批量回溯历史月份, 在 `radar/config.toml` 的 `[schedule]` 填好 `months` 或 `ranges`, 推上去后在 Actions 页面点一次 `Run workflow` 即可在单次 CI 中全部抓完 (已抓期号自动跳过).
