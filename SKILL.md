---
name: cli-anything-uprog
description: Agent-native CLI for Bolid UProg (ISO Orion configurator) on Windows via UI Automation. Use when the user asks to configure, inspect, open .cnu files, or automate anything in Bolid UProg (UProg.exe).
---

# cli-anything-uprog

Control **Bolid UProg** (`UProg.exe`) from the command line or an AI agent with structured JSON output.

## Auto-Install Check

If `cli-anything-uprog` is not available in PATH (and `python -m cli_anything.uprog.uprog_cli --help` fails), install it automatically before running commands:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Use `python -m cli_anything.uprog.uprog_cli` if the Python `Scripts` directory is not in `PATH`.

## Agent Workflow

1. Check if UProg is running, or launch it:
   ```powershell
   cli-anything-uprog --json status
   cli-anything-uprog --json launch
   ```
2. Inspect visible interactive controls (buttons, tree items, tabs, fields):
   ```powershell
   cli-anything-uprog --json inspect
   ```
3. Interact with controls by `--index` (from `inspect`) or `--name`:
   ```powershell
   cli-anything-uprog --json double-click --name "COM1"
   cli-anything-uprog --json click --index 5
   cli-anything-uprog --json set-text --index 12 "1"
   cli-anything-uprog --json keys "{ENTER}"
   ```
4. Always re-run `inspect` after clicking a tab, menu, or tree item because UProg's UI dynamically adapts to the selected device.
