<div align="center">

# Skill Discovery

**从人找 Skill，到 Skill 找人。**

[![CI](https://github.com/FeyZha/skill-discovery/actions/workflows/check.yml/badge.svg)](https://github.com/FeyZha/skill-discovery/actions/workflows/check.yml)
![Version](https://img.shields.io/badge/version-0.1.0--preview.4-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)

[English](README.md) · **简体中文** · [交给 Agent 安装](#交给-ai-agent-一键部署) · [工作原理](#工作原理) · [离线演示](#离线体验演示) · [安全说明](SECURITY.md)

</div>

---

装了几十个 AI 技能，却总在做完一件事之后才想起有个技能正好能用？

**Skill Discovery** 把你电脑上跨工具安装的本地技能汇总成一份轻量目录，并为 **Codex CLI** 与 **Antigravity（Gemini）** 提供两步路由规则。你只需用自然语言描述目标或困扰——单一明确的低风险技能直接执行不打断，开放性问题给出 2–3 条不同路径供你挑选，高代价或越界技能先用一句话确认。

## 核心特点

- **不用背技能名** —— 说出要办成的事或最担心的后果，自动匹配可用技能（包括手动技能）。
- **跨工具统一技能池** —— 自动索引 **Codex** 以及 **Antigravity（Gemini）**、**Claude**、**Cursor**、**Windsurf**、**Copilot**、**OpenCode**、**Trae**、**Pi**、**CodeBuddy**、**ZCode** 等本地技能目录，原文件留在原处不搬动。
- **该快则快，该稳则稳** —— 单一明确的低风险做法直接执行并简短注明所用技能；多路决策给出 2–3 个选项；高代价或越界技能先用一句话确认。
- **安全可回退** —— 独立 Python 虚拟环境安装，自动带校验和备份被修改的配置，支持一键恢复。

## 交给 AI Agent 一键部署

> **环境要求：** Windows · Python 3.10+ · 使用默认 `~/.codex` 目录的 Codex CLI（可选同时接入 Antigravity）。

把下面整段指令直接复制给能操作你电脑的 AI 编程助手即可完成安装与校验（默认只接入 Codex，不开启后台任务）：

```text
请在当前 Windows 账户下安装并验证 Skill Discovery。
从 https://github.com/FeyZha/skill-discovery 下载 main 分支到新目录。
阅读 README 和安装脚本，检查 Python 3.10+、Codex CLI 和默认目录 ~/.codex。
保留个人指令和已有技能，不开启后台任务。环境不符、配置冲突或需要提权时停下说明。
在项目根目录用 PowerShell 先预览，成功且无冲突后再运行第二条命令：
.\install.ps1 -Client codex
.\install.ps1 -Client codex -Apply
请告诉我安装是否通过验证、发现了多少项技能、备份在哪里，再给我一句新对话试用示例。
```

如果也想在 **Antigravity** 中启用，在末尾加一句：
`请将两条命令中的 -Client codex 都换成 -Client both。`

<details>
<summary><strong>手动 PowerShell 安装、升级与刷新命令</strong></summary>

1. [下载源码 ZIP](https://github.com/FeyZha/skill-discovery/archive/refs/heads/main.zip) 并解压，在含 `install.ps1` 的目录打开 PowerShell。
2. 先预览变更（不写入配置）：
   ```powershell
   .\install.ps1 -Client codex
   ```
3. 执行安装：
   - 仅 Codex：`.\install.ps1 -Client codex -Apply`
   - Codex + Antigravity：`.\install.ps1 -Client both -Apply`
   - 如需随技能变动自动刷新，在命令末尾加 `-AutoStart`。
4. 从旧版升级：
   ```powershell
   .\install.ps1
   .\install.ps1 -Apply
   # 若之前开启过自动更新：
   .\tools\watch_pool.ps1 -Action Restart
   ```
5. 未开启自动更新时手动刷新名单：
   ```powershell
   $runtime = Join-Path $env:USERPROFILE '.local\share\skill-discovery'
   & "$runtime\venv\Scripts\python.exe" -B "$runtime\skill_pool.py" refresh
   & "$runtime\venv\Scripts\python.exe" -B tools\preview.py installed --compare
   ```

更多自定义技能目录、排除项和一键回退步骤见 [安装与恢复](docs/安装与恢复.md)。

</details>

## 工作原理

```mermaid
flowchart LR
    A["多工具本地技能目录<br/>(Codex · Antigravity · Claude · Cursor · ...)"] --> B["skill_pool.py"]
    B --> C["match.md 与 catalog.md<br/>(本机按端生成)"]
    C --> D{"Skill Gate<br/>(每轮入口判断)"}
    D -->|"无匹配 / 简单问题"| E["直接回答"]
    D -->|"1 个明确低风险技能"| F["直接读取并执行<br/>(简短注明所用技能)"]
    D -->|"1 个高代价或越界技能"| G["一句话纯文字确认<br/>(不写 1 项编号菜单)"]
    D -->|"2–3 条不同路径"| H["单选卡 / 编号方案<br/>(等你选定后再读正文)"]
```

| 场景 | 助手行为 |
|---|---|
| 简单问题、局部改词或无合适技能 | 直接回答，不打断 |
| **单一明确低风险技能**（含意图已明确覆盖其动作的普通手动项） | 直接读取并按该技能执行，回复中简短注明所用技能，不发多余的 1 项确认菜单 |
| **单项高代价或越界技能**（多智能体并发、额外费用、安装工具、外部发布、改长期配置等） | 用一句话写清做法、技能名与具体影响，并提示可回「直接答」 |
| **存在 2–3 条实质不同路径**（探讨、比较、排障、未定路线） | 首轮展示 2–3 个能带来不同结果的选项，选定前不读正文、不提前执行 |

## 实际效果示例

### 1. 单一明确低风险场景 —— 直接执行，不再多停一轮

> **你：** 先清理一下这个项目里没用的工作区，再盘点核心工作区的无用文件。
>
> **助手：** *（仅匹配到低风险工具技能 `orca-cli`，不再停下来问“确认采用 `orca-cli` 吗？”，而是直接读取 `orca-cli` 盘点工作区与文件清单，注明已使用 `orca-cli`，只把真正需要你拍板的删除清单留给你确认。）*

### 2. 开放式排障场景 —— 主动呈现 2–3 条不同思路

> **你：** 连续三个版本，改动筛选项就会漏导数据。下周只能优先做一件事，可以从哪些方向入手？
>
> **助手：**
> 1. 回看三次返工记录，找出验收流程反复遗漏的环节（`retro`，推荐）
> 2. 追踪筛选条件的改动，列出除了导出还可能受影响的功能（`blast-radius`）
> 3. 把已知的漏数案例变成能自动发现同类错误的检查（`principle-encode-lessons-in-structure`）
>
> *也可回「直接答」或「更多」。*

## 离线体验演示

在解压后的项目目录运行一条命令，只使用 Python 标准库——无需登录、联网、调用模型，也不会扫描你的电脑：

```powershell
python -B tools/demo.py
```

## 支持范围

| 能力 | 支持的工具 |
|---|---|
| **主动路由与推荐** | OpenAI Codex CLI（必需）、Antigravity / Gemini（可选） |
| **跨工具技能索引** | Codex、Antigravity、Gemini、Claude、Cursor、Windsurf、Copilot、OpenCode、Trae、Pi、CodeBuddy、ZCode |

## 隐私与边界

- 目录文件保存在本机 `~/.local/share/skill-discovery/`；`match.md` 不含文件路径，`catalog.md` 仅在补查简介或定位路径时读取。
- 助手读到的技能名、简介与路径可能随对话发送给模型服务，请勿在技能简介中写入密钥或敏感信息。
- 路由规则依赖模型遵守提示约束，不替代客户端原有的文件读写和执行权限校验。

## 相关文档

- [工作原理](docs/工作原理.md) · [安装与恢复](docs/安装与恢复.md)
- [版本记录](CHANGELOG.md) · [安全说明](SECURITY.md) · [验证与参与](CONTRIBUTING.md)
- [第三方说明](THIRD_PARTY_NOTICES.md) · [MIT 许可](LICENSE)

---

<div align="center">
<sub>沿用 <a href="THIRD_PARTY_NOTICES.md">Skill Advisor</a> 的两步发现思路，新增跨工具统一技能池与风险分层路由。</sub>
</div>
