---
name: cli-anything-uprog
description: Agent-native CLI for Bolid UProg (ISO Orion configurator) on Windows via UI Automation. Use when automating UProg.exe, opening .cnu configurations, navigating device trees, or inspecting/editing device parameters.
---

# cli-anything-uprog

Control **Bolid UProg** (`UProg.exe`) from the command line or an AI agent with structured JSON output.

## Workflow

1. Check if UProg is running or launch it:
   ```bash
   cli-anything-uprog --json status
   cli-anything-uprog --json launch
   ```
2. Inspect visible interactive controls (buttons, tree items, tabs, fields):
   ```bash
   cli-anything-uprog --json inspect
   ```
3. Interact with controls by `--index` (from `inspect`) or `--name`:
   ```bash
   cli-anything-uprog --json double-click --name "COM1"
   cli-anything-uprog --json click --index 5
   cli-anything-uprog --json set-text --index 12 "1"
   cli-anything-uprog --json keys "{ENTER}"
   ```
4. Always re-run `inspect` after clicking a tab, menu, or tree item because UProg's UI dynamically adapts to the selected device.
