---
inclusion: always
---

# Bolid UProg Control (`cli-anything-uprog`)

When the user asks to inspect, configure, open `.cnu` files, or automate anything in **Bolid UProg** (`UProg.exe`), use the installed `cli-anything-uprog` tool instead of running `uprog.exe --help`.

## Auto-Install Check

If `python -m cli_anything.uprog.uprog_cli --help` fails, install it first:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

## Commands

```powershell
python -m cli_anything.uprog.uprog_cli --json status
python -m cli_anything.uprog.uprog_cli --json launch
python -m cli_anything.uprog.uprog_cli --json inspect
python -m cli_anything.uprog.uprog_cli --json click --name "COM1"
python -m cli_anything.uprog.uprog_cli --json double-click --name "COM1"
python -m cli_anything.uprog.uprog_cli --json click --index 5
python -m cli_anything.uprog.uprog_cli --json set-text --index 12 "value"
python -m cli_anything.uprog.uprog_cli --json keys "{ENTER}"
```

Always re-run `inspect` after clicking a tab, menu, or tree item because UProg's UI dynamically adapts to the selected device.
