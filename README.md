# eBPF Radar (方案 B: GitHub Actions 抓取 + AGY 总结精读)

零第三方依赖、零云端 LLM 成本的个人 eBPF 论文与工程动态追踪库：

- **云端（GitHub Actions）**：每周自动抓取 **arXiv + OpenAlex + 5 个高质量 eBPF RSS**，两级去重并检测预印本正式发表更新，把原始原料存入 `inbox/`（可选发送一封轻量提醒邮件）。
- **本地（Antigravity / AGY）**：随时用你客户端里的高质量模型总结 `inbox/` 生成中文周报/月度趋势，或者直接拖入 PDF 精读沉淀到 `materials/notes/`。

---

## 目录结构

```text
auto_github/
├── .github/workflows/radar.yml       # 定时抓取流水线（默认每周一 09:00 北京时间）
├── .agents/skills/ebpf-radar/        # AGY 总结/月报/PDF 精读专用 Skill
├── GEMINI.md                         # AGY 项目上下文与 4 个 eBPF 方向约定
├── radar/
│   ├── config.toml                   # 关键词、4 个方向、数据源配置（唯一需要改的配置）
│   ├── fetch.py                      # 纯 Python 标准库抓取 + 两级去重 + 写入 inbox/
│   ├── notify.py                     # 可选 SMTP 轻量提醒邮件（没配 Secrets 自动跳过）
│   └── seen.json                     # 去重与元数据账本（Actions 自动提交更新）
├── inbox/                            # 云端抓回来的待总结批次（YYYY-MM-DD.json / .md）
├── digests/                          # AGY 生成的中文周报、月度复盘与 index.md
└── materials/
    ├── pdf/                          # 本地保存的精读 PDF（已 gitignore，不膨胀仓库）
    ├── slides/                       # 本地保存的幻灯片/附件（已 gitignore）
    └── notes/                        # AGY 精读 PDF 后生成的中文笔记（进 Git）
```

---

## 1. 推送到 GitHub 并启用定时抓取

```bash
git add .
git commit -m "feat: init eBPF radar (Scheme B)"
git push -u origin main
```

推送后只需检查两步：

1. **开启 Actions 写权限**：打开 GitHub 仓库 `Settings -> Actions -> General -> Workflow permissions`，确保勾选 **Read and write permissions**。
2. **手动测试一次**：进入 `Actions -> eBPF Radar Fetch -> Run workflow`（可填回溯天数，如 `14`）。

### 可选 Secrets（不配也能正常抓取和入库）

在仓库 `Settings -> Secrets and variables -> Actions` 中按需添加：

| Secret | 作用 | 示例 / 说明 |
| :--- | :--- | :--- |
| `OPENALEX_API_KEY` | OpenAlex 免费 Key（强烈建议，共享 Runner IP 更稳） | 官网免费注册领取，每天 \$1 额度 |
| `OPENALEX_MAILTO` | OpenAlex 礼貌池联系邮箱 | 你的邮箱 |
| `SMTP_HOST` | 邮件服务器（可选提醒邮件） | QQ: `smtp.qq.com` / 163: `smtp.163.com` / Gmail: `smtp.gmail.com` |
| `SMTP_PORT` | SMTP 端口 | 通常 `465`（SSL）或 `587`（STARTTLS） |
| `SMTP_USER` | 发件邮箱账号 | 你的邮箱 |
| `SMTP_PASS` | **邮箱授权码 / App Password**（不是登录密码） | 邮箱后台开启 SMTP 生成 |
| `MAIL_TO` | 收件邮箱（支持逗号分隔多个） | 你的邮箱 |

> 想改成**每天抓取**？打开 `.github/workflows/radar.yml`，把每日 cron（`0 1 * * *`）取消注释并把默认 `DAYS` 改为 `'3'` 即可。

---

## 2. 本地配合 AGY 使用（核心体验）

在 Antigravity 中把本目录设为项目后，直接使用自然语言即可触发 `.agents/skills/ebpf-radar/SKILL.md`：

- **每周总结**：`git pull` 后说 **「总结 inbox 里未读的 eBPF 论文」**
  → 自动去噪、按 4 个方向打分、提炼新术语与本周热点，生成 `digests/YYYY-Wxx.md` 并标记已读。
- **阶段复盘**：说 **「帮我做最近一个月的 eBPF 趋势复盘」**
  → 统计 4 个方向热度变化、高频新词、Top 5 必读，生成 `digests/YYYY-MM-monthly.md`。
- **精读 PDF**：把喜欢的论文下载到 `materials/pdf/2026/`（或直接拖进聊天框），说 **「按模板精读这篇论文并保存笔记」**
  → 自动生成结构化中文精读笔记存到 `materials/notes/`。
- **本地立刻抓一次**：
  ```bash
  python3 radar/fetch.py --days 14
  ```
