# Skill Discovery

[English](README.en.md) · [下载源码 ZIP](https://github.com/FeyZha/skill-discovery/archive/refs/heads/main.zip) · [安装与恢复](docs/安装与恢复.md)

**从人找 Skill，到 Skill 找人。**

装了很多技能，却总在做完一件事之后才想起有个技能正好能用？

你只管说遇到了什么困难。Skill Discovery 把电脑上不同工作台的可用技能整理成一份名单：存在多种不同做法时列出 2–3 个方案等你选；任务明确且只需一个低风险技能时直接执行并注明所用技能，高代价或越界技能仍先一句话确认。

**Windows 预览版 0.1.0-preview.4** · 实际使用需要 Codex CLI，可同时接入 Gemini（Antigravity）。

新版按决策价值与风险边界分流：单路明确且低风险的技能不再弹出“只有 1 项的确认菜单”，改为直接执行并简短注明；多路探索仍展示 2–3 个方案供你选择，高代价或越界单项用一句话简短确认。[查看更新](CHANGELOG.md) · [从旧版升级](docs/安装与恢复.md#从旧版升级)

## 复制给 Agent 安装

把下面整段复制给能操作你电脑的 AI 助手，无需自己下载或敲命令。默认只接入 Codex，不开启后台自动更新。

```text
请在当前 Windows 账户下安装并验证 Skill Discovery。
从 https://github.com/FeyZha/skill-discovery 下载 main 分支到新目录。
阅读 README 和安装脚本，检查 Python 3.10+、Codex CLI 和默认目录 ~/.codex。
保留个人指令和已有技能，不开启后台任务。环境不符、配置冲突或需要提权时停下说明。
在项目根目录用 PowerShell 先预览，成功且无冲突后再运行第二条命令。
.\install.ps1 -Client codex
.\install.ps1 -Client codex -Apply
请告诉我安装是否通过验证、发现了多少项技能、备份在哪里，再给我一句新对话试用示例。
```

如果也想在 Antigravity 里收到推荐，可在末尾加一句“请将两条命令中的 `-Client codex` 都换成 `-Client both`”。

## 不知道技能名，也能用上它

这次测试只在临时的 Antigravity 目录里放了一份分工技能。我们在 Codex 里提出需求，没在问题里提技能名。

> **你**
>
> 下周两个人一起做一个反馈工具。上次一个人等了好久，最后还没接上。帮我们起草分工和对接点。

**Codex** 给出三个选择。

1. **梳理两人可以同时做的事，写出交接内容和检查时间，得到一份分工与对接草案**（`demo-pair-plan`，推荐）
2. 不使用技能，直接帮你们起草。
3. 看看其他选择。

测试脚本选了第一项，Codex 才读取这份技能的具体说明，给出草稿。

> - **甲**　收集反馈，提供几条具体样例给乙。
> - **乙**　用样例立即做反馈列表和状态更新。
> - **周三 15:30**　检查提交反馈到修改状态的全过程。

这个检查时间只写在技能正文里，提问和推荐名单都没有。它出现在草稿中，让我们能核实 Codex 确实用到了另一端的技能。

*以上节选自隔离环境中的一次实测。任务和技能均为虚构，示例技能不随项目安装。*

## 手动安装

1. [下载源码](https://github.com/FeyZha/skill-discovery/archive/refs/heads/main.zip)并解压。在含 `install.ps1` 的文件夹里打开 PowerShell。
2. 准备 Python 3.10 或更新版本，以及使用默认 `~/.codex` 目录的 Codex CLI。两种安装方式都需要 Codex CLI。
3. 先预览规则。这一步不会修改配置。

~~~powershell
.\install.ps1 -Client codex
~~~

确认后选一条命令安装。脚本会创建独立的 Python 环境、下载 PyYAML、备份将要修改的文件，并生成你的技能名单。

| 在哪里接收推荐 | 安装命令 |
|---|---|
| 仅 Codex | `.\install.ps1 -Client codex -Apply` |
| Codex 和 Antigravity | `.\install.ps1 -Client both -Apply` |

**从旧版升级**时，按原来的客户端范围完整安装新版。若原来已启用自动更新，安装后运行 `.\tools\watch_pool.ps1 -Action Restart`，让已有的后台任务加载新版程序。

打开新对话，描述一个你平时会交给 AI 的任务。匹配到有用的技能时，你可以选用它、让助手直接回答，或展开其他方法。没有合适的技能时，助手应直接帮你。

**自动更新默认关闭。** 想让新增和移除的技能自动反映到名单里，安装时加 `-AutoStart`。也可以[手动刷新、添加目录或排除技能](docs/安装与恢复.md)。

## 只想看示例？

在解压后的项目目录中运行下方命令。它用固定的野餐场景展示三个人装了不同技能时的选择。只需要 Python，无需登录、联网或安装依赖，也不会扫描你的电脑。

~~~powershell
python -B tools/demo.py
~~~

## 哪些内容会被读取？

- 只在 Codex 接收推荐时，程序也会查看其他工作台的已知用户级技能目录。技能文件留在原处，同名时优先使用当前工作台的副本。
- 当前会话里已有明确匹配时，助手可直接判断：单一低风险技能直接读取并执行（回复里简短注明所用技能），多路方案给出 2–3 项单选，高代价或越界单项先用一句话确认。匹配不明确、涉及手动技能、跨端能力、专用格式或流程，或你想看其他方案时，助手会查推荐规则和不含路径的 `match.md`。
- 名单保存在本机。缺少简介或选中后需要定位文件时，助手会查 `catalog.md`。技能名、简介和路径可能随对话发给模型服务。
- 等待确认依靠模型遵守规则。跨端发现技能后，使用它仍需要相应的工具和文件权限。

[工作原理](docs/工作原理.md) · [安全说明](SECURITY.md) · [验证与参与](CONTRIBUTING.md) · [自动化检查](https://github.com/FeyZha/skill-discovery/actions/workflows/check.yml)

本项目沿用 Skill Advisor 的两步推荐设计。[来源与许可](THIRD_PARTY_NOTICES.md) · [MIT](LICENSE)
