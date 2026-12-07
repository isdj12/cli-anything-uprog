---
name: cli-anything-uprog
description: Agent-native CLI for Bolid UProg (ISO Orion configurator) on Windows. Use when the user asks to configure devices, create/read .cnu virtual boards, inspect UI controls, or automate anything in Bolid UProg (UProg.exe).
---

# cli-anything-uprog

Control **Bolid UProg** (`UProg.exe`) and `.cnu` device configurations strictly through the `cli-anything-uprog` CLI with structured `--json` output.

> **Important Rule:** Perform all actions through `cli-anything-uprog` CLI subcommands. Do **not** create ad-hoc `.py` scripts on Desktop/temp folders, and use `type` (clipboard paste) instead of `keys` whenever entering Cyrillic text or Windows file paths (`\`).

## Auto-Install Check

If `cli-anything-uprog` is not in `PATH` (and `python -m cli_anything.uprog.uprog_cli --help` fails), install it first:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Use `python -m cli_anything.uprog.uprog_cli` if the Python `Scripts` directory is not in `PATH`. Run `cli-anything-uprog --json guide` anytime to get the built-in workflow playbook, or `cli-anything-uprog mcp-config` to configure the built-in stdio MCP server (`uprog_*` tools).

## 1. Direct `.cnu` & Virtual Board Workflow (Fastest, No GUI Lag)

Create, inspect, and append Bolid device configurations (`.cnu`) directly via CLI:

```powershell
# List available device templates from UProg's BASED.CNU
cli-anything-uprog --json cnu templates
cli-anything-uprog --json cnu templates --type 14

# Create a .cnu virtual board (e.g. DeviceType=14 C2000-4 at RS-485 address 1)
cli-anything-uprog --json cnu create "C:\Users\Public\virtual_board.cnu" --type 14 --address 1 --version 123

# Append a second device to an existing .cnu file
cli-anything-uprog --json cnu create "C:\Users\Public\virtual_board.cnu" --type 14 --address 2 --append

# Read and verify any .cnu file
cli-anything-uprog --json cnu read "C:\Users\Public\virtual_board.cnu"
```

## 2. UProg GUI Automation Workflow

```powershell
# Check status or launch UProg.exe
cli-anything-uprog --json status
cli-anything-uprog --json launch

# Open or save a .cnu file in the UProg window (handles Cyrillic paths safely)
cli-anything-uprog --json open "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json save "C:\Users\Public\virtual_board.cnu"

# Fast shallow UI inspection (default --depth 4 avoids VCL grid hangs; increase with -d 6 if needed)
cli-anything-uprog --json inspect
cli-anything-uprog --json inspect --depth 6

# Interact with controls by --index or --name
cli-anything-uprog --json click --index 5
cli-anything-uprog --json double-click --name "COM1"
cli-anything-uprog --json set-text --index 12 "1"
cli-anything-uprog --json read --index 12

# Paste Cyrillic text or Windows paths via clipboard (optionally press Enter)
cli-anything-uprog --json type --enter "C:\Users\Public\virtual_board.cnu"

# Send hotkeys / navigation keys
cli-anything-uprog --json keys "{ENTER}"
```

Always re-run `inspect` after clicking a tab, menu, or tree item because UProg's UI dynamically adapts to the selected device.

