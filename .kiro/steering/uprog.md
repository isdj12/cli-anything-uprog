---
inclusion: always
---

# Bolid UProg Control (`cli-anything-uprog`)

When the user asks to inspect, configure, create/open `.cnu` files, or automate anything in **Bolid UProg** (`UProg.exe`), execute everything strictly via the `cli-anything-uprog` CLI (never write standalone `.py` automation scripts).

## Auto-Install Check

If `python -m cli_anything.uprog.uprog_cli --help` fails, install it first:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

## Commands

```powershell
# Direct .cnu & BASED.CNU operations
python -m cli_anything.uprog.uprog_cli --json cnu templates
python -m cli_anything.uprog.uprog_cli --json cnu create virtual_board.cnu --type 14 --address 1
python -m cli_anything.uprog.uprog_cli --json cnu read virtual_board.cnu

# GUI automation (fast shallow inspect, Cyrillic-safe clipboard typing & file dialogs)
python -m cli_anything.uprog.uprog_cli --json status
python -m cli_anything.uprog.uprog_cli --json launch
python -m cli_anything.uprog.uprog_cli --json open "C:\path\to\virtual_board.cnu"
python -m cli_anything.uprog.uprog_cli --json save "C:\path\to\virtual_board.cnu"
python -m cli_anything.uprog.uprog_cli --json inspect
python -m cli_anything.uprog.uprog_cli --json click --name "COM1"
python -m cli_anything.uprog.uprog_cli --json double-click --name "COM1"
python -m cli_anything.uprog.uprog_cli --json set-text --index 12 "1"
python -m cli_anything.uprog.uprog_cli --json type --enter "C:\path\with\кириллица.cnu"
python -m cli_anything.uprog.uprog_cli --json keys "{ENTER}"
```

Always re-run `inspect` after clicking a tab, menu, or tree item because UProg's UI dynamically adapts to the selected device.
