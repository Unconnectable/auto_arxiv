# eBPF 论文与技术动态总目录

> 最后更新（北京时间）：**2026年12月23日 星期三 14:00:54 (UTC+8)** | 累计收录：**19** 篇

## 方向概览

| 方向 | 收录数 | 覆盖范围 | 快速跳转 |
| :--- | :---: | :--- | :--- |
| **AI × eBPF** | 0 | AI 基础设施（GPU / 推理 / RDMA）、LLM Agent 安全沙箱与 AI 生成/验证 eBPF | [查看](#ai-ebpf) |
| **内核扩展** | 6 | sched_ext、cache_ext、autonuma_ext、bpf_fault、io_uring 与内核存储/数据库 | [查看](#kernel-ext) |
| **验证与安全** | 5 | Verifier 形式化验证、JIT 安全、混沌故障注入与 TEE 机密计算隔离 | [查看](#verify-sec) |
| **网络与可观测** | 8 | XDP / TC、持续 Profiling、OpenTelemetry、DPU 卸载、5G / 边缘 / Windows / Wasm | [查看](#net-obs) |

## 按期归档

- [2026-12-23](archive/2026-12/2026-12-23.md)

## 最新收录（Top 20）

| 发布日期 | 标题与链接 | 方向 | 机构 / 出处 | 评分 | 简介 |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 2027-04-10 | [Safe and Programmable OS-Level GPU Resource Management with eBPF](https://doi.org/10.1145/3845814.3850045)<br/>[原文](https://doi.org/10.1145/3845814.3850045) | 内核扩展 | University of California, Santa Cruz / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | 5/5 | 提出 gpu_ext 系统，利用 eBPF 实现安全、动态且全栈的操作系统级 GPU 资源管理。 |
| 2027-04-10 | [Formalizing the User-Kernel Shared-Memory Boundary: The C/LKMM Compound Model](https://doi.org/10.1145/3845814.3850055)<br/>[原文](https://doi.org/10.1145/3845814.3850055) | 验证与安全 | University of Utah / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | 5/5 | 建立首个跨越用户态与内核态共享内存边界的形式化内存模型 C/LKMM 复合模型。 |
| 2027-04-10 | [From Specification to Kernel Commit: Verified Code Generation on Real-World Systems](https://doi.org/10.1145/3845814.3850060)<br/>[原文](https://doi.org/10.1145/3845814.3850060) | 验证与安全 | ETH Zurich / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | 5/5 | 提出包含 Linux 内核 eBPF 验证器等真实系统任务的验证代码生成基准测试 Vero。 |
| 2027-01-03 | [VEX: Memory-Efficient Programmable Packet Scheduling in eBPF](https://doi.org/10.1145/3861277.3861294)<br/>[原文](https://doi.org/10.1145/3861277.3861294) | 网络与可观测 | Eindhoven University of Technology / International Conference on Distributed Computing and Networking (ICDCN) | 4/5 | 提出基于 eBPF/XDP 的高效可编程报文调度器 VEX，解决 PIFO 内存无限增长与饥饿问题。 |
| 2027-01-03 | [Characterising Per-Slice UPF Forwarding Delay in Containerised 5G Core Networks: A Kernel-Level Measurement Study](https://doi.org/10.1145/3861277.3861296)<br/>[原文](https://doi.org/10.1145/3861277.3861296) | 网络与可观测 | Motilal Nehru National Institute of Technology / International Conference on Distributed Computing and Networking (ICDCN) | 4/5 | 利用 TC-BPF 仪器化框架实现了容器化 5G 核心网中每切片 UPF 转发延迟的内核级测量。 |
| 2026-12-30 | [Explainable Bayesian Network-Based Dynamic Security Risk Quantification Framework with Threat Prediction for Cloud-Native Application Environments](https://doi.org/10.58346/jowua.2026.i4.309)<br/>[原文](https://doi.org/10.58346/jowua.2026.i4.309) | 验证与安全 | INTI International University / Journal of Wireless Mobile Networks, Ubiquitous Computing, and Dependable Applications | 3/5 | 提出结合 eBPF 网络遥测与动态贝叶斯网络的云原生应用环境安全风险量化与威胁预测框架。 |
| 2026-12-22 | [How we built UDP flood protection for Cloudflare Realtime](https://blog.cloudflare.com/dos-protection-stun-turn/)<br/>[原文](https://blog.cloudflare.com/dos-protection-stun-turn/) | 网络与可观测 | Cloudflare eBPF | 4/5 | Cloudflare 利用 eBPF 构建了针对实时服务 STUN/TURN 的低延迟 UDP 泛洪保护网络过滤器。 |
| 2026-12-21 | [Tell the Kernel, Don't Bypass It: code and data](https://doi.org/10.5281/zenodo.25504174)<br/>[原文](https://doi.org/10.5281/zenodo.25504174) | 内核扩展 | Lebanese International University / Zenodo (CERN European Organization for Nuclear Research) | 3/5 | 提供“Tell the Kernel, Don't Bypass It”论文相关的代码、eBPF 记录器及内核模块制品。 |
| 2026-12-21 | [Experimental Dataset and Artifacts for Multi-Layer Linux Observability in Memory-Related Software Aging Diagnosis](https://doi.org/10.5281/zenodo.25506260)<br/>[原文](https://doi.org/10.5281/zenodo.25506260) | 网络与可观测 | Universidade Federal de Sergipe / Zenodo (CERN European Organization for Nuclear Research) | 2/5 | 提供用于多层 Linux 可观测性研究的实验数据集与工件，包含基于 eBPF/bpftrace 的内核级事件追踪。 |
| 2026-12-20 | [ePass: Verifier-Cooperative Rewriting and Runtime Enforcement for eBPF Programs](https://arxiv.org/abs/2612.33756)<br/>[原文](https://arxiv.org/abs/2612.33756) · [PDF](https://arxiv.org/pdf/2612.33756v1) · [代码](https://github.com/OrderLab/ePass) | 内核扩展 | arXiv | 5/5 | 提出 verifier-cooperative 重写与运行时强制机制 ePass，解决 eBPF 静态验证器过于保守的问题。 |
| 2026-12-18 | [Coverage Illusion: Measuring Android TLS Instrumentation Gaps](https://arxiv.org/abs/2612.31216)<br/>[原文](https://arxiv.org/abs/2612.31216) · [PDF](https://arxiv.org/pdf/2612.31216v1) | 网络与可观测 | arXiv | 4/5 | 设计并构建了基于 eBPF 的 Advaita 框架，解决 Android TLS 插桩不全的问题。 |
| 2026-12-18 | [bpfix-adversarial: scoring eBPF verifier diagnostics against developers' fixes](https://arxiv.org/abs/2612.30048)<br/>[原文](https://arxiv.org/abs/2612.30048) · [PDF](https://arxiv.org/pdf/2612.30048v1) | 内核扩展 | arXiv | 3/5 | 评估并分析了 Linux 内核 eBPF 验证器诊断错误位置与开发者实际修复代码之间的对应关系。 |
| 2026-12-18 | [HTTP/2 upload blocking and timeout measurements on two Linux guests](https://doi.org/10.5281/zenodo.25398667)<br/>[原文](https://doi.org/10.5281/zenodo.25398667) | 网络与可观测 | Zenodo (CERN European Organization for Nuclear Research) | 3/5 | 提供了基于 eBPF 的 HTTP/2 选择性上传阻塞测量实验数据与构件。 |
| 2026-12-17 | [autonuma_ext: Memory Protection Keys as an Immediate Signal for Extensible NUMA Balancing](https://arxiv.org/abs/2612.28865)<br/>[原文](https://arxiv.org/abs/2612.28865) · [PDF](https://arxiv.org/pdf/2612.28865v1) | 内核扩展 | Institut national de recherche en sciences et technologies du numérique / arXiv | 4/5 | 提出 autonuma_ext，利用内存保护键实现立即可用的可扩展 NUMA 平衡机制。 |
| 2026-12-16 | [zapOS: A Framework for OS Evolution](https://arxiv.org/abs/2612.26896)<br/>[原文](https://arxiv.org/abs/2612.26896) · [PDF](https://arxiv.org/pdf/2612.26896v1) | 内核扩展 | The University of Texas at Austin / arXiv | 4/5 | 提出 zapOS 操作系统设计模式，支持智能体驱动的策略搜索与运行时内核策略演进。 |
| 2026-12-15 | [Rethinking Capture for Security-Oriented Provenance](https://arxiv.org/abs/2612.23988)<br/>[原文](https://arxiv.org/abs/2612.23988) · [PDF](https://arxiv.org/pdf/2612.23988v1) | 验证与安全 | arXiv | 4/5 | 重新审视了 Linux 安全导向溯源系统中基于 eBPF 的内核事件捕获点选择与建模方法。 |
| 2026-12-15 | [An Agent-Assisted Modular Linux Malware Detection Platform Using YARA, eBPF, and Host Telemetry](https://arxiv.org/abs/2612.23934)<br/>[原文](https://arxiv.org/abs/2612.23934) · [PDF](https://arxiv.org/pdf/2612.23934v1) | 验证与安全 | arXiv | 3/5 | 提出结合 YARA 签名、eBPF 运行时感知与主机遥测关联的模块化 Linux 恶意软件检测平台。 |
| 2026-12-14 | [AgentTax: Understanding AI Coding Agents as an Emerged Systems Workload](https://arxiv.org/abs/2612.22614)<br/>[原文](https://arxiv.org/abs/2612.22614) · [PDF](https://arxiv.org/pdf/2612.22614v1) | 网络与可观测 | arXiv | 4/5 | 通过 eBPF 追踪分析 AI 编码 Agent 作为新兴系统工作负载对共享集群带来的额外负载（Agent Tax）。 |
| 2026-12-14 | [Programmable Flow Protection is now generally available](https://blog.cloudflare.com/programmable-flow-protection-ga/)<br/>[原文](https://blog.cloudflare.com/programmable-flow-protection-ga/) | 网络与可观测 | Cloudflare eBPF | 4/5 | Cloudflare 推出的可编程流保护（Programmable Flow Protection）正式一般可用，利用 eBPF 防御自定义协议 DDoS。 |

<a id="ai-ebpf"></a>
## AI × eBPF（0）

*AI 基础设施（GPU / 推理 / RDMA）、LLM Agent 安全沙箱与 AI 生成/验证 eBPF*

- 暂无条目

<a id="kernel-ext"></a>
## 内核扩展（6）

*sched_ext、cache_ext、autonuma_ext、bpf_fault、io_uring 与内核存储/数据库*

| 发布日期 | 标题与链接 | 机构 / 出处 | 标签 | 简介 |
| :---: | :--- | :--- | :--- | :--- |
| 2027-04-10 | [Safe and Programmable OS-Level GPU Resource Management with eBPF](https://doi.org/10.1145/3845814.3850045)<br/>[原文](https://doi.org/10.1145/3845814.3850045) | University of California, Santa Cruz / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | `gpu_ext` `eBPF` `GPU resource management` | 提出 gpu_ext 系统，利用 eBPF 实现安全、动态且全栈的操作系统级 GPU 资源管理。 |
| 2026-12-21 | [Tell the Kernel, Don't Bypass It: code and data](https://doi.org/10.5281/zenodo.25504174)<br/>[原文](https://doi.org/10.5281/zenodo.25504174) | Lebanese International University / Zenodo (CERN European Organization for Nuclear Research) | `llama.cpp` `eBPF recorder` `memory-mapped LLM` | 提供“Tell the Kernel, Don't Bypass It”论文相关的代码、eBPF 记录器及内核模块制品。 |
| 2026-12-20 | [ePass: Verifier-Cooperative Rewriting and Runtime Enforcement for eBPF Programs](https://arxiv.org/abs/2612.33756)<br/>[原文](https://arxiv.org/abs/2612.33756) · [PDF](https://arxiv.org/pdf/2612.33756v1) · [代码](https://github.com/OrderLab/ePass) | arXiv | `eBPF` `verifier` `SSA` | 提出 verifier-cooperative 重写与运行时强制机制 ePass，解决 eBPF 静态验证器过于保守的问题。 |
| 2026-12-18 | [bpfix-adversarial: scoring eBPF verifier diagnostics against developers' fixes](https://arxiv.org/abs/2612.30048)<br/>[原文](https://arxiv.org/abs/2612.30048) · [PDF](https://arxiv.org/pdf/2612.30048v1) | arXiv | `eBPF` `verifier` `diagnostic` | 评估并分析了 Linux 内核 eBPF 验证器诊断错误位置与开发者实际修复代码之间的对应关系。 |
| 2026-12-17 | [autonuma_ext: Memory Protection Keys as an Immediate Signal for Extensible NUMA Balancing](https://arxiv.org/abs/2612.28865)<br/>[原文](https://arxiv.org/abs/2612.28865) · [PDF](https://arxiv.org/pdf/2612.28865v1) | Institut national de recherche en sciences et technologies du numérique / arXiv | `autonuma_ext` `NUMA balancing` `memory protection keys` | 提出 autonuma_ext，利用内存保护键实现立即可用的可扩展 NUMA 平衡机制。 |
| 2026-12-16 | [zapOS: A Framework for OS Evolution](https://arxiv.org/abs/2612.26896)<br/>[原文](https://arxiv.org/abs/2612.26896) · [PDF](https://arxiv.org/pdf/2612.26896v1) | The University of Texas at Austin / arXiv | `zapOS` `OS evolution` `policy search` | 提出 zapOS 操作系统设计模式，支持智能体驱动的策略搜索与运行时内核策略演进。 |

<a id="verify-sec"></a>
## 验证与安全（5）

*Verifier 形式化验证、JIT 安全、混沌故障注入与 TEE 机密计算隔离*

| 发布日期 | 标题与链接 | 机构 / 出处 | 标签 | 简介 |
| :---: | :--- | :--- | :--- | :--- |
| 2027-04-10 | [Formalizing the User-Kernel Shared-Memory Boundary: The C/LKMM Compound Model](https://doi.org/10.1145/3845814.3850055)<br/>[原文](https://doi.org/10.1145/3845814.3850055) | University of Utah / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | `C/LKMM` `shared memory` `io_uring` | 建立首个跨越用户态与内核态共享内存边界的形式化内存模型 C/LKMM 复合模型。 |
| 2027-04-10 | [From Specification to Kernel Commit: Verified Code Generation on Real-World Systems](https://doi.org/10.1145/3845814.3850060)<br/>[原文](https://doi.org/10.1145/3845814.3850060) | ETH Zurich / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | `Vero` `eBPF verifier` `verified code generation` | 提出包含 Linux 内核 eBPF 验证器等真实系统任务的验证代码生成基准测试 Vero。 |
| 2026-12-30 | [Explainable Bayesian Network-Based Dynamic Security Risk Quantification Framework with Threat Prediction for Cloud-Native Application Environments](https://doi.org/10.58346/jowua.2026.i4.309)<br/>[原文](https://doi.org/10.58346/jowua.2026.i4.309) | INTI International University / Journal of Wireless Mobile Networks, Ubiquitous Computing, and Dependable Applications | `eBPF` `cloud-native` `Bayesian Network` | 提出结合 eBPF 网络遥测与动态贝叶斯网络的云原生应用环境安全风险量化与威胁预测框架。 |
| 2026-12-15 | [Rethinking Capture for Security-Oriented Provenance](https://arxiv.org/abs/2612.23988)<br/>[原文](https://arxiv.org/abs/2612.23988) · [PDF](https://arxiv.org/pdf/2612.23988v1) | arXiv | `eBPF` `provenance` `LSM` | 重新审视了 Linux 安全导向溯源系统中基于 eBPF 的内核事件捕获点选择与建模方法。 |
| 2026-12-15 | [An Agent-Assisted Modular Linux Malware Detection Platform Using YARA, eBPF, and Host Telemetry](https://arxiv.org/abs/2612.23934)<br/>[原文](https://arxiv.org/abs/2612.23934) · [PDF](https://arxiv.org/pdf/2612.23934v1) | arXiv | `eBPF` `YARA` `malware detection` | 提出结合 YARA 签名、eBPF 运行时感知与主机遥测关联的模块化 Linux 恶意软件检测平台。 |

<a id="net-obs"></a>
## 网络与可观测（8）

*XDP / TC、持续 Profiling、OpenTelemetry、DPU 卸载、5G / 边缘 / Windows / Wasm*

| 发布日期 | 标题与链接 | 机构 / 出处 | 标签 | 简介 |
| :---: | :--- | :--- | :--- | :--- |
| 2027-01-03 | [VEX: Memory-Efficient Programmable Packet Scheduling in eBPF](https://doi.org/10.1145/3861277.3861294)<br/>[原文](https://doi.org/10.1145/3861277.3861294) | Eindhoven University of Technology / International Conference on Distributed Computing and Networking (ICDCN) | `eBPF` `XDP` `PIFO` | 提出基于 eBPF/XDP 的高效可编程报文调度器 VEX，解决 PIFO 内存无限增长与饥饿问题。 |
| 2027-01-03 | [Characterising Per-Slice UPF Forwarding Delay in Containerised 5G Core Networks: A Kernel-Level Measurement Study](https://doi.org/10.1145/3861277.3861296)<br/>[原文](https://doi.org/10.1145/3861277.3861296) | Motilal Nehru National Institute of Technology / International Conference on Distributed Computing and Networking (ICDCN) | `TC-BPF` `5G Core` `UPF` | 利用 TC-BPF 仪器化框架实现了容器化 5G 核心网中每切片 UPF 转发延迟的内核级测量。 |
| 2026-12-22 | [How we built UDP flood protection for Cloudflare Realtime](https://blog.cloudflare.com/dos-protection-stun-turn/)<br/>[原文](https://blog.cloudflare.com/dos-protection-stun-turn/) | Cloudflare eBPF | `Cloudflare Realtime` `eBPF` `UDP flood protection` | Cloudflare 利用 eBPF 构建了针对实时服务 STUN/TURN 的低延迟 UDP 泛洪保护网络过滤器。 |
| 2026-12-21 | [Experimental Dataset and Artifacts for Multi-Layer Linux Observability in Memory-Related Software Aging Diagnosis](https://doi.org/10.5281/zenodo.25506260)<br/>[原文](https://doi.org/10.5281/zenodo.25506260) | Universidade Federal de Sergipe / Zenodo (CERN European Organization for Nuclear Research) | `eBPF` `bpftrace` `Linux observability` | 提供用于多层 Linux 可观测性研究的实验数据集与工件，包含基于 eBPF/bpftrace 的内核级事件追踪。 |
| 2026-12-18 | [Coverage Illusion: Measuring Android TLS Instrumentation Gaps](https://arxiv.org/abs/2612.31216)<br/>[原文](https://arxiv.org/abs/2612.31216) · [PDF](https://arxiv.org/pdf/2612.31216v1) | arXiv | `Android` `TLS` `eBPF` | 设计并构建了基于 eBPF 的 Advaita 框架，解决 Android TLS 插桩不全的问题。 |
| 2026-12-18 | [HTTP/2 upload blocking and timeout measurements on two Linux guests](https://doi.org/10.5281/zenodo.25398667)<br/>[原文](https://doi.org/10.5281/zenodo.25398667) | Zenodo (CERN European Organization for Nuclear Research) | `HTTP/2` `eBPF` `traffic-blocking` | 提供了基于 eBPF 的 HTTP/2 选择性上传阻塞测量实验数据与构件。 |
| 2026-12-14 | [AgentTax: Understanding AI Coding Agents as an Emerged Systems Workload](https://arxiv.org/abs/2612.22614)<br/>[原文](https://arxiv.org/abs/2612.22614) · [PDF](https://arxiv.org/pdf/2612.22614v1) | arXiv | `AgentTax` `AI coding agents` `eBPF traces` | 通过 eBPF 追踪分析 AI 编码 Agent 作为新兴系统工作负载对共享集群带来的额外负载（Agent Tax）。 |
| 2026-12-14 | [Programmable Flow Protection is now generally available](https://blog.cloudflare.com/programmable-flow-protection-ga/)<br/>[原文](https://blog.cloudflare.com/programmable-flow-protection-ga/) | Cloudflare eBPF | `Cloudflare` `eBPF` `DDoS protection` | Cloudflare 推出的可编程流保护（Programmable Flow Protection）正式一般可用，利用 eBPF 防御自定义协议 DDoS。 |
