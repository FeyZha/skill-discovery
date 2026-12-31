<div align="center">

# Skill Discovery

**Stop searching for skills. Let the right skill find you.**

[![CI](https://github.com/FeyZha/skill-discovery/actions/workflows/check.yml/badge.svg)](https://github.com/FeyZha/skill-discovery/actions/workflows/check.yml)
![Version](https://img.shields.io/badge/version-0.1.0--preview.4-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)

**English** · [简体中文](README.zh-CN.md) · [Install with an Agent](#install-with-an-ai-agent) · [How It Works](#how-it-works) · [Demo](#try-the-offline-demo) · [Security](SECURITY.md)

</div>

---

Have dozens of AI skills installed across tools, yet only remember the right one *after* finishing a task?

**Skill Discovery** merges your locally installed skills into one lightweight catalog and adds a two-step routing rule for **Codex CLI** and **Antigravity (Gemini)**. You describe what you need in plain language—routine single-skill tasks run immediately without nagging, open-ended problems surface 2–3 distinct approaches, and high-cost or out-of-scope skills pause for confirmation first.

## Highlights

- **No skill names to memorize** — describe the goal or pain point; matching skills (including manual ones) are discovered automatically.
- **Cross-tool local skill pool** — indexes **Codex** plus local skill directories from **Antigravity (Gemini)**, **Claude**, **Cursor**, **Windsurf**, **Copilot**, **OpenCode**, **Trae**, **Pi**, **CodeBuddy**, and **ZCode** without moving your files.
- **Fast when obvious, careful when it matters** — single clear low-risk matches execute directly with brief disclosure; multi-path decisions show 2–3 choices; high-cost or out-of-scope skills ask in one plain sentence first.
- **Safe, reversible setup** — creates an isolated Python venv, backs up every modified config file with checksums, and supports one-command rollback.

## Install with an AI Agent

> **Requirements:** Windows · Python 3.10+ · Working Codex CLI using default `~/.codex` (Antigravity optional).

Copy the prompt below into any AI coding agent that can run commands on your PC. It installs Skill Discovery for **Codex** with automatic background updates left off:

```text
Please install and verify Skill Discovery under my current Windows account.
Download main from https://github.com/FeyZha/skill-discovery into a new folder.
Read the README and installer, then check Python 3.10+, Codex CLI, and the default ~/.codex directory.
Preserve my existing instructions and skills, and leave background tasks off.
Stop and explain if there are missing prerequisites, conflicts, or admin permission requirements.
In PowerShell at the project root, run the preview first, and only run the install if preview succeeds with no conflicts:
.\install.ps1 -Client codex
.\install.ps1 -Client codex -Apply
Report whether verification passed, how many skills were discovered, where the backup is saved, and give me one example prompt to try in a new chat.
```

To enable recommendations in **both Codex and Antigravity**, add one line at the end:
`Replace -Client codex with -Client both in both commands.`

<details>
<summary><strong>Manual PowerShell installation, upgrade, and refresh commands</strong></summary>

1. [Download the source ZIP](https://github.com/FeyZha/skill-discovery/archive/refs/heads/main.zip), extract it, and open PowerShell in the folder containing `install.ps1`.
2. Preview changes (no files written):
   ```powershell
   .\install.ps1 -Client codex
   ```
3. Install:
   - Codex only: `.\install.ps1 -Client codex -Apply`
   - Codex + Antigravity: `.\install.ps1 -Client both -Apply`
   - Add `-AutoStart` to register an optional Windows logon watcher that refreshes the pool when skills change.
4. Upgrade from an older preview:
   ```powershell
   .\install.ps1
   .\install.ps1 -Apply
   # If you previously enabled AutoStart:
   .\tools\watch_pool.ps1 -Action Restart
   ```
5. Refresh manually without AutoStart:
   ```powershell
   $runtime = Join-Path $env:USERPROFILE '.local\share\skill-discovery'
   & "$runtime\venv\Scripts\python.exe" -B "$runtime\skill_pool.py" refresh
   & "$runtime\venv\Scripts\python.exe" -B tools\preview.py installed --compare
   ```

See [Installation & Recovery (中文)](docs/安装与恢复.md) for custom skill folders, exclusions, and rollback.

</details>

## How It Works

```mermaid
flowchart LR
    A["Local Skill Directories<br/>(Codex · Antigravity · Claude · Cursor · ...)"] --> B["skill_pool.py"]
    B --> C["match.md & catalog.md<br/>(local, per-client)"]
    C --> D{"Skill Gate<br/>(every turn)"}
    D -->|"No fit / simple task"| E["Answer directly"]
    D -->|"1 clear low-risk skill"| F["Read & run directly<br/>(disclose skill used)"]
    D -->|"1 high-cost or out-of-scope skill"| G["1-sentence confirmation<br/>(no 1-item menu)"]
    D -->|"2–3 distinct approaches"| H["Single-choice card<br/>(wait for selection)"]
```

| Situation | Assistant behavior |
|---|---|
| Simple question, small local edit, or no matching skill | Answers directly without touching any skill |
| **1 clear low-risk skill** (including an ordinary manual skill matching explicit user intent) | Reads and applies the skill immediately, noting the skill used—never stalls on a 1-item menu |
| **1 high-cost or out-of-scope skill** (multi-agent, extra cost, tool install, external send/publish, persistent config change) | Pauses with one plain sentence naming the skill and impact, plus an option to continue without it |
| **2–3 genuinely different paths** (exploring, comparing, or troubleshooting) | Shows a 2–3 option single-choice prompt with concrete outcomes; reads nothing until you choose |

## In Practice

### 1. Single clear low-risk match — runs without an extra round-trip

> **You:** Clean up unused worktrees in this project and check for leftover junk files.
>
> **Assistant:** *(Matches `orca-cli` as the sole low-risk tool skill—reads it directly instead of asking "Confirm using `orca-cli`?", lists the unused worktrees and candidate files, notes `orca-cli` was used, and asks confirmation only on the actual items to delete.)*

### 2. Open-ended problem — surfaces approaches you might not have thought of

> **You:** For three releases in a row, changing filters broke data export. We can only prioritize one thing next week—where should we start?
>
> **Assistant:**
> 1. Review the last three regressions to find what our release checklist keeps missing (`retro`, recommended)
> 2. Trace filter callers and downstream consumers to map remaining regression risks (`blast-radius`)
> 3. Turn the known filter-export bug into an automated check that blocks future misses (`principle-encode-lessons-in-structure`)
>
> *Or reply “Continue without a skill” / “See other options”.*

## Try the Offline Demo

Run a self-contained example using only the Python standard library—no login, network access, model calls, or disk scans:

```powershell
python -B tools/demo.py --lang en
```

## Supported Clients & Scope

| Role | Supported tools |
|---|---|
| **Active recommendations** | OpenAI Codex CLI (required), Antigravity / Gemini (optional) |
| **Cross-tool skill indexing** | Codex, Antigravity, Gemini, Claude, Cursor, Windsurf, Copilot, OpenCode, Trae, Pi, CodeBuddy, ZCode |

## Privacy & Boundaries

- Catalogs stay on your machine (`~/.local/share/skill-discovery/`). `match.md` omits file paths; `catalog.md` is consulted only for missing descriptions or locating a skill's file path.
- Skill names, descriptions, and paths read during a chat may be sent to your model provider—never put secrets in skill descriptions.
- Routing relies on the model following prompt rules rather than a hard OS-level interceptor; client tool and file permissions still apply.

## Documentation

- [How It Works (中文)](docs/工作原理.md) · [Installation & Recovery (中文)](docs/安装与恢复.md)
- [Changelog (中文)](CHANGELOG.md) · [Security (中文)](SECURITY.md) · [Contributing (中文)](CONTRIBUTING.md)
- [Third-Party Notices (中文)](THIRD_PARTY_NOTICES.md) · [MIT License](LICENSE)

---

<div align="center">
<sub>Builds on <a href="THIRD_PARTY_NOTICES.md">Skill Advisor</a>'s two-step discovery pattern with a unified multi-client skill pool and risk-aware routing.</sub>
</div>
