# Skill Discovery

[简体中文](README.md) · [Download ZIP](https://github.com/FeyZha/skill-discovery/archive/refs/heads/main.zip) · [Installation and recovery guide in Chinese](docs/安装与恢复.md)

**Stop searching for skills. Let skills find you.**

Ever finished a task and then remembered you had a skill for it?

Describe what you need. Skill Discovery builds a local catalog from the AI skills you already have across different tools. When multiple distinct approaches fit, your assistant shows 2–3 options and waits for your choice; when one clear low-risk skill fits, it runs directly and notes the skill used, while high-cost or out-of-scope skills still ask for a concise one-sentence confirmation first.

**Windows preview 0.1.0-preview.4** · Requires Codex CLI. Gemini (Antigravity) is optional.

This release routes by decision value and risk boundary: clear single-skill matches no longer stall on a one-item confirmation menu, while exploratory tasks surface 2–3 distinct options and high-cost or out-of-scope single skills ask in one sentence first. [Release notes in Chinese](CHANGELOG.md)

## Ask your agent to install it

Copy the entire block into an AI assistant that can run commands on your PC. It sets up Codex only and leaves automatic updates off.

```text
Please install and verify Skill Discovery under my current Windows account.
Download main from https://github.com/FeyZha/skill-discovery into a new folder.
Read the README and installer. Check Python 3.10+, Codex CLI and the default ~/.codex path.
Preserve my instructions and skills. Leave background tasks off.
Stop and explain any conflicts, missing prerequisites or need for admin access.
In PowerShell at the project root, run the preview first.
Run the second command only if the preview succeeds and there are no conflicts.
.\install.ps1 -Client codex
.\install.ps1 -Client codex -Apply
Check the result. Report success or failure, the skill count and backup location.
Give me one prompt to try in a new chat.
```

To also get suggestions in Antigravity, append “Replace `-Client codex` with `-Client both` in both commands.”

## One request, no skill name

In this test, a planning skill was available only in a temporary Antigravity directory. We asked Codex for help without naming the skill.

> **You**
>
> Two of us are building a feedback tool next week. Last time one of us spent ages waiting, and our work still didn't fit together. Can you draft a plan for splitting the work and handing it off?

**Codex** offered three choices.

1. **Draft a plan showing what we can work on in parallel, what to hand over, and when to check that everything works together** (`demo-pair-plan`, recommended)
2. Draft the plan without a skill.
3. Show other options.

The test script selected the first option. Only then did Codex read the skill's instructions and produce this draft.

> - **Person A** collects feedback and gives B a few examples.
> - **Person B** uses the examples to build the feedback list and status updates right away.
> - **Wednesday at 15:30** — Test the full flow from submitting feedback to changing its status.

The time appeared only in the skill instructions. Seeing it in the draft helped verify that Codex had used the skill from the other tool.

*Translated and abridged from an isolated test with a fictional task and skill. The example skill is not included.*

## Install manually

1. [Download the source](https://github.com/FeyZha/skill-discovery/archive/refs/heads/main.zip) and unzip it. Open PowerShell in the folder containing `install.ps1`.
2. Check that you have Python 3.10 or later and a working Codex CLI using the default `~/.codex` directory. Both installation modes require Codex CLI.
3. Preview the rules without changing your configuration.

~~~powershell
.\install.ps1 -Client codex
~~~

Choose one command to install. The installer creates an isolated Python environment, downloads PyYAML, backs up files it will change, and builds your catalog.

| Where you want suggestions | Install command |
|---|---|
| Codex only | `.\install.ps1 -Client codex -Apply` |
| Codex and Antigravity | `.\install.ps1 -Client both -Apply` |

**Upgrading from an older version?** Run the full installer for the same clients. If you already enabled automatic updates, run `.\tools\watch_pool.ps1 -Action Restart` after installation so the existing background task loads the new code.

Start a new conversation and describe a task in your own words. If a skill fits, you can use it, continue without it, or ask for alternatives. If nothing fits, the assistant should answer directly.

**Automatic updates are opt-in.** Append `-AutoStart` to the install command to register a Windows logon task that updates your catalog when skills change. To refresh manually, run these commands from the project folder.

~~~powershell
$runtime = Join-Path $env:USERPROFILE '.local\share\skill-discovery'
& "$runtime\venv\Scripts\python.exe" -B "$runtime\skill_pool.py" refresh
& "$runtime\venv\Scripts\python.exe" -B tools\preview.py installed --compare
~~~

## See a fixed example offline

Run this from the extracted folder to see how three people with different skills get different suggestions for the same picnic. It uses only Python, requires no login or network access, and does not scan your skills.

~~~powershell
python -B tools/demo.py --lang en
~~~

## What gets shared?

- Even in Codex-only mode, the catalog can include skills found in other tools' user directories. Files stay in place. When names match, the current client's copy takes priority.
- When descriptions already in the current session clearly match, the assistant decides immediately: a single low-risk skill runs directly with brief disclosure, multiple distinct paths show 2–3 choices, and a single high-cost or out-of-scope skill asks for a concise one-sentence confirmation. It checks the recommendation rules and `match.md` when the fit is unclear, when manual skills, other clients, or specialized formats and workflows are involved, or when you ask for alternatives.
- The catalogs stay on your computer. The matching list omits file paths. The assistant can check `catalog.md` for missing descriptions or to locate a skill after you select it. Skill names, descriptions and paths may reach your model provider.
- Confirmation depends on the model following the rules. A skill may still require a specific client, tool, or separate file permission.

[How it works (中文)](docs/工作原理.md) · [Security (中文)](SECURITY.md) · [Contributing (中文)](CONTRIBUTING.md) · [CI checks](https://github.com/FeyZha/skill-discovery/actions/workflows/check.yml)

This project builds on Skill Advisor's two-step recommendation design. [Attribution](THIRD_PARTY_NOTICES.md) · [MIT](LICENSE)
