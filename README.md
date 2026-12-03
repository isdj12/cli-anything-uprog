# cli-anything-uprog

Agent-native CLI harness for **Bolid UProg** (`UProg.exe`, ISO Orion configurator) on Windows.

## Requirements

- Windows 10 / 11
- Installed **Bolid UProg** (`UProg.exe`)
- Python 3.10+ (with `Add Python to PATH`)

## Installation

Install directly from GitHub:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Or via `pipx`:

```powershell
pipx install git+https://github.com/isdj12/cli-anything-uprog.git
```

### Add AI Agent Skill (`SKILL.md`)

```powershell
npx skills add isdj12/cli-anything-uprog -g -y
```

## Quick Start

```powershell
# Check if UProg is running (or launch it)
cli-anything-uprog status
cli-anything-uprog launch

# Inspect visible interactive controls (JSON mode for AI agents)
cli-anything-uprog --json inspect

# Click or double-click a control by index or name
cli-anything-uprog double-click --name "COM1"
cli-anything-uprog click --index 5

# Set text or send keys
cli-anything-uprog set-text --index 12 "1"
cli-anything-uprog keys "{ENTER}"
```

Run `cli-anything-uprog` without arguments to enter interactive REPL mode.
