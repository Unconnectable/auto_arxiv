# eBPF 论文级别与领域分类说明

本文件用于说明本仓库日报中使用的出版来源, 学术级别标识以及 eBPF 细分领域划分标准, 方便阅读与检索分类.

---

## 一, 出版载体与级别标识

### 1. CCF 分级体系

- **CCF-A**: 中国计算机学会推荐的顶级国际会议与期刊, 代表系统, 网络, 安全与数据库领域的最高同行评审水准.
  - 操作系统与体系结构顶会: SOSP, OSDI, ASPLOS, EuroSys, USENIX ATC, FAST, ISCA, MICRO, HPCA, PPoPP, SC, RTSS, DAC
  - 软件工程与程序设计语言顶会: ICSE, FSE, ASE, OOPSLA, PLDI, POPL, ISSTA
  - 计算机网络顶会: SIGCOMM, NSDI, INFOCOM, WWW
  - 网络与系统安全顶会: IEEE S&P, USENIX Security, ACM CCS, NDSS
  - 数据库顶会: SIGMOD, VLDB, ICDE
  - 顶级期刊: ACM TOCS, ACM TOS, ACM TACO, IEEE/ACM TON, IEEE JSAC, IEEE TDSC, IEEE TIFS, IEEE TC, IEEE TPDS, IEEE TSE
- **CCF-B**: 领域内高水平国际会议与重要期刊, 工程落地与细分方向研究非常密集.
  - 代表会议: CoNEXT, IMC, ICNP, SoCC, Middleware, VEE, SYSTOR, HPDC, ICS, PACT, RAID, ACSAC, ESORICS, EuroS&P, DSN, LCTES, CGO, ICDCS, IPDPS, SRDS
  - 代表期刊: IEEE Transactions on Cloud Computing (TCC), Computer Networks, Computers & Security, IEEE TMC, ACM TECS, ACM TOIT
- **CCF-C 与前沿 Workshop**: 细分领域会议或顶会同期研讨会, 往往最早出现新方向与早期系统原型 (注: 顶会同期 Workshop / Companion 单独标注为 Workshop 或 Companion, 不混标为主会 CCF 级别).
  - 代表会议: ICDCN, ISPASS, IEEE ICC, GLOBECOM, IFIP Networking, ICST, CCGrid, WCNC, APNet, HotNets, HotOS, HotStorage, NOMS, LCN
  - 代表期刊: IEEE TNSM, Journal of Network and Computer Applications

### 2. 出版商与载体类型

- **ACM 会议 / 期刊**: 计算机协会主办的系统与网络顶会及会刊, 偏重系统架构创新, 内核机制突破与实测评估.
- **IEEE 期刊 / 会议**: 电气与电子工程师协会主办的期刊与会议, 覆盖云原生安全, 网络传输, 5G/边缘与嵌入式系统.
- **USENIX 会议**: 聚焦操作系统, 分布式系统, 存储与系统安全, 强调真实生产环境可用性与工程深度.
- **Springer / Elsevier 期刊**: 综合及细分计算机学术期刊.
- **arXiv 预印本**: 尚未经过正式同行评审或处于投稿阶段的最新公开手稿, 时效性最高, 适合第一时间追踪前沿热点.
- **工程博客 / 内核动态**: 来自核心社区与一线工程团队的实践复盘, 版本演进与内核邮件列表动向, 用于补齐学术论文与工业落地之间的时间差.

### 3. 发表状态与推荐评分

- **已发表**: 已被正式学术会议或期刊收录并公开出版的论文.
- **已录用**: 目前仍为预印本, 但作者备注中已明确标明被某会议或期刊接收.
- **预印本**: 尚未经过同行评审的公开初稿 (如 arXiv, HAL, Research Square, OSF Preprints 等); 后续正式发表在期刊或会议上时, 系统会在当期顶部以「往期初稿已正式发表」提醒, 并自动更新往期日报中的状态.
- **推荐评分 (`1/5 ~ 5/5`)**: 结合出处水准与技术深度给出的快速筛选参考 —— `5/5` 顶会重磅或方向代表作, `4/5` 高价值值得精读, `3/5` 有一定参考价值, `1/5 ~ 2/5` 边缘参考.

---

## 二, eBPF 领域分类简介

### 1. AI × eBPF

聚焦人工智能基础设施与大模型时代的新型系统问题, 包含双向结合:
- **AI 基础设施与 GPU 调度**: 利用 eBPF 扩展 GPU 驱动与统一内存管理, 观测推理引擎算子瓶颈, 优化多机多卡 RDMA / RoCE / NCCL 集合通信与分布式训练诊断.
- **AI Agent 安全与资源管控**: 为自主运行的 LLM 智能体提供内核级系统调用拦截, 沙箱隔离, 进程-文件溯源, cgroup 细粒度资源限制与运行时意图对齐防护.
- **AI 辅助 eBPF 工程**: 利用大模型自动合成 eBPF 程序, 辅助修复内核验证器报错或自动搜索内核资源调度策略.

### 2. 内核扩展

聚焦 eBPF 超越传统网络包过滤, 向操作系统核心子系统全面可编程化的演进:
- **CPU 与并发调度**: 基于 sched_ext 在内核态动态热插拔自定义调度策略, 适配混合数据库, Serverless, 边缘计算与并发测试场景.
- **内存与页缓存**: 基于 cache_ext, autonuma_ext, bpf_fault 与 BPF arenas 定制页面缓存淘汰, NUMA 迁移, 页错误处理及用户态-内核态共享内存机制.
- **存储与内核内数据库**: 结合 io_uring 将 LSM-tree 后台压缩等存储路径下沉至内核, 或构建内核内事务型键值存储与数据库加速机制.

### 3. 验证与安全

聚焦 eBPF 自身的可信边界以及基于 eBPF 构建的系统安全防御:
- **Verifier 与形式化验证**: 突破静态验证器的误报与复杂度瓶颈, 包括字节码重写与运行时强制, 携带证明的 BPF, 跨平台形式化语义建模以及错误诊断工具.
- **JIT 与内核攻击面**: 针对多架构 JIT 编译器漏洞审计, 共享 Map 多租户隔离与提权防护.
- **运行时安全与可信执行**: 基于 BPF-LSM 的零信任容器与主机防护, 安全溯源图捕获, 系统调用层故障注入与混沌测试, 以及结合 TEE 机密计算的硬件辅助隔离.

### 4. 网络与可观测

聚焦 eBPF 最成熟且持续迭代的网络数据面, 性能剖析与跨平台生态:
- **高性能网络数据面**: XDP, TC 与用户态运行时加速包处理, 可编程报文调度, L7 负载均衡, 实时 DDoS 防护与微服务代理优化.
- **零侵入可观测与 Profiling**: 生产环境低开销持续火焰图剖析, 与 OpenTelemetry 融合自动生成调用链与指标, 以及 TLS 加密流量观测.
- **硬件卸载与跨平台**: SmartNIC / DPU 硬件卸载, 5G/6G 核心网 UPF 转发加速, 边缘计算与车联网, 以及 eBPF for Windows 与 WebAssembly / Serverless 运行时观测.
