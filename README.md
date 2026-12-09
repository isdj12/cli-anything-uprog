# cli-anything-uprog

CLI-инструмент и MCP-сервер для управления программой **UProg** (НВП «Болид», ИСО «Орион») и файлами конфигураций `.cnu` через ИИ-агентов в Windows.

Вы подключаете сервер к ИИ-клиенту (Claude Desktop, Claude Code, Cursor, Windsurf, Antigravity и др.) и пишете задачу обычным языком. Нейросеть сама вызывает нужные инструменты `uprog_*`.

## Требования

- Windows 10 / 11
- UProg (`UProg.exe`)
- Python 3.10+ (с галочкой `Add Python to PATH`)
- Git (нужен для установки с GitHub)

## Установка

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Ставится и CLI, и MCP-сервер.

*(Необязательно)* Навык для агентских CLI (нужен Node.js):

```powershell
npx skills add isdj12/cli-anything-uprog -g -y
```

## Подключение к ИИ

**Claude Code:**

```powershell
claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp
```

**Другие клиенты:** выполните `python -m cli_anything.uprog.uprog_cli mcp-config` и вставьте выведенный блок в конфиг клиента (`claude_desktop_config.json`, `.cursor/mcp.json`, `mcp_config.json` или `.mcp.json`):

```json
{
  "mcpServers": {
    "cli-anything-uprog": {
      "command": "python",
      "args": ["-m", "cli_anything.uprog.uprog_cli", "mcp"]
    }
  }
}
```


## Возможности

- `.cnu` без GUI: шаблоны `BASED.CNU`, создание и чтение (`uprog_cnu_templates`, `uprog_cnu_create`, `uprog_cnu_read`)
- Управление UProg: запуск, открытие и сохранение файлов (`uprog_status`, `uprog_launch`, `uprog_open`, `uprog_save`)
- Управление окном: осмотр элементов, клики, ввод текста и клавиш, в том числе кириллицы и путей через буфер обмена (`uprog_inspect`, `uprog_click`, `uprog_set_text`, `uprog_type`, `uprog_read`, `uprog_keys`)
- Встроенный справочник: `uprog_guide`

## Использование через CLI

Все команды принимают флаг `--json`.

```powershell
cli-anything-uprog --json guide
cli-anything-uprog --json status
cli-anything-uprog --json launch

cli-anything-uprog --json cnu templates
cli-anything-uprog --json cnu create virtual_board.cnu --type 14 --address 1 --version 123
cli-anything-uprog --json cnu read virtual_board.cnu

cli-anything-uprog --json open "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json inspect
cli-anything-uprog --json double-click --name "COM1"
cli-anything-uprog --json type --enter "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json save "C:\Users\Public\virtual_board.cnu"
```

Я добавил Git и Node.js, которых не было в оригинале: без Git не сработает `pip install` с GitHub, а без Node.js не сработает `npx`.