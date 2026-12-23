# 最新一期 eBPF 日报（2026-12-23）

- **更新时间（北京时间）**：2026年12月23日 星期三 14:00:54 (UTC+8)
- **本期收录**：19 篇（已过滤无关条目 3 条）
- **正式发表更新**：0 篇
- **摘要模型**：`gemini-3.5-flash-lite`
- **导航**：[返回日报主页](./README.md) · [本期永久归档](./daily/2026-12-23.md)

## 本期导读

本期收录的 eBPF 相关研究聚焦于内核扩展、安全验证以及网络可观测性等核心领域。代表性工作涵盖了利用 eBPF 实现操作系统级 GPU 资源管理、可编程报文调度、eBPF 验证器与安全性增强，以及云原生环境下的流量防护与性能测量。整体展现了 eBPF 技术在系统演进、安全审计和高效网络处理中的深度应用。

**本期关键词**：`gpu_ext` / `BPF arenas` / `Vero` / `VEX` / `ePass` / `Advaita`

## 本期速览

| 评分 | 方向 | 标题 | 出处 / 机构 | 一句话简介 |
| :---: | :---: | :--- | :--- | :--- |
| `5/5` | AI × eBPF | [Safe and Programmable OS-Level GPU Resource Management with eBPF](https://doi.org/10.1145/3845814.3850045) | University of California, Santa Cruz / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | 提出 gpu_ext 系统，利用 eBPF 实现安全、动态且全栈的操作系统级 GPU 资源管理。 |
| `5/5` | 验证与安全 | [Formalizing the User-Kernel Shared-Memory Boundary: The C/LKMM Compound Model](https://doi.org/10.1145/3845814.3850055) | University of Utah / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | 建立首个跨越用户态与内核态共享内存边界的形式化内存模型 C/LKMM 复合模型。 |
| `5/5` | AI × eBPF | [From Specification to Kernel Commit: Verified Code Generation on Real-World Systems](https://doi.org/10.1145/3845814.3850060) | ETH Zurich / International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | 提出包含 Linux 内核 eBPF 验证器等真实系统任务的验证代码生成基准测试 Vero。 |
| `5/5` | 内核扩展 | [ePass: Verifier-Cooperative Rewriting and Runtime Enforcement for eBPF Programs](https://arxiv.org/abs/2612.33756) | arXiv | 提出 verifier-cooperative 重写与运行时强制机制 ePass，解决 eBPF 静态验证器过于保守的问题。 |
| `4/5` | 网络与可观测 | [VEX: Memory-Efficient Programmable Packet Scheduling in eBPF](https://doi.org/10.1145/3861277.3861294) | Eindhoven University of Technology / International Conference on Distributed Computing and Networking (ICDCN) | 提出基于 eBPF/XDP 的高效可编程报文调度器 VEX，解决 PIFO 内存无限增长与饥饿问题。 |
| `4/5` | 网络与可观测 | [Characterising Per-Slice UPF Forwarding Delay in Containerised 5G Core Networks: A Kernel-Level Measurement Study](https://doi.org/10.1145/3861277.3861296) | Motilal Nehru National Institute of Technology / International Conference on Distributed Computing and Networking (ICDCN) | 利用 TC-BPF 仪器化框架实现了容器化 5G 核心网中每切片 UPF 转发延迟的内核级测量。 |
| `4/5` | 网络与可观测 | [How we built UDP flood protection for Cloudflare Realtime](https://blog.cloudflare.com/dos-protection-stun-turn/) | Cloudflare eBPF | Cloudflare 利用 eBPF 构建了针对实时服务 STUN/TURN 的低延迟 UDP 泛洪保护网络过滤器。 |
| `4/5` | 网络与可观测 | [Coverage Illusion: Measuring Android TLS Instrumentation Gaps](https://arxiv.org/abs/2612.31216) | arXiv | 设计并构建了基于 eBPF 的 Advaita 框架，解决 Android TLS 插桩不全的问题。 |
| `4/5` | 内核扩展 | [autonuma_ext: Memory Protection Keys as an Immediate Signal for Extensible NUMA Balancing](https://arxiv.org/abs/2612.28865) | Institut national de recherche en sciences et technologies du numérique / arXiv | 提出 autonuma_ext，利用内存保护键实现立即可用的可扩展 NUMA 平衡机制。 |
| `4/5` | AI × eBPF | [zapOS: A Framework for OS Evolution](https://arxiv.org/abs/2612.26896) | The University of Texas at Austin / arXiv | 提出 zapOS 操作系统设计模式，支持智能体驱动的策略搜索与运行时内核策略演进。 |
| `4/5` | 验证与安全 | [Rethinking Capture for Security-Oriented Provenance](https://arxiv.org/abs/2612.23988) | arXiv | 重新审视了 Linux 安全导向溯源系统中基于 eBPF 的内核事件捕获点选择与建模方法。 |
| `4/5` | AI × eBPF | [AgentTax: Understanding AI Coding Agents as an Emerged Systems Workload](https://arxiv.org/abs/2612.22614) | arXiv | 通过 eBPF 追踪分析 AI 编码 Agent 作为新兴系统工作负载对共享集群带来的额外负载（Agent Tax）。 |
| `4/5` | 网络与可观测 | [Programmable Flow Protection is now generally available](https://blog.cloudflare.com/programmable-flow-protection-ga/) | Cloudflare eBPF | Cloudflare 推出的可编程流保护（Programmable Flow Protection）正式一般可用，利用 eBPF 防御自定义协议 DDoS。 |
| `3/5` | 验证与安全 | [Explainable Bayesian Network-Based Dynamic Security Risk Quantification Framework with Threat Prediction for Cloud-Native Application Environments](https://doi.org/10.58346/jowua.2026.i4.309) | INTI International University / Journal of Wireless Mobile Networks, Ubiquitous Computing, and Dependable Applications | 提出结合 eBPF 网络遥测与动态贝叶斯网络的云原生应用环境安全风险量化与威胁预测框架。 |
| `3/5` | AI × eBPF | [Tell the Kernel, Don't Bypass It: code and data](https://doi.org/10.5281/zenodo.25504174) | Lebanese International University / Zenodo (CERN European Organization for Nuclear Research) | 提供“Tell the Kernel, Don't Bypass It”论文相关的代码、eBPF 记录器及内核模块制品。 |
| `3/5` | 内核扩展 | [bpfix-adversarial: scoring eBPF verifier diagnostics against developers' fixes](https://arxiv.org/abs/2612.30048) | arXiv | 评估并分析了 Linux 内核 eBPF 验证器诊断错误位置与开发者实际修复代码之间的对应关系。 |
| `3/5` | 网络与可观测 | [HTTP/2 upload blocking and timeout measurements on two Linux guests](https://doi.org/10.5281/zenodo.25398667) | Zenodo (CERN European Organization for Nuclear Research) | 提供了基于 eBPF 的 HTTP/2 选择性上传阻塞测量实验数据与构件。 |
| `3/5` | 验证与安全 | [An Agent-Assisted Modular Linux Malware Detection Platform Using YARA, eBPF, and Host Telemetry](https://arxiv.org/abs/2612.23934) | arXiv | 提出结合 YARA 签名、eBPF 运行时感知与主机遥测关联的模块化 Linux 恶意软件检测平台。 |
| `2/5` | 网络与可观测 | [Experimental Dataset and Artifacts for Multi-Layer Linux Observability in Memory-Related Software Aging Diagnosis](https://doi.org/10.5281/zenodo.25506260) | Universidade Federal de Sergipe / Zenodo (CERN European Organization for Nuclear Research) | 提供用于多层 Linux 可观测性研究的实验数据集与工件，包含基于 eBPF/bpftrace 的内核级事件追踪。 |

## AI × eBPF（5）

### 1. [Safe and Programmable OS-Level GPU Resource Management with eBPF](https://doi.org/10.1145/3845814.3850045)
- **类型**：论文 | **出处**：International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | **发布**：2027-04-10 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`5/5`
- **作者**：Yusheng Zheng, Tong Yu, Yiwei Yang, Minghui Jiang, Xiangyu Gao et al. | **机构**：University of California, Santa Cruz / Alibaba Group (China) / University of Washington
- **链接**：[原文](https://doi.org/10.1145/3845814.3850045) | **标签**：`gpu_ext` `eBPF` `GPU resource management` `OS kernel`
- **一句话简介**：提出 gpu_ext 系统，利用 eBPF 实现安全、动态且全栈的操作系统级 GPU 资源管理。
- **内容概要**：通过引入 eBPF 机制使 GPU 策略能够观察设备和应用状态并控制底层硬件。结果表明该系统满足 AI 智能体自动优化 GPU 资源管理所需的安全性、动态性和全栈控制能力。

<details><summary>展开原文摘要</summary>

GPU resource management policies govern how a system places memory and schedules GPU tasks. They play an important role in determining application performance, and the ideal policy for a given deployment often depends on low-level details such as the application, workloads, and hardware. AI agents would make it possible to automatically optimize GPU resource management policies, but require three properties of a system: safety, to ensure that a broken policy cannot cause a system crash; dynamism, to enable policy changes without restarts; and full-stack, to ensure that the policy can observe device and application states and control low-level hardware. Unfortunately, existing techniques for GPU resource management fail to meet these needs. We introduce gpu_ext, a new system that provides an OS interface for GPU resource management that is safe, dynamic, and full-stack by turning to eBPF: gpu_ext policies include eBPF callback functions that the system invokes on a specified event (e.g., when code reaches a function). The system includes a novel execution model that separates the effect of a callback from its triggering event. Namely, gpu_ext supports policies that asynchronously transition resources between states, potentially invoking multiple transitions at a single point-in-time. We implemented gpu_ext on the Linux NVIDIA GPU driver and find that AI-generated policies imp...

</details>

### 2. [From Specification to Kernel Commit: Verified Code Generation on Real-World Systems](https://doi.org/10.1145/3845814.3850060)
- **类型**：论文 | **出处**：International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | **发布**：2027-04-10 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`5/5`
- **作者**：Hao Sun, Zenan Li, Cong Li, Zhendong Su | **机构**：ETH Zurich
- **链接**：[原文](https://doi.org/10.1145/3845814.3850060) | **标签**：`Vero` `eBPF verifier` `verified code generation` `LLM`
- **一句话简介**：提出包含 Linux 内核 eBPF 验证器等真实系统任务的验证代码生成基准测试 Vero。
- **内容概要**：通过评估由编码 Agent 生成的实现与正确性证明，测试模型在安全性与正确性关键项目上的表现。结果表明 Vero 为实际系统任务的正确性构造软件提供了评估基准。

<details><summary>展开原文摘要</summary>

Verified code generation, in which an LLM produces both an implementation and a correctness proof, offers a promising path toward correct-by-construction software. Prior evaluations report that LLM capability remains unsatisfactory, but they test models in a bare-model setting that no longer reflects how LLMs are deployed in practice, e.g., as coding agents. We re-evaluate existing benchmarks and find that coding agents solve nearly all tasks derived from well-studied sources such as programming contests. This raises the question of whether such success extends to real-world systems tasks. We present Vero, a benchmark of 103 verified code generation tasks drawn from three security- and correctness-critical projects: the Linux kernel eBPF verifier, the LLVM compiler, and the seL4 microkernel. Each task is real-world, encodes a new specification, and is valuable to solve in that a correct solution directly benefits the upstream project. We evaluate three coding agents; the strongest solves only 3 of the 103 tasks, establishing that real-world verified code generation remains an open problem. Notably, one agent-discovered solution to a Vero task has been merged into the Linux kernel, replacing a 20-line algorithm proposed by domain experts with a 4-line provably correct one. The unsolved tasks provide concrete targets for future work.

</details>

### 3. [zapOS: A Framework for OS Evolution](https://arxiv.org/abs/2612.26896)
- **类型**：预印本 | **出处**：arXiv (`cs.OS`) | **发布**：2026-12-16 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Aneesh Durg, Yingqi Cao, Arthur Michener Peters, Sujay Yadalam, Aanya Singh et al. | **机构**：The University of Texas at Austin
- **链接**：[原文](https://arxiv.org/abs/2612.26896) · [PDF](https://arxiv.org/pdf/2612.26896v1) | **标签**：`zapOS` `OS evolution` `policy search` `LLM agents`
- **一句话简介**：提出 zapOS 操作系统设计模式，支持智能体驱动的策略搜索与运行时内核策略演进。
- **内容概要**：通过支持跨子系统的内核状态观察、运行时行为自适应和恢复机制，解决现有扩展框架对策略搜索支持不足的问题。

<details><summary>展开原文摘要</summary>

Prior work has shown that OS resource-management policies specialized to an application, hardware, and environment can substantially outperform general-purpose policies. Production kernels contain hundreds of such policies, offering a vast space of potential specializations. LLM agents can generate, evaluate, and refine these specializations far faster than human experts, a process we call \emph{policy search}. However, existing kernels offer limited support for such search. Many policies lack runtime configuration interfaces or are embedded in the mechanisms they control, and existing extension frameworks such as eBPF were not designed to support policy search. We present zapOS, an OS design pattern for agent-driven policy search and runtime policy evolution. zapOS supports \emph{observation} of kernel state across subsystems, \emph{adaptation} of OS behavior at runtime, and \emph{recovery} of kernel state upon policy revocation. zapOS exploits function boundaries to expose kernel events and state through Observable Queues (\emph{OQueues}) and lets agents replace decision logic with verified eBPF programs or trusted kernel modules through \emph{replaceable functions}. Developer annotations and static analysis identify which functions eBPF policies may replace and what kernel state must be preserved or rebuilt upon revocation. We implement zapOS in Linux and Asterinas, a Rus...

</details>

### 4. [AgentTax: Understanding AI Coding Agents as an Emerged Systems Workload](https://arxiv.org/abs/2612.22614)
- **类型**：预印本 | **出处**：arXiv (`cs.DC`) | **发布**：2026-12-14 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Bintang Dwi Marthen, Yunjia Zheng, Yiyu Liu, Raminder Singh, Manasvita Joshi et al.
- **链接**：[原文](https://arxiv.org/abs/2612.22614) · [PDF](https://arxiv.org/pdf/2612.22614v1) | **标签**：`AgentTax` `AI coding agents` `eBPF traces` `HPC cluster`
- **一句话简介**：通过 eBPF 追踪分析 AI 编码 Agent 作为新兴系统工作负载对共享集群带来的额外负载（Agent Tax）。
- **内容概要**：结合 26 天的 eBPF 登录节点追踪与集群账单记录发现，AI 编码 Agent 显著加重了共享系统的各项组件负载，消耗了大量 GPU 资源。

<details><summary>展开原文摘要</summary>

AI coding agents turn a user's goal into commands, file edits, and job submissions. They have thus become users of shared computer systems, which were designed for humans working at a terminal. A human's pace kept repeated operations on these systems cheap, but agents work much faster. We define the agent tax as the extra load that an agent puts on a shared system beyond what its task requires. We measured the agent tax on a production high-performance computing cluster by joining 26 days of eBPF traces from all eight login nodes with Slurm accounting records. During this period, 33% of login-node users ran an agent, and jobs submitted by agents used 41% of the cluster's GPU-hours. We find that agents add load to every shared component, mostly through operations that were cheap at a human's pace. Agents leave idle sessions holding DRAM on shared hosts, poll the scheduler for job status, repeatedly scan shared storage, request more resources than their jobs use, and repeat mistakes that were already fixed. For example, per active user-day, agents query the scheduler 18 times as often as humans and scan shared storage 41 times as often. These behaviors follow from how agents work, so they are likely to appear on other shared systems as well. Agents can also respond to messages immediately, so a shared system can negotiate with them. We outline a scheduler agent that uses past...

</details>

### 5. [Tell the Kernel, Don't Bypass It: code and data](https://doi.org/10.5281/zenodo.25504174)
- **类型**：代码/数据集 | **出处**：Zenodo (CERN European Organization for Nuclear Research) | **发布**：2026-12-21 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`3/5`
- **作者**：Moayad K. Salloum, Yousef R. Younis, Abdel‐Mehsen Ahmad | **机构**：Lebanese International University
- **链接**：[原文](https://doi.org/10.5281/zenodo.25504174) | **标签**：`llama.cpp` `eBPF recorder` `memory-mapped LLM` `kernel module`
- **一句话简介**：提供“Tell the Kernel, Don't Bypass It”论文相关的代码、eBPF 记录器及内核模块制品。
- **内容概要**：包含了用于研究内存映射 LLM 推理内存悬崖问题的 llama.cpp 补丁、eBPF 记录器、控制器及运行数据。

<details><summary>展开原文摘要</summary>

Code, run scripts, raw run data and analysis for the paper 'Tell the Kernel, Don't Bypass It: The Memory Cliff of Memory-Mapped LLM Inference'. It contains the llama.cpp patches, the eBPF recorder, the controller and kernel module, the run plans with their pre-written expected outcomes, and every run card and per-token counter behind the paper's numbers.

</details>

## 内核扩展（3）

### 1. [ePass: Verifier-Cooperative Rewriting and Runtime Enforcement for eBPF Programs](https://arxiv.org/abs/2612.33756)
- **类型**：预印本 | **出处**：arXiv (`cs.OS, cs.CR`) | **发布**：2026-12-20 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`5/5`
- **作者**：Yiming Xiang, Wanning He, Mehbubul Hasan Al-Quvi, Emmett Witchel, Peng Huang
- **链接**：[原文](https://arxiv.org/abs/2612.33756) · [PDF](https://arxiv.org/pdf/2612.33756v1) · [代码](https://github.com/OrderLab/ePass) | **标签**：`eBPF` `verifier` `SSA` `runtime enforcement`
- **一句话简介**：提出 verifier-cooperative 重写与运行时强制机制 ePass，解决 eBPF 静态验证器过于保守的问题。
- **内容概要**：ePass 将 eBPF 字节码提升到轻量级 SSA 表示并进行重写，使验证器无需修改源码即可接受，同时对静态推理不足之处加入运行时强制。

<details><summary>展开原文摘要</summary>

eBPF has emerged as the de facto solution for kernel extensibility by combining dynamically loaded programs with a static verifier that proves each program safe before it runs. Yet the verifier's analysis is imprecise, and it rejects many valid programs. Its decision also depends on the compiler and the kernel version, so a working program can fail to load after a benign change to either. Static verification also leaves safety gaps: some properties are inherently dynamic, and a verifier bug lets an unsafe program run with kernel privilege. We propose verifier-cooperative transformation, which keeps the verifier as the gatekeeper, rewrites a program's bytecode so that the verifier accepts it without a source change, and adds run-time enforcement where static reasoning is insufficient. We realize this approach in ePass, a compiler library that lifts eBPF bytecode to a lightweight SSA-based IR, applies modular passes that we model and prove correct in Lean 4, and uses the verifier's existing outputs as feedback. By default, the loader links ePass and the kernel is unmodified. ePass can also be built into the kernel, where an administrator forces passes on every program that any loader submits. On Linux 6.12, ePass repairs 182 of 317 falsely rejected programs without inserting checks, repairs every complexity breakage of the tracexec tool that we reproduce, and runs programs tha...

</details>

### 2. [autonuma_ext: Memory Protection Keys as an Immediate Signal for Extensible NUMA Balancing](https://arxiv.org/abs/2612.28865)
- **类型**：预印本 | **出处**：arXiv (`cs.OS`) | **发布**：2026-12-17 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Jean-Pierre Lozi, Yu Liang, Julia Lawall | **机构**：Institut national de recherche en sciences et technologies du numérique
- **链接**：[原文](https://arxiv.org/abs/2612.28865) · [PDF](https://arxiv.org/pdf/2612.28865v1) | **标签**：`autonuma_ext` `NUMA balancing` `memory protection keys` `Linux kernel`
- **一句话简介**：提出 autonuma_ext，利用内存保护键实现立即可用的可扩展 NUMA 平衡机制。
- **内容概要**：通过内存保护键替代传统的内存扫描来检测错位页面，使本地访问永不发生缺页异常，消除了扫描开销并加速了 NUMA 调度。

<details><summary>展开原文摘要</summary>

On NUMA machines, a thread runs faster when its memory is on its own node. The Linux NUMA balancer thus periodically searches for misplaced pages, by scanning the memory of each process. The scan makes pages inaccessible, so that the next access to each page faults. The kernel then migrates a page when its faults come from another node. Faults on scanned pages slow the program down, and occur on both local and remote accesses. The kernel therefore limits the number of pages scanned at a given time, and thus it can take tens of seconds to notice a misplaced page. We show that misplaced pages can be detected using memory protection keys, eliminating the scan and making only remote accesses fault. Our kernel tags memory with a key for the node on which the memory is located, such that each thread may only access memory that has the key of its own node. Local accesses then never fault, and a remote access is detected at once. We present autonuma_ext, an extensible NUMA balancer in which eBPF policies decide how to handle each fault. On two machines, each with four NUMA nodes, a policy that migrates memory to the node that accesses it, and later rechecks its decisions, runs 16 parallel programs 1.21$\times$ and 1.38$\times$ faster than NUMA balancing when threads stay on their CPUs, and 1.27$\times$ and 1.32$\times$ faster after we move the threads to another node. On three machi...

</details>

### 3. [bpfix-adversarial: scoring eBPF verifier diagnostics against developers' fixes](https://arxiv.org/abs/2612.30048)
- **类型**：预印本 | **出处**：arXiv (`cs.OS, cs.CR`) | **发布**：2026-12-18 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`3/5`
- **作者**：Seke Kazuru
- **链接**：[原文](https://arxiv.org/abs/2612.30048) · [PDF](https://arxiv.org/pdf/2612.30048v1) | **标签**：`eBPF` `verifier` `diagnostic` `Linux kernel`
- **一句话简介**：评估并分析了 Linux 内核 eBPF 验证器诊断错误位置与开发者实际修复代码之间的对应关系。
- **内容概要**：开发了 Python 评估工具 bpfix-adversarial，对 upstream bpfix 的诊断指向与开发者修复行进行评分，结果显示验证器终端错误定位存在一定局限。

<details><summary>展开原文摘要</summary>

When the Linux kernel verifier rejects an extended Berkeley Packet Filter (eBPF) program, the location named in its terminal error often differs from the source location at which the missing safety obligation should have been established. We present bpfix-adversarial, a Python evaluation harness that scores where eBPF diagnostic tools point against the lines that developers changed to fix the program, and checks whether that answer holds under program rewrites that the verifier still checks. On all 75 cases of upstream bpfix's main split, scored against the lines each developer's fix changes, bpfix's primary location, its arrow, is on the fix in 34 of 74 scorable cases, against 7 expected for a random line. bpfix's arrow always names the line where the kernel verifier stopped, so this result belongs to the verifier; bpfix's own contribution is in its labels, one of which is on the fix in 50 cases, against 13 for as many random lines. On five rejections fixed in public projects, a bpfix label reaches the fix in 4. Under padding that the verifier processes, no tool's reported line moves off the fix. The scores come from one kernel pin, and there is no formal proof that pads and renames preserve semantics. bpfix-adversarial thus lets builders of eBPF diagnostic tools measure, against the fixes developers actually made, how much their tool adds to the line where the verifier sto...

</details>

## 验证与安全（4）

### 1. [Formalizing the User-Kernel Shared-Memory Boundary: The C/LKMM Compound Model](https://doi.org/10.1145/3845814.3850055)
- **类型**：论文 | **出处**：International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS) | **发布**：2027-04-10 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`5/5`
- **作者**：Hastin Kapoor, Soham Bagchi, An Qi Zhang, Soham Sundar Chakraborty, Marco Elver et al. | **机构**：University of Utah / Delft University of Technology / Technische Universität Darmstadt
- **链接**：[原文](https://doi.org/10.1145/3845814.3850055) | **标签**：`C/LKMM` `shared memory` `io_uring` `BPF arenas`
- **一句话简介**：建立首个跨越用户态与内核态共享内存边界的形式化内存模型 C/LKMM 复合模型。
- **内容概要**：针对零拷贝接口（如 io_uring 和 BPF arenas）中 C 内存模型与 Linux 内核内存模型（LKMM）结构不同的问题，通过同步线程关系和栅栏上下文共享将其桥接。

<details><summary>展开原文摘要</summary>

The boundary between an operating-system kernel and its user-space applications has moved into shared memory. Zero-copy interfaces such as io_uring and BPF arenas place shared memory directly between code that obeys the C memory model and code that obeys the Linux Kernel Memory Model (LKMM). No formal model spans this boundary, and the two underlying models are structurally different. C builds happens-before from explicit release-acquire pairs, while the LKMM builds it from preserved program order. We present the C/LKMM compound memory model, the first formal memory model specification of the user-kernel boundary. The compound model takes the LKMM as its structural basis and bridges it with C through two ideas: a synchronize-threads relation that parameterizes synchronization strength by the language of the operations involved, and fence context sharing, which lets a single LKMM fence context participate in multiple synchronizations without leaving its native context. We prove three correctness properties: pure-C programs retain their C semantics, pure-Linux programs retain their LKMM semantics, and shared synchronization primitives are interchangeable across the boundary-and complement them with systematic litmus-test validation. Using the model as a guide, we develop a family of lock-free data structures shared between user-space C and eBPF kernel code over BPF arenas. Fin...

</details>

### 2. [Rethinking Capture for Security-Oriented Provenance](https://arxiv.org/abs/2612.23988)
- **类型**：预印本 | **出处**：arXiv (`cs.CR`) | **发布**：2026-12-15 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Paul Houssel, Omar Anser, Léo Lavaur, Nicolas Dejon, Olivier Levillain et al.
- **链接**：[原文](https://arxiv.org/abs/2612.23988) · [PDF](https://arxiv.org/pdf/2612.23988v1) | **标签**：`eBPF` `provenance` `LSM` `security monitoring`
- **一句话简介**：重新审视了 Linux 安全导向溯源系统中基于 eBPF 的内核事件捕获点选择与建模方法。
- **内容概要**：分析了现有 eBPF 捕获系统在内核执行流中的选择陷阱，建议在 Linux 安全模块（LSM）等关键点捕获以生成健全、简洁的溯源图。

<details><summary>展开原文摘要</summary>

Provenance supports security monitoring and forensics by capturing causal relationships between system objects and representing them as provenance graphs. On Linux, eBPF has become the preferred capture means for provenance, but key design decisions for security-oriented capture remain unsettled: i) where to capture in the kernel execution flow; ii) what kernel hooks to instrument; and iii) how to model objects as graph nodes. We analyze how these choices affect the portability, robustness, performance, and downstream usability of capture systems. We find recurring pitfalls in existing systems, such as unsound graphs due to incomplete node attributes, dangling edges, or kernel objects that cannot be uniquely identified without a patched kernel. From these findings, we derive recommendations for robustly capturing sound and concise graphs: i) capture at the Linux Security Module (LSM) interface, immune to TOCTOU attacks; ii) instrument a curated set of LSM hooks tailored to intrusion detection and forensics; and iii) version objects only on modification and identify them uniquely via an atomic UUID counter. We implement and empirically validate them in RECAP, a configurable LSM-based reference implementation instrumenting 43 LSM hooks. Against state-of-the-art baselines, our recommended design yields sound and $11$--$20\times$ more concise graphs and improves performance by $...

</details>

### 3. [Explainable Bayesian Network-Based Dynamic Security Risk Quantification Framework with Threat Prediction for Cloud-Native Application Environments](https://doi.org/10.58346/jowua.2026.i4.309)
- **类型**：论文 | **出处**：Journal of Wireless Mobile Networks, Ubiquitous Computing, and Dependable Applications | **发布**：2026-12-30 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`3/5`
- **作者**：Arasu Raman, Environments Dr. Arasu Raman, Tharishini Vijayendran, Amanda Billy Berto Madison | **机构**：INTI International University
- **链接**：[原文](https://doi.org/10.58346/jowua.2026.i4.309) | **标签**：`eBPF` `cloud-native` `Bayesian Network` `threat prediction`
- **一句话简介**：提出结合 eBPF 网络遥测与动态贝叶斯网络的云原生应用环境安全风险量化与威胁预测框架。
- **内容概要**：利用 Kubernetes 审计日志与 eBPF 网络遥测数据输入动态贝叶斯网络引擎，借助 SHAP 提供可解释的安全风险量化与预测。

<details><summary>展开原文摘要</summary>

Dynamic attack surfaces produced by cloud-native application environments based on containers, microservices, and Kubernetes orchestration present challenges for traditional static risk assessment approaches. Currently available methods of scoring risks related to vulnerabilities and rules of monitoring assign static risk scores that quickly become irrelevant with increasing workload, changing configurations, and new adversarial tactics, while most machine learning detectors provide little to no transparency for security operations teams. In this paper, we introduce an Explainable Dynamic Security Risk Quantification Framework (XBN-DSRQ) that incorporates a Dynamic Bayesian Network (DBN) inference engine, a SHapley Additive explanation (SHAP) explanation mechanism, and a k-steps-ahead threat prediction capability. Telemetry gathered from Kubernetes admission logs, eBPF-enabled network flow sensors, vulnerability feeds, and IAM audit log feeds is discretized into six causal risk factors - vulnerability exposure, misconfiguration, network exposure, identity risk, behavioral anomaly, and asset criticality - which constitute the conditional probability tables learned using hill-climbing structure learning with Bayesian Information Criterion scoring. The proposed framework was validated on 45 days of 428,713 telemetry event dataset of a simulated environment comprising of 50 micr...

</details>

### 4. [An Agent-Assisted Modular Linux Malware Detection Platform Using YARA, eBPF, and Host Telemetry](https://arxiv.org/abs/2612.23934)
- **类型**：预印本 | **出处**：arXiv (`cs.CR, cs.SE`) | **发布**：2026-12-15 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`3/5`
- **作者**：Subhankar Roy, Satya Jyoti Borah
- **链接**：[原文](https://arxiv.org/abs/2612.23934) · [PDF](https://arxiv.org/pdf/2612.23934v1) | **标签**：`eBPF` `YARA` `malware detection` `host telemetry`
- **一句话简介**：提出结合 YARA 签名、eBPF 运行时感知与主机遥测关联的模块化 Linux 恶意软件检测平台。
- **内容概要**：通过独立运行的组件协同收集并标准化事件，实现了较低的基准延迟与良好的检测覆盖率。

<details><summary>展开原文摘要</summary>

Linux endpoints are now common in cloud workloads, edge gateways, and developer systems, yet many host defenses still rely on single-source signals and static signatures. This paper presents a modular Linux malware detection platform that combines YARA signature matching, eBPF-based runtime sensing, and host telemetry correlation with an agent-assisted analyst loop. The platform is designed for practical deployment: components can run independently, exchange normalized events, and degrade gracefully when one telemetry source is unavailable. We evaluate the implementation using project-generated evidence artifacts over 67 analyzed samples and NDJSON telemetry streams. The results show complete YARA/ML coverage in the evaluated set, incident outcomes in the correlation-stage 63/67, and low benchmark latency (median 3.2782 ms, p95 15.66 ms for a synthetic benchmark of 50-events). The study also documents operational lessons around feature drift, explainability, and safe human-in-the-loop automation for security operations teams.

</details>

## 网络与可观测（7）

### 1. [VEX: Memory-Efficient Programmable Packet Scheduling in eBPF](https://doi.org/10.1145/3861277.3861294)
- **类型**：论文 | **出处**：International Conference on Distributed Computing and Networking (ICDCN) | **发布**：2027-01-03 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Leon Grasmeijer, Habib Mostafaei | **机构**：Eindhoven University of Technology
- **链接**：[原文](https://doi.org/10.1145/3861277.3861294) | **标签**：`eBPF` `XDP` `PIFO` `packet scheduling`
- **一句话简介**：提出基于 eBPF/XDP 的高效可编程报文调度器 VEX，解决 PIFO 内存无限增长与饥饿问题。
- **内容概要**：VEX 结合 van Emde Boas 优先级队列、位图压缩叶子节点与秩桶量化优化。实验表明其显著提升了吞吐量并减少了流完成时间。

<details><summary>展开原文摘要</summary>

Programmable packet schedulers based on the Push-In-First-Out (PIFO) abstraction enable operators to schedule traffic based on workload-specific objectives such as minimizing flow completion time (FCT). Existing PIFO implementations in eBPF/XDP suffer from unbounded memory growth and starvation. We present VEX, a memory-efficient PIFO scheduler for eBPF/XDP built on a van Emde Boas (vEB) priority queue with two key optimizations: bitmap-compressed leaves that reduce recursion depth via a single hardware FFS instruction, and rank-to-bucket quantization that shrinks the effective size of the tree under tight memory budgets. Our evaluation on a limited memory budget shows that VEX improves throughput by 164%, and reduces FCT by up to 51% for small flows and 64% for large flows compared to the state of the art, with no increase in CPU utilization.

</details>

### 2. [Characterising Per-Slice UPF Forwarding Delay in Containerised 5G Core Networks: A Kernel-Level Measurement Study](https://doi.org/10.1145/3861277.3861296)
- **类型**：论文 | **出处**：International Conference on Distributed Computing and Networking (ICDCN) | **发布**：2027-01-03 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Akhil Dev Mishra, Mayank Pandey | **机构**：Motilal Nehru National Institute of Technology
- **链接**：[原文](https://doi.org/10.1145/3861277.3861296) | **标签**：`TC-BPF` `5G Core` `UPF` `kernel measurement`
- **一句话简介**：利用 TC-BPF 仪器化框架实现了容器化 5G 核心网中每切片 UPF 转发延迟的内核级测量。
- **内容概要**：通过 TC-BPF 解决了容器命名空间归属问题，无需修改 5GC 软件即可在多切片负载下精确测量 N3 至 N6 的转发延迟。

<details><summary>展开原文摘要</summary>

The 5G Core supports differentiated service guarantees through a sliced architecture in which each traffic class is routed via a dedicated User Plane Function (upf) forwarding path. Despite the central role of the upf in determining per-slice latency, its forwarding behaviour under simultaneous multi-slice workloads remains empirically uncharacterised in the open literature. This paper presents a kernel-level measurement study on a fully software-defined containerised 5G Core platform. We design and implement a Traffic Control Berkeley Packet Filter (TC-BPF) instrumentation framework that resolves a fundamental container namespace attribution problem, enabling per-slice N3-to-N6 forwarding delay measurement without modifying the 5GC software under observation. We deploy three concurrent network slices with realistic application traffic under light, medium, and heavy load conditions and collect approximately 28 million end-to-end forwarding delay measurements. Our results show that eMBB forwarding delay is load-sensitive, with P99 growing from 574 µs to 1,243 µs under heavy load. URLLC delay is largely load-insensitive, with P99 remaining between 314 µs and 517 µs, consistent with per-upf slice isolation. mMTC exhibits a wide delay tail, with P99 reaching 2,533 µs. Since adaptive upf orchestration relies on timely pfcp session modification procedures, we also report N4 pfcp s...

</details>

### 3. [How we built UDP flood protection for Cloudflare Realtime](https://blog.cloudflare.com/dos-protection-stun-turn/)
- **类型**：工程文章 | **出处**：Cloudflare eBPF | **发布**：2026-12-22 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Tristan-Mihai Radulescu | **机构**：Cloudflare eBPF
- **链接**：[原文](https://blog.cloudflare.com/dos-protection-stun-turn/) | **标签**：`Cloudflare Realtime` `eBPF` `UDP flood protection` `network filter`
- **一句话简介**：Cloudflare 利用 eBPF 构建了针对实时服务 STUN/TURN 的低延迟 UDP 泛洪保护网络过滤器。
- **内容概要**：通过在不引入额外延迟的前提下丢弃高频源流量，保障了实时通信产品的全球可用性与弹性。

<details><summary>展开原文摘要</summary>

Cloudflare Realtime is a toolkit that lets developers build highly performant, worldwide real-time products. This post is related to two of the underlying services: The first is stun.cloudflare.com , which is open to anyone on the Internet, and tells you the source IP address and port observed by the STUN server. If another peer can’t reach it, we provide a second service, turn.cloudflare.com , that relays data from one peer to the other. TURN is also reachable worldwide , but requires authentication. Both services are the most performant on the market , but they need to be resilient, not just fast. To protect them, we built a network filter that drops traffic from very high-rate sources without adding any latency to other users relying on these services. Building a protection suitable for real-time products is challenging, since it must not introduce any latency for users. Here’s how we built UDP protection for Realtime. Are UDP floods still a thing? DoS attacks can be nasty. The first time I suffered from one was when I was 15 years old, playing Call of Duty. For some reason, someone from the opposite team held a grudge against me. The guy managed to find my IP address and flo...

</details>

### 4. [Coverage Illusion: Measuring Android TLS Instrumentation Gaps](https://arxiv.org/abs/2612.31216)
- **类型**：预印本 | **出处**：arXiv (`cs.CR`) | **发布**：2026-12-18 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Abhinav Saxena, Joel Reardon
- **链接**：[原文](https://arxiv.org/abs/2612.31216) · [PDF](https://arxiv.org/pdf/2612.31216v1) | **标签**：`Android` `TLS` `eBPF` `instrumentation`
- **一句话简介**：设计并构建了基于 eBPF 的 Advaita 框架，解决 Android TLS 插桩不全的问题。
- **内容概要**：本文评估了现有三种 TLS 插桩方法并揭示其局限性，进而设计了新型 eBPF 框架 Advaita。该框架显著提升了 Android 系统下的 TLS 流量监测覆盖率。

<details><summary>展开原文摘要</summary>

TLS encryption provides much-needed privacy and security for Internet traffic. However, it also renders transmitted data opaque to users and researchers, creating conditions in which privacy harms can occur undetected. On desktop browsers and iOS, platform-enforced constraints centralize TLS handling within a single inspectable TLS stack, enabling tractable traffic analysis. In contrast, Android permits apps to bundle arbitrary TLS libraries, making traffic instrumentation a persistent challenge. While previous research has established various TLS instrumentation techniques, their comparative effectiveness and completeness remain largely unevaluated. We bridge this gap by critically examining three popular TLS instrumentation approaches and identifying their limitations. We further design and build Advaita, a novel eBPF-based TLS instrumentation framework that significantly outperforms existing approaches. Using Advaita, we uncover blind spots in existing approaches across popular apps known to circumvent analysis, including TikTok, Instagram, and Snapchat, as well as apps that rely extensively on third-party components. Advaita detects at least 35% more organizations receiving user traffic and 27% more organizations receiving personally identifiable information than the next-best approach. We also document widespread potential violations of Google Play's mandatory developer...

</details>

### 5. [Programmable Flow Protection is now generally available](https://blog.cloudflare.com/programmable-flow-protection-ga/)
- **类型**：工程文章 | **出处**：Cloudflare eBPF | **发布**：2026-12-14 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`4/5`
- **作者**：Massi Gori | **机构**：Cloudflare eBPF
- **链接**：[原文](https://blog.cloudflare.com/programmable-flow-protection-ga/) | **标签**：`Cloudflare` `eBPF` `DDoS protection` `programmable flow`
- **一句话简介**：Cloudflare 推出的可编程流保护（Programmable Flow Protection）正式一般可用，利用 eBPF 防御自定义协议 DDoS。
- **内容概要**：允许开发者编写自定义逻辑以区分有效流量与恶意流量，解决了传统基于速率限制的防御会影响合法游戏或媒体流的问题。

<details><summary>展开原文摘要</summary>

Generic DDoS protection works well for protocols it understands. Think about HTTP traffic: DDoS protection can access the full context of the application, such as headers and body, and fingerprint a surge in spurious traffic and block it. But when an application uses a custom protocol, for example for a gaming application or media stream, DDoS protection has limited context on what legitimate requests look like. It can still rely on network-layer signals such as packet rates, source reputation, and anomalies in the IP and UDP headers, but a UDP flood of random payloads can look a lot like real traffic. The safe fallback, a rate limit on the port, can't tell players from bots and will likely impact legitimate traffic. Meanwhile, the people who built the protocol know what a valid packet looks like and they could create the custom logic that separates valid from malicious traffic. Today, Programmable Flow Protection (PFP) is generally available (GA) for Magic Transit customers. With PFP, you turn that knowledge into a C program that decides, packet by packet, whether UDP traffic to your network passes or drops. The program is deployed straight onto the Cloudflare global network an...

</details>

### 6. [HTTP/2 upload blocking and timeout measurements on two Linux guests](https://doi.org/10.5281/zenodo.25398667)
- **类型**：代码/数据集 | **出处**：Zenodo (CERN European Organization for Nuclear Research) | **发布**：2026-12-18 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`3/5`
- **作者**：Venkata Gopi Yamparala
- **链接**：[原文](https://doi.org/10.5281/zenodo.25398667) | **标签**：`HTTP/2` `eBPF` `traffic-blocking` `Linux`
- **一句话简介**：提供了基于 eBPF 的 HTTP/2 选择性上传阻塞测量实验数据与构件。
- **内容概要**：本构件归档了 Linux 虚拟机下针对 HTTP/2 上传阻塞与超时的测量记录，支持对选择性流量阻断机制的重新分析。

<details><summary>展开原文摘要</summary>

These measurements support “Measuring Selective HTTP/2 Upload Blocking with eBPF and Client Cooperation” by Venkata Gopi Yamparala. They compare client decisions and transfer reports with HTTP/2 stream identifiers, received frames and application reads under synthetic HTTPS workloads. Two Linux virtual machines shared one physical host. The archive contains 2,380 measured trial records across primary and follow-up policy tests, a two-guest deadline study and instrumented flow-control comparisons. The 20 historical rows in timing/original.csv overlap the deadline study. The CSV files, JSON schedules, field definitions and analysis instructions support reanalysis of five tables and two figures. The accompanying software, raw logs and traffic captures are excluded. OpenAI Codex assisted with the experiments, analysis and documentation.

</details>

### 7. [Experimental Dataset and Artifacts for Multi-Layer Linux Observability in Memory-Related Software Aging Diagnosis](https://doi.org/10.5281/zenodo.25506260)
- **类型**：代码/数据集 | **出处**：Zenodo (CERN European Organization for Nuclear Research) | **发布**：2026-12-21 | **收录**：2026年12月23日 星期三 14:00:53 (UTC+8) | **评分**：`2/5`
- **作者**：Paulo Dias | **机构**：Universidade Federal de Sergipe
- **链接**：[原文](https://doi.org/10.5281/zenodo.25506260) | **标签**：`eBPF` `bpftrace` `Linux observability` `software aging`
- **一句话简介**：提供用于多层 Linux 可观测性研究的实验数据集与工件，包含基于 eBPF/bpftrace 的内核级事件追踪。
- **内容概要**：在受控环境中运行内存老化与非老化工作负载，集成了系统资源、虚拟内存及通过 bpftrace 采集的内核级追踪数据以支持复现。

<details><summary>展开原文摘要</summary>

This repository provides the experimental dataset and artifacts supporting the study “A Multi-Layer Linux Observability Approach for Diagnosing Memory-Related Software Aging.” The experiments investigate memory-related software aging in a controlled Linux environment using two Python workloads representing aging and non-aging scenarios. The proposed methodology integrates four observation layers: system resources, process behavior, virtual memory mappings, and kernel-level events monitored through eBPF. The repository includes: Python scripts implementing both experimental workloads. Monitoring and data collection scripts. Experimental data covering memory consumption, swap utilization, thread count, and memory mappings. Kernel-level traces collected using bpftrace. Data processing, statistical analysis, and report generation scripts. These artifacts support reproducibility, independent validation, and further research on software aging, memory retention, and Linux-based observability.

</details>
